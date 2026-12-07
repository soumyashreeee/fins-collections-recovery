#!/usr/bin/env python3
"""Deploy M3 gold helpers + Metric Views via SQL Statements API.

Note: `databricks experimental aitools tools query --file` strips leading YAML
indentation inside AS $$ ... $$, which breaks Metric View definitions. Prefer
this script (or any client that preserves whitespace).
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "c51274e45c15c41f")
HOST = os.environ["DATABRICKS_HOST"].rstrip("/")
TOKEN = os.environ["DATABRICKS_TOKEN"]

ORDER = [
    "00_helpers.sql",
    "01_mv_portfolio_kpis.sql",
    "02_mv_ptp_kpis.sql",
    "03_mv_contact_ops_kpis.sql",
    "04_mv_nach_bounce_kpis.sql",
    "05_mv_legal_funnel_kpis.sql",
    "06_mv_roll_flow_kpis.sql",
    "07_mv_cost_to_collect_kpis.sql",
]


def split_statements(sql: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    in_dollar = False
    i = 0
    while i < len(sql):
        if sql.startswith("$$", i):
            in_dollar = not in_dollar
            buf.append("$$")
            i += 2
            continue
        ch = sql[i]
        if ch == ";" and not in_dollar:
            stmt = "".join(buf).strip()
            if stmt:
                parts.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def run_sql(statement: str, wait_timeout: str = "50s") -> dict:
    body = json.dumps(
        {
            "warehouse_id": WAREHOUSE_ID,
            "statement": statement,
            "wait_timeout": wait_timeout,
        }
    ).encode()
    req = urllib.request.Request(
        f"{HOST}/api/2.0/sql/statements",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.load(resp)
    state = data.get("status", {}).get("state")
    while state in ("PENDING", "RUNNING"):
        time.sleep(2)
        req2 = urllib.request.Request(
            f"{HOST}/api/2.0/sql/statements/{data['statement_id']}",
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
        with urllib.request.urlopen(req2) as resp2:
            data = json.load(resp2)
        state = data.get("status", {}).get("state")
    return data


def main() -> int:
    for name in ORDER:
        path = SQL_DIR / name
        text = path.read_text()
        # Drop pure comment-only leading lines for helpers clarity; keep YAML indent.
        stmts = split_statements(text)
        print(f"=== {name} ({len(stmts)} statement(s)) ===")
        for idx, stmt in enumerate(stmts, 1):
            code_lines = [
                ln for ln in stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")
            ]
            if not code_lines:
                continue
            print(f"-- stmt {idx}: {code_lines[0][:90]}")
            try:
                data = run_sql(stmt, wait_timeout="50s")
            except urllib.error.HTTPError as exc:
                print(exc.read().decode()[:2000])
                return 1
            state = data.get("status", {}).get("state")
            err = data.get("status", {}).get("error")
            print("state", state)
            if state != "SUCCEEDED":
                print(json.dumps(err, indent=2)[:2000])
                return 1
    print("All metric SQL deployed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
