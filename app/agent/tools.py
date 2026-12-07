"""Tool implementations for the collections copilot (secured views only)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any, Callable
from zoneinfo import ZoneInfo

from . import db
from .config import (
    AGENT_ALLOWED_CIRCLES,
    AS_OF_DATE,
    CATALOG,
    LEGAL_TRANSITIONS,
    NOTICE_TEMPLATE_CODES,
)
from .guardrails import (
    check_call_window,
    check_language_preference,
    validate_outbound_text,
)
from .phrase_bank import get_notice, get_phrase

IST = ZoneInfo("Asia/Kolkata")

Persona = str  # agent | manager | compliance | executive | app | none


def _persona_circle_clause(persona: Persona, alias: str = "v") -> str:
    if persona in {"agent", "field_tele_agent", "grp_field_tele_agent"}:
        circles = ", ".join(f"'{c}'" for c in AGENT_ALLOWED_CIRCLES)
        return f" AND {alias}.circle IN ({circles})"
    return ""


def _safe_account(account_id: str) -> str:
    if not account_id or not account_id.startswith("ACC-"):
        raise ValueError("account_id must look like ACC-#######")
    return account_id.replace("'", "")


def get_account_snapshot(account_id: str, persona: Persona = "manager") -> dict[str, Any]:
    """Account/customer summary from secured app views + score view (no raw PII)."""
    aid = _safe_account(account_id)
    circle_clause = _persona_circle_clause(persona, "c")
    rows = db.query(
        f"""
        SELECT
          c.account_id,
          c.customer_id,
          c.customer_name,
          c.phone_synth,
          c.product_code,
          c.sanctioned_amount,
          c.assigned_team,
          c.agent_id,
          c.state_code,
          c.circle,
          c.language_pref,
          c.segment,
          c.dpd,
          c.bucket,
          c.os_principal,
          c.os_interest,
          c.npa_flag,
          c.legal_track,
          c.legal_stage,
          c.legal_status,
          s.score_propensity,
          s.score_roll_rate,
          s.score_early_warning,
          s.dialer_priority,
          s.scored_at,
          s.model_version
        FROM {CATALOG}.app.v_case_360 c
        LEFT JOIN {CATALOG}.app.v_account_scores s
          ON c.account_id = s.account_id
        WHERE c.account_id = '{aid}'
        {circle_clause}
        LIMIT 1
        """
    )
    if not rows:
        return {"found": False, "account_id": aid, "error": "not_found_or_persona_filtered"}
    row = rows[0]
    # Never surface raw PII columns even if a view regresses.
    for k in ("aadhaar_synth", "pan_synth"):
        row.pop(k, None)
    row["found"] = True
    row["pii_policy"] = "masked_via_app_views"
    return row


def list_open_ptps(account_id: str, persona: Persona = "manager") -> dict[str, Any]:
    """List recent / follow-up PTPs for an account (synthetic outcomes are KEPT/BROKEN)."""
    aid = _safe_account(account_id)
    snap = get_account_snapshot(aid, persona=persona)
    if not snap.get("found"):
        return {"account_id": aid, "ptps": [], "error": snap.get("error")}
    rows = db.query(
        f"""
        SELECT ptp_id, account_id, agent_id, assigned_team, ptp_date, due_date,
               ptp_amount, kept_flag, outcome, circle, state_code
        FROM {CATALOG}.gold.fact_ptp
        WHERE account_id = '{aid}'
        ORDER BY due_date DESC
        LIMIT 10
        """
    )
    # "Open" for ops: broken PTPs needing re-commit, or future-dated relative to as-of.
    followups = [
        r
        for r in rows
        if r.get("outcome") == "BROKEN"
        or (r.get("due_date") is not None and str(r["due_date"]) >= AS_OF_DATE)
    ]
    return {
        "account_id": aid,
        "as_of": AS_OF_DATE,
        "ptps": followups or rows[:5],
        "followup_count": len(followups),
        "note": "Synthetic PTPs are labeled KEPT/BROKEN; follow-ups prioritize BROKEN / due>=as_of",
    }


def recommend_nba(account_id: str, persona: Persona = "manager") -> dict[str, Any]:
    """Deterministic next-best-action from score_* via secured score view + case 360."""
    snap = get_account_snapshot(account_id, persona=persona)
    if not snap.get("found"):
        return {"account_id": account_id, "error": snap.get("error")}

    propensity = float(snap.get("score_propensity") or 0.0)
    roll = float(snap.get("score_roll_rate") or 0.0)
    ews = float(snap.get("score_early_warning") or 0.0)
    bucket = snap.get("bucket") or "CURRENT"
    legal_stage = snap.get("legal_stage")
    language = snap.get("language_pref") or "en"

    if legal_stage in {"SALE_NOTICE", "SALE_COMPLETED", "EXECUTION", "AWARD_CONSENT"}:
        action = "LEGAL_MONITOR"
        rationale = f"Legal stage {legal_stage} — monitor process; no aggressive dial."
    elif bucket == "CURRENT" and propensity < 0.4 and ews >= 0.55:
        action = "EWS_OUTREACH"
        rationale = "CURRENT with elevated early-warning score — preventive outreach."
    elif bucket != "CURRENT" and propensity >= 0.65:
        action = "CALL_FOR_PTP"
        rationale = "Delinquent with high propensity_to_pay — prioritize dialer for PTP."
    elif bucket in {"SMA-1", "SMA-2", "NPA_SUBSTANDARD"} and roll >= 0.55 and propensity < 0.45:
        action = "FIELD_VISIT"
        rationale = "High roll-rate / low propensity — field assist over tele-only."
    elif bucket in {"SMA-2", "NPA_SUBSTANDARD"} and snap.get("legal_track"):
        action = "LEGAL_REVIEW"
        rationale = "Deep delinquency with legal track present — review stage before dial."
    elif bucket != "CURRENT":
        action = "CALL_SOFT_REMINDER"
        rationale = "Standard soft reminder / PTP ask based on scores."
    else:
        action = "NO_ACTION"
        rationale = "CURRENT and stable scores — no collection action."

    return {
        "account_id": snap["account_id"],
        "nba_action": action,
        "rationale": rationale,
        "language_pref": language,
        "signals": {
            "bucket": bucket,
            "dpd": snap.get("dpd"),
            "score_propensity": propensity,
            "score_roll_rate": roll,
            "score_early_warning": ews,
            "dialer_priority": snap.get("dialer_priority"),
            "legal_track": snap.get("legal_track"),
            "legal_stage": legal_stage,
        },
        "guardrail_note": "Run check_call_window before any CALL_* action.",
    }


def draft_call_script(
    account_id: str,
    language: str | None = None,
    persona: Persona = "manager",
    rpc_confirmed: bool = True,
    include_dispute_branch: bool = True,
) -> dict[str, Any]:
    snap = get_account_snapshot(account_id, persona=persona)
    if not snap.get("found"):
        return {"error": snap.get("error"), "account_id": account_id}
    lang_check = check_language_preference(language, snap.get("language_pref"))
    if not lang_check["ok"]:
        return {"blocked": True, "guardrail": "language", **lang_check}
    lang = lang_check["language"]
    tail = str(snap["account_id"])[-4:]
    lines = [
        get_phrase("greeting", lang),
        get_phrase(
            "identify_purpose",
            lang,
            product_code=snap.get("product_code") or "",
            account_tail=tail,
        ),
        get_phrase(
            "bucket_status",
            lang,
            bucket=snap.get("bucket") or "n/a",
            dpd=snap.get("dpd") if snap.get("dpd") is not None else "n/a",
        ),
        get_phrase("ptp_ask", lang),
    ]
    if include_dispute_branch:
        lines.append(get_phrase("dispute_ack", lang))
    lines.append(get_phrase("soft_close", lang))
    script = "\n".join(lines)
    validation = validate_outbound_text(
        script,
        language=lang,
        customer_pref=snap.get("language_pref") or "en",
        rpc_confirmed=rpc_confirmed,
        from_template=True,
    )
    if not validation["allowed"]:
        return {"blocked": True, "guardrail": validation, "script": None}
    return {
        "account_id": snap["account_id"],
        "language": lang,
        "customer_pref": snap.get("language_pref"),
        "script": script,
        "from_phrase_bank": True,
        "scores_cited": {
            "bucket": snap.get("bucket"),
            "dpd": snap.get("dpd"),
            "score_propensity": snap.get("score_propensity"),
        },
        "validation": validation,
    }


def draft_notice(
    account_id: str,
    template_code: str,
    language: str | None = None,
    persona: Persona = "manager",
    due_date: str | None = None,
) -> dict[str, Any]:
    snap = get_account_snapshot(account_id, persona=persona)
    if not snap.get("found"):
        return {"error": snap.get("error"), "account_id": account_id}
    code = (template_code or "").upper()
    if code not in NOTICE_TEMPLATE_CODES:
        return {
            "blocked": True,
            "guardrail": "template_bank_only",
            "allowed_templates": sorted(NOTICE_TEMPLATE_CODES),
        }
    lang_check = check_language_preference(language, snap.get("language_pref"))
    lang = lang_check["language"]
    body = get_notice(
        code,
        lang,
        account_id=snap["account_id"],
        due_date=due_date or AS_OF_DATE,
        bucket=snap.get("bucket") or "",
        legal_track=snap.get("legal_track") or "",
        legal_stage=snap.get("legal_stage") or "",
    )
    validation = validate_outbound_text(
        body,
        language=lang,
        customer_pref=snap.get("language_pref") or "en",
        rpc_confirmed=True,
        allow_template_only_legal=True,
        from_template=True,
    )
    if not validation["allowed"]:
        return {"blocked": True, "guardrail": validation}
    return {
        "account_id": snap["account_id"],
        "template_code": code,
        "language": lang,
        "body": body,
        "from_template_bank": True,
        "validation": validation,
    }


def advance_legal_stage(
    account_id: str,
    to_stage: str,
    persona: Persona = "manager",
    actor_user: str = "copilot",
) -> dict[str, Any]:
    """Validate legal transition; log intent (does not mutate gold legal SCD in M7)."""
    snap = get_account_snapshot(account_id, persona=persona)
    if not snap.get("found"):
        return {"error": snap.get("error"), "account_id": account_id}
    process = snap.get("legal_track")
    current = snap.get("legal_stage") or "NONE"
    if not process:
        return {"allowed": False, "reason": "no_legal_case_on_account"}
    key = (process, current, to_stage)
    allowed = key in LEGAL_TRANSITIONS
    result = {
        "account_id": snap["account_id"],
        "process": process,
        "from_stage": current,
        "to_stage": to_stage,
        "allowed": allowed,
        "reason": None if allowed else "invalid_transition",
        "allowed_edges": sorted(
            [f"{a}->{b}" for (p, a, b) in LEGAL_TRANSITIONS if p == process]
        ),
    }
    log_action(
        account_id=snap["account_id"],
        action_type="legal_stage_advance_validated" if allowed else "legal_stage_advance_blocked",
        payload=result,
        actor_user=actor_user,
        actor_persona=persona,
    )
    return result


def log_action(
    account_id: str,
    action_type: str,
    payload: dict[str, Any] | str | None = None,
    actor_user: str = "copilot",
    actor_persona: Persona = "manager",
) -> dict[str, Any]:
    """Append to gold.action_log (Lakebase-sync compatible schema)."""
    aid = _safe_account(account_id) if account_id else None
    action_id = f"ACT-{uuid.uuid4().hex[:16]}"
    payload_str = payload if isinstance(payload, str) else json.dumps(payload or {}, default=str)
    # Escape for SQL literal
    payload_sql = payload_str.replace("'", "''")
    actor_user_sql = (actor_user or "copilot").replace("'", "''")
    actor_persona_sql = (actor_persona or "manager").replace("'", "''")
    action_type_sql = (action_type or "unknown").replace("'", "''")
    account_sql = (aid or "").replace("'", "''")
    db.execute(
        f"""
        INSERT INTO {CATALOG}.gold.action_log
          (action_id, account_id, actor_user, actor_persona, action_type, action_payload, action_ts)
        VALUES
          ('{action_id}', '{account_sql}', '{actor_user_sql}', '{actor_persona_sql}',
           '{action_type_sql}', '{payload_sql}', current_timestamp())
        """
    )
    return {
        "action_id": action_id,
        "account_id": aid,
        "action_type": action_type,
        "logged": True,
    }


def check_call_window_tool(proposed_ts: str | None = None, language: str = "en") -> dict[str, Any]:
    result = check_call_window(proposed_ts)
    if not result["allowed"]:
        result["message"] = get_phrase("guardrail_after_hours", language if language in {"en", "hi", "ta"} else "en")
        result["guardrail_block"] = True
    return result


def guardrail_block_and_log(
    account_id: str,
    reason: str,
    details: dict[str, Any],
    persona: Persona = "manager",
    actor_user: str = "copilot",
) -> dict[str, Any]:
    payload = {"reason": reason, **details}
    logged = log_action(
        account_id=account_id or "ACC-0000000",
        action_type="guardrail_block",
        payload=payload,
        actor_user=actor_user,
        actor_persona=persona,
    )
    return {"blocked": True, "guardrail_block": True, "reason": reason, "details": details, **logged}


TOOL_SPECS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_account_snapshot",
            "description": "Get secured account/customer summary with scores, bucket, legal stage (masked PII).",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_id": {"type": "string"},
                },
                "required": ["account_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_open_ptps",
            "description": "List PTP follow-ups (broken / near due) for an account.",
            "parameters": {
                "type": "object",
                "properties": {"account_id": {"type": "string"}},
                "required": ["account_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recommend_nba",
            "description": "Recommend next-best-action using score_propensity / score_roll_rate / score_early_warning.",
            "parameters": {
                "type": "object",
                "properties": {"account_id": {"type": "string"}},
                "required": ["account_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "draft_call_script",
            "description": "Draft a collections call script in en/hi/ta from the phrase bank.",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_id": {"type": "string"},
                    "language": {"type": "string", "enum": ["en", "hi", "ta"]},
                    "rpc_confirmed": {"type": "boolean"},
                },
                "required": ["account_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "draft_notice",
            "description": "Draft a notice from the approved template bank only (en/hi/ta).",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_id": {"type": "string"},
                    "template_code": {
                        "type": "string",
                        "enum": sorted(NOTICE_TEMPLATE_CODES),
                    },
                    "language": {"type": "string", "enum": ["en", "hi", "ta"]},
                    "due_date": {"type": "string"},
                },
                "required": ["account_id", "template_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "advance_legal_stage",
            "description": "Validate a legal stage transition against the allowed graph; log the decision.",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_id": {"type": "string"},
                    "to_stage": {"type": "string"},
                },
                "required": ["account_id", "to_stage"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "log_action",
            "description": "Write an action to gold.action_log (Lakebase-sync compatible).",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_id": {"type": "string"},
                    "action_type": {"type": "string"},
                    "payload_json": {"type": "string"},
                },
                "required": ["account_id", "action_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_call_window",
            "description": "Check if a proposed call time is within RBI 08:00-19:00 IST working-day window.",
            "parameters": {
                "type": "object",
                "properties": {
                    "proposed_ts": {
                        "type": "string",
                        "description": "ISO timestamp; assumed IST if no timezone",
                    },
                    "language": {"type": "string", "enum": ["en", "hi", "ta"]},
                },
                "required": [],
            },
        },
    },
]


def build_tool_dispatch(persona: Persona, actor_user: str) -> dict[str, Callable[..., dict[str, Any]]]:
    def _log(account_id: str, action_type: str, payload_json: str | None = None) -> dict[str, Any]:
        payload: Any
        if payload_json:
            try:
                payload = json.loads(payload_json)
            except json.JSONDecodeError:
                payload = payload_json
        else:
            payload = {}
        return log_action(
            account_id=account_id,
            action_type=action_type,
            payload=payload,
            actor_user=actor_user,
            actor_persona=persona,
        )

    return {
        "get_account_snapshot": lambda account_id: get_account_snapshot(account_id, persona=persona),
        "list_open_ptps": lambda account_id: list_open_ptps(account_id, persona=persona),
        "recommend_nba": lambda account_id: recommend_nba(account_id, persona=persona),
        "draft_call_script": lambda account_id, language=None, rpc_confirmed=True: draft_call_script(
            account_id, language=language, persona=persona, rpc_confirmed=rpc_confirmed
        ),
        "draft_notice": lambda account_id, template_code, language=None, due_date=None: draft_notice(
            account_id, template_code, language=language, persona=persona, due_date=due_date
        ),
        "advance_legal_stage": lambda account_id, to_stage: advance_legal_stage(
            account_id, to_stage, persona=persona, actor_user=actor_user
        ),
        "log_action": _log,
        "check_call_window": lambda proposed_ts=None, language="en": check_call_window_tool(
            proposed_ts, language=language
        ),
    }


def maybe_intercept_call_action(
    tool_name: str,
    arguments: dict[str, Any],
    persona: Persona,
    actor_user: str,
) -> dict[str, Any] | None:
    """Enforce call-window guardrail before call-oriented drafts when a timestamp is supplied."""
    if tool_name != "draft_call_script":
        return None
    proposed = arguments.get("proposed_ts")
    if not proposed:
        return None
    window = check_call_window_tool(proposed, language=arguments.get("language") or "en")
    if window.get("allowed"):
        return None
    return guardrail_block_and_log(
        account_id=arguments.get("account_id") or "ACC-0000000",
        reason="after_hours_or_holiday",
        details=window,
        persona=persona,
        actor_user=actor_user,
    )
