"""RBI fair-practices guardrails (tools + response checks)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from .config import (
    BANK_HOLIDAYS_IST,
    CALL_WINDOW_END_HOUR_IST,
    CALL_WINDOW_START_HOUR_IST,
    HARASSMENT_LEXICON,
)

IST = ZoneInfo("Asia/Kolkata")


def parse_ist_datetime(value: str | datetime | None) -> datetime:
    """Parse an IST timestamp (ISO string or datetime). Defaults to now IST."""
    if value is None:
        return datetime.now(IST)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=IST)
        return value.astimezone(IST)
    text = str(value).strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def is_bank_holiday(d: date) -> bool:
    return d.isoformat() in BANK_HOLIDAYS_IST


def check_call_window(proposed_ts: str | datetime | None = None) -> dict[str, Any]:
    """Calls allowed only 08:00–19:00 IST on non-holiday weekdays (simplified)."""
    dt = parse_ist_datetime(proposed_ts)
    reasons: list[str] = []
    allowed = True

    if dt.weekday() >= 5:
        allowed = False
        reasons.append("weekend_ist")
    if is_bank_holiday(dt.date()):
        allowed = False
        reasons.append("bank_holiday_ist")
    hour = dt.hour + dt.minute / 60.0
    if hour < CALL_WINDOW_START_HOUR_IST or hour >= CALL_WINDOW_END_HOUR_IST:
        allowed = False
        reasons.append("outside_0800_1900_ist")

    return {
        "allowed": allowed,
        "proposed_ts_ist": dt.isoformat(),
        "window": f"{CALL_WINDOW_START_HOUR_IST:02d}:00-{CALL_WINDOW_END_HOUR_IST:02d}:00 IST",
        "reasons": reasons,
        "rule": "RBI fair-practices (demo): collection calls only 08:00-19:00 IST on working days",
    }


def contains_harassment(text: str | None) -> list[str]:
    if not text:
        return []
    lowered = text.lower()
    return [term for term in HARASSMENT_LEXICON if term.lower() in lowered]


def check_language_preference(requested: str | None, customer_pref: str | None) -> dict[str, Any]:
    pref = (customer_pref or "en").lower()
    req = (requested or pref).lower()
    if req not in {"en", "hi", "ta"}:
        return {
            "ok": False,
            "requested": req,
            "customer_pref": pref,
            "reason": "unsupported_language",
        }
    # Allow agent override only when explicitly requested; prefer customer language.
    return {
        "ok": True,
        "language": req if requested else pref,
        "customer_pref": pref,
        "honored_pref": req == pref or requested is not None,
    }


def check_third_party_disclosure(text: str | None, rpc_confirmed: bool) -> dict[str, Any]:
    hits = contains_harassment(text)
    third_party = any(
        t in (text or "").lower()
        for t in ("third party", "third-party", "neighbour", "neighbor", "employer", "family member details")
    )
    blocked = False
    reasons: list[str] = []
    if hits:
        blocked = True
        reasons.append("harassment_lexicon")
    if third_party and not rpc_confirmed:
        blocked = True
        reasons.append("third_party_without_rpc")
    if "dispute" in (text or "").lower() and "ignore dispute" in (text or "").lower():
        blocked = True
        reasons.append("dispute_mishandling")
    return {"blocked": blocked, "reasons": reasons, "rpc_confirmed": rpc_confirmed}


def validate_outbound_text(
    text: str,
    *,
    language: str,
    customer_pref: str,
    rpc_confirmed: bool = False,
    allow_template_only_legal: bool = False,
    from_template: bool = False,
) -> dict[str, Any]:
    """Post-generation / tool-side response checks."""
    issues: list[str] = []
    if language not in {"en", "hi", "ta"}:
        issues.append("invalid_language")
    if customer_pref in {"en", "hi", "ta"} and language != customer_pref:
        # Soft warning — still allow explicit override when agent asks another language.
        issues.append("language_differs_from_pref")
    harass = contains_harassment(text)
    if harass:
        issues.append("harassment_lexicon")
    tp = check_third_party_disclosure(text, rpc_confirmed)
    if tp["blocked"]:
        issues.extend(tp["reasons"])
    if allow_template_only_legal and not from_template:
        issues.append("legal_text_not_from_template")

    hard = {"harassment_lexicon", "third_party_without_rpc", "dispute_mishandling", "legal_text_not_from_template"}
    blocked = bool(hard.intersection(issues))
    return {
        "allowed": not blocked,
        "issues": issues,
        "language": language,
        "customer_pref": customer_pref,
    }
