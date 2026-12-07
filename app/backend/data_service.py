"""Serving layer with Lakebase primary + Delta circuit-breaker fallback."""

from __future__ import annotations

import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from . import delta_client, lakebase_client
from .config import (
    AGENT_ALLOWED_CIRCLES,
    AS_OF_DATE,
    CATALOG,
    LB_PING_TIMEOUT_S,
    LEGAL_STAGES,
    LEGAL_TRANSITIONS,
    PERSONAS,
)

_state_lock = threading.Lock()
_serving_mode = "lakebase"  # lakebase | delta
_last_ping: dict[str, Any] = {"ok": None}
_warm_started = False


def _circle_filter_sql(persona: str, alias: str = "") -> str:
    prefix = f"{alias}." if alias else ""
    if persona == "agent":
        circles = ", ".join(f"'{c}'" for c in AGENT_ALLOWED_CIRCLES)
        return f" AND {prefix}circle IN ({circles})"
    return ""


def _mask_for_persona(row: dict[str, Any], persona: str) -> dict[str, Any]:
    out = dict(row)
    if persona == "compliance":
        return out
    # Already masked in Lakebase sync from app views; for executive initials on name
    if persona == "executive" and out.get("customer_name"):
        name = str(out["customer_name"])
        parts = name.replace("XXXX", "").split()
        if parts and not name.startswith("XXXX"):
            initials = " ".join((p[0] + ".") for p in parts if p)
            if initials:
                out["customer_name"] = initials
    # Never show unmasked if sync somehow included full values for non-compliance
    for col in ("aadhaar_synth", "pan_synth", "phone_synth"):
        val = str(out.get(col) or "")
        if persona != "compliance" and val and "X" not in val and len(val) >= 4:
            if col == "aadhaar_synth":
                out[col] = "XXXX-XXXX-" + val[-4:]
            else:
                out[col] = "XXXXXX" + val[-4:]
    return out


def warm_up() -> dict[str, Any]:
    global _warm_started, _serving_mode, _last_ping
    _warm_started = True
    ping = lakebase_client.ping(timeout=LB_PING_TIMEOUT_S)
    with _state_lock:
        _last_ping = ping
        _serving_mode = "lakebase" if ping.get("ok") else "delta"
    return {"serving": _serving_mode, "ping": ping, "warmed": True}


def health() -> dict[str, Any]:
    ping = lakebase_client.ping(timeout=LB_PING_TIMEOUT_S)
    with _state_lock:
        global _serving_mode, _last_ping
        _last_ping = ping
        if ping.get("ok") and ping.get("elapsed_s", 99) <= LB_PING_TIMEOUT_S:
            _serving_mode = "lakebase"
        else:
            _serving_mode = "delta"
        mode = _serving_mode
    return {
        "ok": True,
        "serving": mode,
        "banner": None
        if mode == "lakebase"
        else "Serving: Delta fallback (Lakebase cold/unavailable)",
        "ping": ping,
        "lakebase": lakebase_client.status(),
        "warmed": _warm_started,
        "personas": list(PERSONAS.values()),
    }


def serving_mode() -> str:
    with _state_lock:
        return _serving_mode


def set_persona(persona: str) -> dict[str, Any]:
    if persona not in PERSONAS:
        raise ValueError(f"Unknown persona: {persona}")
    # Persist demo persona map for UC view masking demos
    try:
        delta_client.execute(
            f"""
            DELETE FROM {CATALOG}.governance_demo.demo_persona_map
            WHERE principal = current_user();
            """
        )
        delta_client.execute(
            f"""
            INSERT INTO {CATALOG}.governance_demo.demo_persona_map
            VALUES (current_user(), '{persona}', 'M8 app persona switcher', current_timestamp())
            """
        )
    except Exception as exc:  # noqa: BLE001
        return {"persona": persona, "map_updated": False, "warning": str(exc)[:200], **PERSONAS[persona]}
    return {"persona": persona, "map_updated": True, **PERSONAS[persona]}


def worklist(persona: str = "manager", limit: int = 50, circle: str | None = None) -> dict[str, Any]:
    mode = serving_mode()
    limit = max(1, min(limit, 200))
    if mode == "lakebase":
        try:
            where = "WHERE 1=1" + _circle_filter_sql(persona)
            params: list[Any] = []
            if circle:
                where += " AND circle = %s"
                params.append(circle)
            rows = lakebase_client.query(
                f"""
                SELECT account_id, customer_name, phone_synth, product_code, assigned_team,
                       circle, language_pref, dpd, bucket, os_principal,
                       score_propensity, score_roll_rate, score_early_warning,
                       dialer_priority, nba_action, state_code, segment
                FROM collections_serving.lb_agent_queue
                {where}
                ORDER BY dialer_priority DESC NULLS LAST
                LIMIT {limit}
                """,
                tuple(params) if params else None,
            )
            rows = [_mask_for_persona(r, persona) for r in rows]
            return {"serving": "lakebase", "rows": rows, "count": len(rows)}
        except Exception as exc:  # noqa: BLE001
            with _state_lock:
                global _serving_mode
                _serving_mode = "delta"
            mode = "delta"
            fallback_err = str(exc)[:200]
        else:
            fallback_err = None
    else:
        fallback_err = None

    circle_sql = _circle_filter_sql(persona, "q")
    circle_pred = f" AND q.circle = '{circle}'" if circle else ""
    rows = delta_client.query(
        f"""
        SELECT
          q.account_id, q.customer_name, q.phone_synth, q.product_code, q.assigned_team,
          q.circle, q.language_pref, q.dpd, q.bucket, q.os_principal,
          s.score_propensity, s.score_roll_rate, s.score_early_warning, s.dialer_priority,
          q.state_code, q.segment
        FROM {CATALOG}.app.v_agent_queue q
        LEFT JOIN {CATALOG}.app.v_account_scores s ON q.account_id = s.account_id
        WHERE q.bucket IS NOT NULL AND q.bucket <> 'CURRENT'
        {circle_sql}{circle_pred}
        ORDER BY COALESCE(s.dialer_priority, 0) DESC
        LIMIT {limit}
        """
    )
    for r in rows:
        r["nba_action"] = r.get("nba_action") or "CALL_SOFT_REMINDER"
    rows = [_mask_for_persona(r, persona) for r in rows]
    return {
        "serving": "delta",
        "banner": "Serving: Delta fallback",
        "rows": rows,
        "count": len(rows),
        "fallback_error": fallback_err,
    }


def account_detail(account_id: str, persona: str = "manager") -> dict[str, Any]:
    aid = account_id.replace("'", "")
    mode = serving_mode()
    case = None
    if mode == "lakebase":
        try:
            rows = lakebase_client.query(
                """
                SELECT * FROM collections_serving.lb_case_snapshot
                WHERE account_id = %s
                """
                + _circle_filter_sql(persona),
                (aid,),
            )
            case = rows[0] if rows else None
            ptps = lakebase_client.query(
                """
                SELECT * FROM collections_serving.lb_open_ptp
                WHERE account_id = %s
                ORDER BY due_date DESC NULLS LAST
                LIMIT 20
                """,
                (aid,),
            )
            legal = lakebase_client.query(
                """
                SELECT * FROM collections_serving.lb_legal_timeline
                WHERE account_id = %s
                ORDER BY event_ts ASC
                LIMIT 50
                """,
                (aid,),
            )
            actions = lakebase_client.query(
                """
                SELECT * FROM collections_serving.lb_actions
                WHERE account_id = %s
                ORDER BY action_ts DESC
                LIMIT 30
                """,
                (aid,),
            )
            if case:
                case = _mask_for_persona(case, persona)
                if persona == "compliance":
                    # Enrich with unmasked PII from compliance view
                    pii = delta_client.query(
                        f"""
                        SELECT customer_name, aadhaar_synth, pan_synth, phone_synth
                        FROM {CATALOG}.app.v_customer_pii
                        WHERE customer_id = '{case.get("customer_id")}'
                        LIMIT 1
                        """
                    )
                    if pii:
                        case.update(pii[0])
                        case["pii_policy"] = "unmasked_compliance"
                return {
                    "serving": "lakebase",
                    "account": case,
                    "ptps": ptps,
                    "legal_timeline": legal,
                    "actions": actions,
                    "allowed_transitions": _allowed_transitions(case),
                    "legal_board": _legal_board(case, legal),
                }
        except Exception:  # noqa: BLE001
            with _state_lock:
                _serving_mode = "delta"

    circle_sql = _circle_filter_sql(persona, "c")
    rows = delta_client.query(
        f"""
        SELECT c.*, s.score_propensity, s.score_roll_rate, s.score_early_warning, s.dialer_priority
        FROM {CATALOG}.app.v_case_360 c
        LEFT JOIN {CATALOG}.app.v_account_scores s ON c.account_id = s.account_id
        WHERE c.account_id = '{aid}' {circle_sql}
        LIMIT 1
        """
    )
    if not rows:
        return {"found": False, "account_id": aid, "serving": "delta"}
    case = _mask_for_persona(rows[0], persona)
    if persona == "compliance":
        pii = delta_client.query(
            f"""
            SELECT customer_name, aadhaar_synth, pan_synth, phone_synth
            FROM {CATALOG}.app.v_customer_pii
            WHERE customer_id = '{case.get("customer_id")}'
            LIMIT 1
            """
        )
        if pii:
            case.update(pii[0])
            case["pii_policy"] = "unmasked_compliance"
    ptps = delta_client.query(
        f"""
        SELECT ptp_id, account_id, agent_id, assigned_team, ptp_date, due_date,
               ptp_amount, kept_flag, outcome, circle, state_code
        FROM {CATALOG}.gold.fact_ptp
        WHERE account_id = '{aid}'
        ORDER BY due_date DESC
        LIMIT 20
        """
    )
    legal = delta_client.query(
        f"""
        SELECT e.event_id, e.case_id, lc.account_id, lc.process,
               e.from_stage, e.to_stage, e.event_ts, e.actor_role,
               e.document_type, e.amount_claimed, e.amount_settled
        FROM {CATALOG}.gold.fact_legal_stage_event e
        INNER JOIN {CATALOG}.gold.fact_legal_case lc ON e.case_id = lc.case_id
        WHERE lc.account_id = '{aid}'
        ORDER BY e.event_ts ASC
        LIMIT 50
        """
    )
    actions = delta_client.query(
        f"""
        SELECT * FROM {CATALOG}.gold.action_log
        WHERE account_id = '{aid}'
        ORDER BY action_ts DESC
        LIMIT 30
        """
    )
    return {
        "serving": "delta",
        "banner": "Serving: Delta fallback",
        "account": case,
        "ptps": ptps,
        "legal_timeline": legal,
        "actions": actions,
        "allowed_transitions": _allowed_transitions(case),
        "legal_board": _legal_board(case, legal),
    }


def _allowed_transitions(case: dict[str, Any]) -> list[str]:
    process = case.get("legal_track") or case.get("process")
    stage = case.get("legal_stage") or "NONE"
    if not process:
        return []
    return [to for (p, frm, to) in LEGAL_TRANSITIONS if p == process and frm == (stage or "NONE")]


def _legal_board(case: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
    process = case.get("legal_track")
    current = case.get("legal_stage")
    stages = LEGAL_STAGES.get(process or "", [])
    reached = {e.get("to_stage") for e in events}
    return {
        "process": process,
        "current_stage": current,
        "stages": [
            {
                "stage": s,
                "status": "done" if s in reached and s != current else ("current" if s == current else "pending"),
            }
            for s in stages
        ],
        "allowed_next": _allowed_transitions(case),
    }


def manager_kpis(persona: str = "manager") -> dict[str, Any]:
    mode = serving_mode()
    if mode == "lakebase":
        try:
            circle_sql = _circle_filter_sql(persona)
            rows = lakebase_client.query(
                f"""
                SELECT
                  COUNT(*)::int AS worklist_n,
                  COUNT(*) FILTER (WHERE bucket LIKE 'SMA%')::int AS sma_n,
                  COUNT(*) FILTER (WHERE bucket LIKE 'NPA%')::int AS npa_n,
                  ROUND(AVG(score_propensity)::numeric, 3) AS avg_propensity,
                  ROUND(AVG(dialer_priority)::numeric, 3) AS avg_priority,
                  COUNT(*) FILTER (WHERE nba_action = 'CALL_FOR_PTP')::int AS nba_ptp_n,
                  COUNT(*) FILTER (WHERE language_pref = 'ta')::int AS ta_n,
                  COUNT(*) FILTER (WHERE language_pref = 'hi')::int AS hi_n,
                  COUNT(*) FILTER (WHERE language_pref = 'en')::int AS en_n
                FROM collections_serving.lb_agent_queue
                WHERE 1=1 {circle_sql}
                """
            )
            ptp = lakebase_client.query(
                """
                SELECT
                  COUNT(*)::int AS open_ptp_n,
                  COUNT(*) FILTER (WHERE outcome = 'BROKEN')::int AS broken_n,
                  COUNT(*) FILTER (WHERE outcome = 'KEPT')::int AS kept_n
                FROM collections_serving.lb_open_ptp
                """
            )
            legal = lakebase_client.query(
                """
                SELECT process, COUNT(DISTINCT case_id)::int AS cases
                FROM collections_serving.lb_legal_timeline
                GROUP BY process
                ORDER BY cases DESC
                """
            )
            sync = lakebase_client.query(
                "SELECT last_success_at, row_counts FROM collections_serving.lb_sync_meta WHERE sync_key='main'"
            )
            return {
                "serving": "lakebase",
                "as_of": AS_OF_DATE,
                "kpis": rows[0] if rows else {},
                "ptp": ptp[0] if ptp else {},
                "legal_by_process": legal,
                "sync": sync[0] if sync else {},
                "freshness": "Lakebase synced snapshot",
            }
        except Exception:  # noqa: BLE001
            with _state_lock:
                _serving_mode = "delta"

    circle_sql = _circle_filter_sql(persona, "q")
    rows = delta_client.query(
        f"""
        SELECT
          COUNT(*) AS worklist_n,
          SUM(CASE WHEN q.bucket LIKE 'SMA%' THEN 1 ELSE 0 END) AS sma_n,
          SUM(CASE WHEN q.bucket LIKE 'NPA%' THEN 1 ELSE 0 END) AS npa_n,
          ROUND(AVG(s.score_propensity), 3) AS avg_propensity,
          ROUND(AVG(s.dialer_priority), 3) AS avg_priority
        FROM {CATALOG}.app.v_agent_queue q
        LEFT JOIN {CATALOG}.app.v_account_scores s ON q.account_id = s.account_id
        WHERE q.bucket IS NOT NULL AND q.bucket <> 'CURRENT' {circle_sql}
        """
    )
    return {
        "serving": "delta",
        "banner": "Serving: Delta fallback",
        "as_of": AS_OF_DATE,
        "kpis": rows[0] if rows else {},
        "ptp": {},
        "legal_by_process": [],
        "freshness": "Delta live query",
    }


def log_action(
    account_id: str,
    action_type: str,
    payload: dict[str, Any] | str,
    persona: str = "manager",
    actor_user: str = "app_user",
) -> dict[str, Any]:
    import json as _json

    action_id = f"ACT-{uuid.uuid4().hex[:12]}"
    ts = datetime.now(timezone.utc).isoformat()
    payload_s = payload if isinstance(payload, str) else _json.dumps(payload)
    # Lakebase first
    lb_ok = False
    try:
        lakebase_client.execute(
            """
            INSERT INTO collections_serving.lb_actions
              (action_id, account_id, actor_user, actor_persona, action_type, action_payload, action_ts, synced_to_delta)
            VALUES (%s,%s,%s,%s,%s,%s,NOW(),FALSE)
            """,
            (action_id, account_id, actor_user, persona, action_type, payload_s),
        )
        lb_ok = True
    except Exception:  # noqa: BLE001
        lb_ok = False
    # Async-style append to Delta (sync here for demo reliability)
    try:
        safe_payload = payload_s.replace("'", "''")
        delta_client.execute(
            f"""
            INSERT INTO {CATALOG}.gold.action_log
            VALUES (
              '{action_id}', '{account_id}', '{actor_user}', '{persona}',
              '{action_type}', '{safe_payload}', TIMESTAMP '{ts}'
            )
            """
        )
        if lb_ok:
            lakebase_client.execute(
                "UPDATE collections_serving.lb_actions SET synced_to_delta = TRUE WHERE action_id = %s",
                (action_id,),
            )
        delta_ok = True
    except Exception as exc:  # noqa: BLE001
        delta_ok = False
        return {
            "action_id": action_id,
            "lakebase": lb_ok,
            "delta": delta_ok,
            "error": str(exc)[:200],
        }
    return {"action_id": action_id, "lakebase": lb_ok, "delta": delta_ok, "action_ts": ts}


def create_ptp(
    account_id: str,
    amount: float,
    due_date: str,
    persona: str = "manager",
    actor_user: str = "app_user",
) -> dict[str, Any]:
    ptp_id = f"PTP-APP-{uuid.uuid4().hex[:10]}"
    try:
        lakebase_client.execute(
            """
            INSERT INTO collections_serving.lb_open_ptp
              (ptp_id, account_id, agent_id, assigned_team, ptp_date, due_date, ptp_amount, kept_flag, outcome, circle, state_code)
            VALUES (%s,%s,%s,%s,CURRENT_DATE,%s,%s,FALSE,'OPEN',NULL,NULL)
            ON CONFLICT (ptp_id) DO NOTHING
            """,
            (ptp_id, account_id, actor_user, "APP", due_date, amount),
        )
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:200]}
    logged = log_action(
        account_id,
        "ptp_create",
        {"ptp_id": ptp_id, "amount": amount, "due_date": due_date},
        persona=persona,
        actor_user=actor_user,
    )
    return {"ok": True, "ptp_id": ptp_id, "log": logged}


def advance_legal(
    account_id: str,
    to_stage: str,
    persona: str = "manager",
    actor_user: str = "app_user",
) -> dict[str, Any]:
    detail = account_detail(account_id, persona=persona)
    case = detail.get("account") or {}
    process = case.get("legal_track")
    from_stage = case.get("legal_stage") or "NONE"
    if (process, from_stage, to_stage) not in LEGAL_TRANSITIONS:
        return {
            "ok": False,
            "blocked": True,
            "reason": "invalid_transition",
            "from_stage": from_stage,
            "to_stage": to_stage,
            "allowed": detail.get("allowed_transitions", []),
        }
    logged = log_action(
        account_id,
        "legal_stage_advance",
        {
            "process": process,
            "from_stage": from_stage,
            "to_stage": to_stage,
            "note": "Validated transition; gold SCD mutated in later milestone / demo log only",
        },
        persona=persona,
        actor_user=actor_user,
    )
    # Reflect intent on Lakebase snapshot for demo board
    try:
        lakebase_client.execute(
            """
            UPDATE collections_serving.lb_case_snapshot
            SET legal_stage = %s, synced_at = NOW()
            WHERE account_id = %s
            """,
            (to_stage, account_id),
        )
    except Exception:  # noqa: BLE001
        pass
    return {"ok": True, "from_stage": from_stage, "to_stage": to_stage, "log": logged}
