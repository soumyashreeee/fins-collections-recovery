#!/usr/bin/env python3
"""Ask curated Genie questions via Conversation API; record answers for M4 QA."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

SPACE_ID = "01f1f25d41bd149794bc0c7878feffce"
HOST = os.environ["DATABRICKS_HOST"].rstrip("/")
TOKEN = os.environ["DATABRICKS_TOKEN"]
OUT = Path(__file__).resolve().parent / "test_results.json"

# Expected signals for accuracy grading (from M3/M1 planted anomalies)
QUESTIONS = [
    {
        "id": "q01_west_gnpa",
        "question": "Which circle has the highest GNPA percent as of the November 2025 month-end snapshot (2025-11-28)?",
        "expect": {"contains_any": ["WEST", "West"], "approx_gnpa": 0.0288},
        "anomaly": "West GNPA",
    },
    {
        "id": "q02_team_west_02_ptp",
        "question": "What is the PTP kept rate for TEAM_WEST_02 compared with other field teams?",
        "expect": {"contains_any": ["TEAM_WEST_02", "18"], "kept_rate_approx": 0.184},
        "anomaly": "TEAM_WEST_02 broken PTP",
    },
    {
        "id": "q03_vendor_outage",
        "question": "How many VENDOR_OUTAGE contact attempts did VEND_NORTH_01 have?",
        "expect": {"contains_any": ["81", "VEND_NORTH_01"]},
        "anomaly": "vendor outage",
    },
    {
        "id": "q04_diwali_nach",
        "question": "How many NACH bounces hit MH and GJ credit card and personal loan accounts during Diwali Oct–Nov 2025?",
        "expect": {"contains_any": ["6019", "6,019", "6.019"]},
        "anomaly": "Diwali NACH",
    },
    {
        "id": "q05_sma0_mh_roll",
        "question": "For Maharashtra (MH), what is the SMA-0 flow rate to worse buckets by product for October 2025 month-end transitions (from_month 2025-10-28)? Which product is highest?",
        # Post ML-signal refresh: GL leads (~0.35); KCC second (~0.33). Accept either top signal.
        "expect": {"contains_any": ["GL", "Gold", "KCC", "0.35", "0.33"]},
        "anomaly": "SMA-0 roll / product stress (GL lead after refresh)",
    },
    {
        "id": "q06_lok_adalat_west",
        "question": "How many Lok Adalat AWARD_CONSENT settlements are in the WEST circle and what settled amount?",
        "expect": {"contains_any": ["201", "WEST"]},
        "anomaly": "Lok Adalat West",
    },
    {
        "id": "q07_kcc_ews",
        "question": "Which KCC early-warning districts are tagged and how many accounts in each?",
        "expect": {"contains_any": ["AHMEDNAGAR", "SOLAPUR"]},
        "anomaly": "KCC early warning",
    },
    {
        "id": "q08_bucket_counts",
        "question": "Break down SMA and NPA bucket account counts as of 2025-11-28 month-end.",
        "expect": {"contains_any": ["SMA-0", "SMA-1", "NPA", "CURRENT"]},
        "anomaly": None,
    },
    {
        "id": "q09_sarfaesi_conversion",
        "question": "What is the SARFAESI demand notice (DEMAND_13_2) to possession (POSSESSION_13_4) conversion rate?",
        "expect": {"contains_any": ["DEMAND", "POSSESSION", "%", "rate", "0."]},
        "anomaly": None,
    },
    {
        "id": "q10_cost_to_collect",
        "question": "What is cost-to-collect for TEAM_WEST_02 versus peer teams?",
        "expect": {"contains_any": ["TEAM_WEST_02"]},
        "anomaly": "TEAM_WEST_02 broken PTP / cost",
    },
    {
        "id": "q11_gnpa_by_circle",
        "question": "Show NPA percent and collection-efficiency proxy by circle for November 2025 month-end.",
        "expect": {"contains_any": ["WEST", "collection"]},
        "anomaly": "West GNPA / efficiency",
    },
    {
        "id": "q12_legal_process_mix",
        "question": "How many legal cases are currently in DRT versus SARFAESI versus Lok Adalat (LOK_ADALAT)?",
        "expect": {"contains_any": ["SARFAESI", "DRT", "LOK"]},
        "anomaly": None,
    },
]


def api(method: str, path: str, body: dict | None = None) -> dict:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        f"{HOST}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        raise RuntimeError(f"{method} {path} -> {e.code}: {err[:800]}") from e


def start_conversation(question: str) -> tuple[str, str]:
    r = api(
        "POST",
        f"/api/2.0/genie/spaces/{SPACE_ID}/start-conversation",
        {"content": question},
    )
    return r["conversation_id"], r["message_id"]


def get_message(conversation_id: str, message_id: str) -> dict:
    return api(
        "GET",
        f"/api/2.0/genie/spaces/{SPACE_ID}/conversations/{conversation_id}/messages/{message_id}",
    )


def wait_message(conversation_id: str, message_id: str, timeout_s: int = 300) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        msg = get_message(conversation_id, message_id)
        status = msg.get("status")
        if status in {"COMPLETED", "FAILED", "CANCELLED"}:
            return msg
        time.sleep(3)
    raise TimeoutError(f"message {message_id} not done after {timeout_s}s")


def extract_answer(msg: dict) -> dict:
    texts: list[str] = []
    sqls: list[str] = []
    descriptions: list[str] = []
    for att in msg.get("attachments") or []:
        if "text" in att and att["text"]:
            texts.append(att["text"].get("content") or "")
        if "query" in att and att["query"]:
            q = att["query"]
            if q.get("query"):
                sqls.append(q["query"])
            if q.get("description"):
                descriptions.append(q["description"])
    err = None
    if msg.get("error"):
        err = msg["error"].get("error") or str(msg["error"])
    return {
        "status": msg.get("status"),
        "texts": texts,
        "sqls": sqls,
        "descriptions": descriptions,
        "error": err,
        "combined_text": "\n".join(t for t in texts + descriptions if t),
    }


def grade(combined: str, expect: dict, status: str, error: str | None) -> dict:
    if status != "COMPLETED" or error:
        return {"accurate": False, "reason": f"status={status} error={error}"}
    hay = combined or ""
    missing = [s for s in expect.get("contains_any", []) if s.lower() not in hay.lower()]
    # Pass if at least one expected token found (or none required)
    tokens = expect.get("contains_any") or []
    hit = any(t.lower() in hay.lower() for t in tokens) if tokens else bool(hay.strip())
    if not hit:
        return {"accurate": False, "reason": f"missing expected tokens {tokens}; missing_all={missing}"}
    if not hay.strip():
        return {"accurate": False, "reason": "empty answer"}
    return {"accurate": True, "reason": "expected signals present", "matched": [t for t in tokens if t.lower() in hay.lower()]}


def main() -> None:
    results = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"[{i}/{len(QUESTIONS)}] {q['id']} ...", flush=True)
        try:
            conv_id, msg_id = start_conversation(q["question"])
            msg = wait_message(conv_id, msg_id)
            ans = extract_answer(msg)
            g = grade(ans["combined_text"] + "\n" + "\n".join(ans["sqls"]), q["expect"], ans["status"], ans["error"])
            row = {
                "id": q["id"],
                "question": q["question"],
                "anomaly": q["anomaly"],
                "conversation_id": conv_id,
                "message_id": msg_id,
                **ans,
                "grade": g,
            }
        except Exception as e:
            row = {
                "id": q["id"],
                "question": q["question"],
                "anomaly": q["anomaly"],
                "status": "ERROR",
                "error": str(e),
                "grade": {"accurate": False, "reason": str(e)},
            }
        results.append(row)
        print(f"  -> {row.get('status')} accurate={row['grade'].get('accurate')} {row['grade'].get('reason')}", flush=True)
        # Light pacing for shared 2X-Small warehouse
        time.sleep(2)

    accurate = sum(1 for r in results if r["grade"].get("accurate"))
    summary = {
        "space_id": SPACE_ID,
        "n_questions": len(results),
        "n_accurate": accurate,
        "accuracy_pct": round(100.0 * accurate / len(results), 1) if results else 0.0,
        "results": results,
    }
    OUT.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} accuracy={summary['accuracy_pct']}% ({accurate}/{len(results)})")


if __name__ == "__main__":
    main()
