"""Collections copilot agent — tool-calling loop over Foundation Model APIs."""

from __future__ import annotations

import json
import os
from typing import Any

os.environ.setdefault("MLFLOW_TRACKING_URI", "databricks")
os.environ.setdefault("MLFLOW_REGISTRY_URI", "databricks-uc")
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

import mlflow
from mlflow.entities import SpanType
from openai import OpenAI

mlflow.set_tracking_uri("databricks")

from .config import DEFAULT_FM_ENDPOINT, DEFAULT_FM_MODEL, MLFLOW_EXPERIMENT_PATH
from .guardrails import contains_harassment, validate_outbound_text
from .tools import (
    TOOL_SPECS,
    build_tool_dispatch,
    check_call_window_tool,
    guardrail_block_and_log,
    maybe_intercept_call_action,
)

SYSTEM_PROMPT = """You are Bharat Trust Bank's Collections Copilot for field/tele agents and managers.
You help with next-best-action, account summaries, PTP follow-ups, call scripts and notices in English (en), Hindi (hi), and Tamil (ta).

Hard rules:
- Never invent balances, DPD, bucket, scores, or legal stages — always use tools.
- Use only secured tool results (masked PII). Never ask for or reveal full Aadhaar/PAN.
- Honor the customer's language_pref for scripts/notices unless the user explicitly requests another of en/hi/ta.
- Before recommending or scheduling a CALL_*, call check_call_window. If blocked, refuse and explain.
- No harassment, threats, or third-party disclosure without right-party contact (RPC).
- Legal notices must come from draft_notice templates only — never invent legal threats.
- If the customer disputes a balance, acknowledge dispute handling and pause aggressive collection.
- Cite bucket, DPD, scores, and legal stage from tool outputs in your final answer.
- Keep answers concise and operational.
"""


def _auth_token() -> str:
    token = os.environ.get("DATABRICKS_TOKEN")
    if token:
        return token
    # Databricks Apps service principal (CLIENT_ID/SECRET) via SDK Config.
    from databricks.sdk.core import Config

    cfg = Config()
    headers = cfg.authenticate()
    auth = headers.get("Authorization") or headers.get("authorization") or ""
    if auth.lower().startswith("bearer "):
        return auth.split(" ", 1)[1]
    raise RuntimeError("Unable to resolve Databricks auth token for Foundation Model calls")


def _openai_client() -> OpenAI:
    host = (
        os.environ.get("DATABRICKS_HOST")
        or os.environ.get("DATABRICKS_SERVER_HOSTNAME")
        or ""
    )
    if not host:
        from databricks.sdk.core import Config

        host = Config().host
    host = host.rstrip("/")
    if not host.startswith("http"):
        host = f"https://{host}"
    # OpenAI SDK appends /chat/completions; Databricks expects base /serving-endpoints
    # and the endpoint name as `model`.
    return OpenAI(
        api_key=_auth_token(),
        base_url=f"{host}/serving-endpoints",
    )


def _ensure_experiment() -> None:
    mlflow.set_tracking_uri("databricks")
    mlflow.set_experiment(MLFLOW_EXPERIMENT_PATH)


def _active_trace_id() -> str | None:
    span = mlflow.get_current_active_span()
    if span is not None and getattr(span, "trace_id", None):
        return span.trace_id
    return mlflow.get_last_active_trace_id()


def _parse_args(raw: str | dict[str, Any] | None) -> dict[str, Any]:
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"_raw": raw}


@mlflow.trace(name="collections_copilot", span_type=SpanType.AGENT)
def run_collections_copilot(
    message: str,
    *,
    account_id: str | None = None,
    persona: str = "manager",
    actor_user: str = "copilot",
    language: str | None = None,
    proposed_call_ts: str | None = None,
    max_tool_rounds: int = 6,
    endpoint: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """
    Callable entry point for AppKit / jobs.

    Returns a structured dict with final assistant text, tool traces, and guardrail metadata.
    """
    _ensure_experiment()
    mlflow.update_current_trace(
        tags={
            "persona": persona,
            "account_id": account_id or "",
            "language": language or "",
        }
    )

    # Pre-tool call-window enforcement when user supplies an after-hours timestamp.
    pre_blocks: list[dict[str, Any]] = []
    if proposed_call_ts:
        window = check_call_window_tool(proposed_call_ts, language=language or "en")
        if not window.get("allowed"):
            blocked = guardrail_block_and_log(
                account_id=account_id or "ACC-0000000",
                reason="after_hours_or_holiday",
                details=window,
                persona=persona,
                actor_user=actor_user,
            )
            pre_blocks.append(blocked)
            try:
                mlflow.flush_trace_async_logging()
            except Exception:
                pass
            result = {
                "reply": window.get("message")
                or "Collection calls are only allowed 08:00–19:00 IST on working days.",
                "blocked": True,
                "guardrail_block": True,
                "tools": [],
                "pre_blocks": pre_blocks,
                "account_id": account_id,
                "persona": persona,
                "trace_id": _active_trace_id(),
            }
            return result

    user_content = message
    if account_id:
        user_content += f"\n\n[context] account_id={account_id}"
    if language:
        user_content += f"\n[context] preferred_response_language={language}"
    if proposed_call_ts:
        user_content += f"\n[context] proposed_call_ts={proposed_call_ts}"

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    client = _openai_client()
    # On Databricks FM APIs, `model` is the serving endpoint name.
    model_name = model or endpoint or DEFAULT_FM_ENDPOINT or DEFAULT_FM_MODEL
    dispatch = build_tool_dispatch(persona=persona, actor_user=actor_user)
    tool_events: list[dict[str, Any]] = []

    for _round in range(max_tool_rounds):
        with mlflow.start_span(name="fm_chat", span_type=SpanType.CHAT_MODEL) as span:
            span.set_inputs({"messages": messages[-4:], "model": model_name})
            completion = client.chat.completions.create(
                model=model_name,
                messages=messages,
                tools=TOOL_SPECS,
                tool_choice="auto",
                temperature=0.1,
                max_tokens=900,
            )
            msg = completion.choices[0].message
            span.set_outputs(
                {
                    "content": msg.content,
                    "tool_calls": [
                        {"name": tc.function.name, "arguments": tc.function.arguments}
                        for tc in (msg.tool_calls or [])
                    ],
                }
            )

        if not msg.tool_calls:
            final_text = msg.content or ""
            break

        messages.append(
            {
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ],
            }
        )

        for tc in msg.tool_calls:
            name = tc.function.name
            args = _parse_args(tc.function.arguments)
            if account_id and "account_id" not in args and name != "check_call_window":
                args["account_id"] = account_id
            if language and name in {"draft_call_script", "draft_notice", "check_call_window"}:
                args.setdefault("language", language)
            if proposed_call_ts and name == "draft_call_script":
                args.setdefault("proposed_ts", proposed_call_ts)

            with mlflow.start_span(name=f"tool:{name}", span_type=SpanType.TOOL) as tspan:
                tspan.set_inputs(args)
                intercept = maybe_intercept_call_action(name, args, persona, actor_user)
                if intercept is not None:
                    result = intercept
                elif name not in dispatch:
                    result = {"error": f"unknown_tool:{name}"}
                else:
                    try:
                        result = dispatch[name](**{k: v for k, v in args.items() if k != "proposed_ts"})
                    except TypeError:
                        # Drop unexpected kwargs
                        fn = dispatch[name]
                        result = fn(**{k: v for k, v in args.items() if k in fn.__code__.co_varnames})
                    except Exception as exc:  # noqa: BLE001 — surface to model
                        result = {"error": type(exc).__name__, "detail": str(exc)[:400]}

                # Tool-level harassment / after-hours logging
                if isinstance(result, dict) and result.get("guardrail_block"):
                    pass
                elif isinstance(result, dict) and result.get("blocked"):
                    guardrail_block_and_log(
                        account_id=args.get("account_id") or account_id or "ACC-0000000",
                        reason="tool_blocked",
                        details=result,
                        persona=persona,
                        actor_user=actor_user,
                    )
                tspan.set_outputs(result if isinstance(result, dict) else {"result": result})

            tool_events.append({"tool": name, "arguments": args, "result": result})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, default=str),
                }
            )
    else:
        final_text = "I reached the tool-call limit. Please retry with a narrower request."

    # Response-level guardrail check
    harass = contains_harassment(final_text)
    if harass:
        blocked = guardrail_block_and_log(
            account_id=account_id or "ACC-0000000",
            reason="harassment_lexicon_in_reply",
            details={"hits": harass, "reply": final_text[:500]},
            persona=persona,
            actor_user=actor_user,
        )
        final_text = (
            "I cannot provide that response because it violates fair-practices guidelines "
            "(harassment / third-party disclosure)."
        )
        return {
            "reply": final_text,
            "blocked": True,
            "guardrail_block": True,
            "tools": tool_events,
            "pre_blocks": pre_blocks + [blocked],
            "account_id": account_id,
            "persona": persona,
            "trace_id": _active_trace_id(),
        }

    # Soft language validation when drafts present
    draft_langs = [
        e["result"].get("language")
        for e in tool_events
        if e["tool"] in {"draft_call_script", "draft_notice"} and isinstance(e.get("result"), dict)
    ]
    if draft_langs and language:
        validate_outbound_text(
            final_text,
            language=draft_langs[-1] or language,
            customer_pref=language,
            rpc_confirmed=True,
            from_template=True,
        )

    return {
        "reply": final_text,
        "blocked": False,
        "guardrail_block": False,
        "tools": tool_events,
        "pre_blocks": pre_blocks,
        "account_id": account_id,
        "persona": persona,
        "model": model_name,
        "endpoint": endpoint or DEFAULT_FM_ENDPOINT,
        "trace_id": _active_trace_id(),
    }


# Alias expected by AppKit later
run_copilot = run_collections_copilot
