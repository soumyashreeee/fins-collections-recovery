#!/usr/bin/env python3
"""Lakebase sync Job — idempotent upsert from gold/app views (not online tables).

Free Edition: scheduled Job after gold refresh. If Lakebase is down, skip without
failing the whole pipeline (alert-only posture for the caller).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from databricks import sql

CATALOG = "demo_collections_recovery"
AS_OF = "2025-11-28"
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "c51274e45c15c41f")
ENDPOINT = os.environ.get(
    "LAKEBASE_ENDPOINT",
    "projects/demo-collections-lb/branches/production/endpoints/primary",
)
PGHOST = os.environ.get(
    "PGHOST",
    "ep-round-hall-d892xc17.database.us-east-2.cloud.databricks.com",
)
PGDATABASE = os.environ.get("PGDATABASE", "databricks_postgres")
PGUSER = os.environ.get("PGUSER")  # email / SP client id
QUEUE_LIMIT = int(os.environ.get("LB_QUEUE_LIMIT", "5000"))
CASE_LIMIT = int(os.environ.get("LB_CASE_LIMIT", "8000"))
PTP_LIMIT = int(os.environ.get("LB_PTP_LIMIT", "15000"))
LEGAL_LIMIT = int(os.environ.get("LB_LEGAL_LIMIT", "20000"))

# spark_python_task often does not define file path attr. Prefer CWD + known bundle paths.
_HERE = Path.cwd()
SCHEMA_SQL = _HERE / "schema.sql"
for candidate in (
    _HERE / "schema.sql",
    Path("app/lakebase/schema.sql"),
    Path("/Workspace/Users/soumyashree.patra@gmail.com/.bundle/collections-recovery-demo/dev/files/app/lakebase/schema.sql"),
):
    if candidate.exists():
        SCHEMA_SQL = candidate
        break


def _host() -> str:
    return os.environ["DATABRICKS_HOST"].replace("https://", "").rstrip("/")


def _token() -> str:
    return os.environ["DATABRICKS_TOKEN"]


def delta_query(sql_text: str) -> list[dict[str, Any]]:
    with sql.connect(
        server_hostname=_host(),
        http_path=f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
        access_token=_token(),
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(sql_text)
            if cur.description is None:
                return []
            cols = [d[0] for d in cur.description]
            out = []
            for row in cur.fetchall():
                d = dict(zip(cols, row))
                for k, v in list(d.items()):
                    if hasattr(v, "isoformat"):
                        d[k] = v.isoformat()
                out.append(d)
            return out


def _nba(row: dict[str, Any]) -> str:
    propensity = float(row.get("score_propensity") or 0.0)
    roll = float(row.get("score_roll_rate") or 0.0)
    ews = float(row.get("score_early_warning") or 0.0)
    bucket = row.get("bucket") or "CURRENT"
    legal_stage = row.get("legal_stage")
    if legal_stage in {"SALE_NOTICE", "SALE_COMPLETED", "EXECUTION", "AWARD_CONSENT"}:
        return "LEGAL_MONITOR"
    if bucket == "CURRENT" and propensity < 0.4 and ews >= 0.55:
        return "EWS_OUTREACH"
    if bucket != "CURRENT" and propensity >= 0.65:
        return "CALL_FOR_PTP"
    if bucket in {"SMA-1", "SMA-2", "NPA_SUBSTANDARD"} and roll >= 0.55 and propensity < 0.45:
        return "FIELD_VISIT"
    if bucket in {"SMA-2", "NPA_SUBSTANDARD"} and row.get("legal_track"):
        return "LEGAL_REVIEW"
    if bucket != "CURRENT":
        return "CALL_SOFT_REMINDER"
    return "NO_ACTION"


def pg_connect():
    import psycopg2
    from databricks.sdk import WorkspaceClient

    # Prefer SDK — Job/serverless images and some CLI builds lack `databricks postgres`.
    w = WorkspaceClient()
    token = w.postgres.generate_database_credential(endpoint=ENDPOINT).token
    user = PGUSER or w.current_user.me().user_name or "soumyashree.patra@gmail.com"
    return psycopg2.connect(
        host=PGHOST,
        dbname=PGDATABASE,
        user=user,
        password=token,
        port=int(os.environ.get("PGPORT", "5432")),
        sslmode="require",
        connect_timeout=45,
    )


def _schema_sql_text() -> str:
    if SCHEMA_SQL.exists():
        return SCHEMA_SQL.read_text()
    # Inline fallback when spark_python_task cwd lacks schema.sql
    return """
CREATE SCHEMA IF NOT EXISTS collections_serving;
CREATE TABLE IF NOT EXISTS collections_serving.lb_case_snapshot (
  account_id TEXT PRIMARY KEY, customer_id TEXT, customer_name TEXT,
  aadhaar_synth TEXT, pan_synth TEXT, phone_synth TEXT, product_code TEXT,
  sanctioned_amount DOUBLE PRECISION, assigned_team TEXT, agent_id TEXT,
  state_code TEXT, circle TEXT, language_pref TEXT, segment TEXT, dpd INTEGER,
  bucket TEXT, os_principal DOUBLE PRECISION, os_interest DOUBLE PRECISION,
  npa_flag BOOLEAN, case_id TEXT, legal_track TEXT, legal_stage TEXT,
  legal_status TEXT, score_propensity DOUBLE PRECISION, score_roll_rate DOUBLE PRECISION,
  score_early_warning DOUBLE PRECISION, dialer_priority DOUBLE PRECISION,
  nba_action TEXT, synced_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS collections_serving.lb_agent_queue (
  account_id TEXT PRIMARY KEY, customer_id TEXT, customer_name TEXT,
  phone_synth TEXT, product_code TEXT, assigned_team TEXT, agent_id TEXT,
  state_code TEXT, circle TEXT, language_pref TEXT, segment TEXT, dpd INTEGER,
  bucket TEXT, os_principal DOUBLE PRECISION, os_interest DOUBLE PRECISION,
  npa_flag BOOLEAN, score_propensity DOUBLE PRECISION, score_roll_rate DOUBLE PRECISION,
  score_early_warning DOUBLE PRECISION, dialer_priority DOUBLE PRECISION,
  nba_action TEXT, synced_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_lb_agent_queue_priority ON collections_serving.lb_agent_queue (dialer_priority DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS idx_lb_agent_queue_circle ON collections_serving.lb_agent_queue (circle);
CREATE TABLE IF NOT EXISTS collections_serving.lb_open_ptp (
  ptp_id TEXT PRIMARY KEY, account_id TEXT NOT NULL, agent_id TEXT, assigned_team TEXT,
  ptp_date DATE, due_date DATE, ptp_amount DOUBLE PRECISION, kept_flag BOOLEAN,
  outcome TEXT, circle TEXT, state_code TEXT, synced_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_lb_open_ptp_account ON collections_serving.lb_open_ptp (account_id);
CREATE TABLE IF NOT EXISTS collections_serving.lb_legal_timeline (
  event_id TEXT PRIMARY KEY, case_id TEXT, account_id TEXT, process TEXT,
  from_stage TEXT, to_stage TEXT, event_ts TIMESTAMPTZ, actor_role TEXT,
  document_type TEXT, amount_claimed DOUBLE PRECISION, amount_settled DOUBLE PRECISION,
  synced_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_lb_legal_timeline_account ON collections_serving.lb_legal_timeline (account_id, event_ts);
CREATE TABLE IF NOT EXISTS collections_serving.lb_actions (
  action_id TEXT PRIMARY KEY, account_id TEXT, actor_user TEXT, actor_persona TEXT,
  action_type TEXT, action_payload TEXT, action_ts TIMESTAMPTZ DEFAULT NOW(),
  synced_to_delta BOOLEAN DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS idx_lb_actions_account ON collections_serving.lb_actions (account_id, action_ts DESC);
CREATE TABLE IF NOT EXISTS collections_serving.lb_sync_meta (
  sync_key TEXT PRIMARY KEY, last_success_at TIMESTAMPTZ, row_counts JSONB, notes TEXT
);
"""


def apply_schema(conn) -> None:
    sql_text = _schema_sql_text()
    with conn.cursor() as cur:
        cur.execute(sql_text)
    conn.commit()


def upsert_many(conn, table: str, pk: str, rows: list[dict[str, Any]], columns: list[str]) -> int:
    if not rows:
        return 0
    from psycopg2.extras import execute_values

    cols = columns
    col_list = ", ".join(cols)
    updates = ", ".join(f"{c}=EXCLUDED.{c}" for c in cols if c != pk)
    sql_text = (
        f"INSERT INTO {table} ({col_list}) VALUES %s "
        f"ON CONFLICT ({pk}) DO UPDATE SET {updates}"
    )
    values = [tuple(r.get(c) for c in cols) for r in rows]
    # Chunk to keep statements bounded on Free Edition / network latency.
    chunk = 1000
    with conn.cursor() as cur:
        for i in range(0, len(values), chunk):
            execute_values(cur, sql_text, values[i : i + chunk], page_size=chunk)
            conn.commit()
    return len(values)


def fetch_queue() -> list[dict[str, Any]]:
    rows = delta_query(
        f"""
        SELECT
          q.account_id, q.customer_id, q.customer_name, q.phone_synth, q.product_code,
          q.assigned_team, q.agent_id, q.state_code, q.circle, q.language_pref, q.segment,
          q.dpd, q.bucket, q.os_principal, q.os_interest, q.npa_flag,
          s.score_propensity, s.score_roll_rate, s.score_early_warning, s.dialer_priority,
          c.legal_track, c.legal_stage
        FROM {CATALOG}.app.v_agent_queue q
        LEFT JOIN {CATALOG}.app.v_account_scores s ON q.account_id = s.account_id
        LEFT JOIN {CATALOG}.app.v_case_360 c ON q.account_id = c.account_id
        WHERE q.bucket IS NOT NULL AND q.bucket <> 'CURRENT'
        ORDER BY COALESCE(s.dialer_priority, 0) DESC
        LIMIT {QUEUE_LIMIT}
        """
    )
    for r in rows:
        r["nba_action"] = _nba(r)
        r.pop("legal_track", None)
        r.pop("legal_stage", None)
    return rows


def fetch_cases() -> list[dict[str, Any]]:
    rows = delta_query(
        f"""
        SELECT
          c.account_id, c.customer_id, c.customer_name, c.aadhaar_synth, c.pan_synth,
          c.phone_synth, c.product_code, c.sanctioned_amount, c.assigned_team, c.agent_id,
          c.state_code, c.circle, c.language_pref, c.segment, c.dpd, c.bucket,
          c.os_principal, c.os_interest, c.npa_flag, c.case_id, c.legal_track,
          c.legal_stage, c.legal_status,
          s.score_propensity, s.score_roll_rate, s.score_early_warning, s.dialer_priority
        FROM {CATALOG}.app.v_case_360 c
        LEFT JOIN {CATALOG}.app.v_account_scores s ON c.account_id = s.account_id
        WHERE c.bucket IS NOT NULL AND (
          c.bucket <> 'CURRENT'
          OR c.legal_track IS NOT NULL
          OR COALESCE(s.dialer_priority, 0) > 0.55
        )
        ORDER BY COALESCE(s.dialer_priority, 0) DESC
        LIMIT {CASE_LIMIT}
        """
    )
    for r in rows:
        r["nba_action"] = _nba(r)
    return rows


def fetch_ptps() -> list[dict[str, Any]]:
    return delta_query(
        f"""
        SELECT ptp_id, account_id, agent_id, assigned_team, ptp_date, due_date,
               ptp_amount, kept_flag, outcome, circle, state_code
        FROM {CATALOG}.gold.fact_ptp
        WHERE outcome = 'BROKEN' OR due_date >= DATE '{AS_OF}'
        ORDER BY due_date DESC
        LIMIT {PTP_LIMIT}
        """
    )


def fetch_legal() -> list[dict[str, Any]]:
    return delta_query(
        f"""
        SELECT
          e.event_id,
          e.case_id,
          lc.account_id,
          lc.process,
          e.from_stage,
          e.to_stage,
          e.event_ts,
          e.actor_role,
          e.document_type,
          e.amount_claimed,
          e.amount_settled
        FROM {CATALOG}.gold.fact_legal_stage_event e
        INNER JOIN {CATALOG}.gold.fact_legal_case lc ON e.case_id = lc.case_id
        ORDER BY e.event_ts DESC
        LIMIT {LEGAL_LIMIT}
        """
    )


def sync(skip_on_lb_error: bool = True) -> dict[str, Any]:
    started = time.time()
    result: dict[str, Any] = {
        "ok": False,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "counts": {},
        "serving": "lakebase",
    }
    try:
        conn = pg_connect()
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"lakebase_connect_failed: {exc}"
        result["skipped"] = skip_on_lb_error
        if skip_on_lb_error:
            result["ok"] = True  # pipeline continues
            return result
        raise

    try:
        apply_schema(conn)
        queue = fetch_queue()
        cases = fetch_cases()
        ptps = fetch_ptps()
        legal = fetch_legal()

        q_cols = [
            "account_id",
            "customer_id",
            "customer_name",
            "phone_synth",
            "product_code",
            "assigned_team",
            "agent_id",
            "state_code",
            "circle",
            "language_pref",
            "segment",
            "dpd",
            "bucket",
            "os_principal",
            "os_interest",
            "npa_flag",
            "score_propensity",
            "score_roll_rate",
            "score_early_warning",
            "dialer_priority",
            "nba_action",
        ]
        c_cols = [
            "account_id",
            "customer_id",
            "customer_name",
            "aadhaar_synth",
            "pan_synth",
            "phone_synth",
            "product_code",
            "sanctioned_amount",
            "assigned_team",
            "agent_id",
            "state_code",
            "circle",
            "language_pref",
            "segment",
            "dpd",
            "bucket",
            "os_principal",
            "os_interest",
            "npa_flag",
            "case_id",
            "legal_track",
            "legal_stage",
            "legal_status",
            "score_propensity",
            "score_roll_rate",
            "score_early_warning",
            "dialer_priority",
            "nba_action",
        ]
        p_cols = [
            "ptp_id",
            "account_id",
            "agent_id",
            "assigned_team",
            "ptp_date",
            "due_date",
            "ptp_amount",
            "kept_flag",
            "outcome",
            "circle",
            "state_code",
        ]
        l_cols = [
            "event_id",
            "case_id",
            "account_id",
            "process",
            "from_stage",
            "to_stage",
            "event_ts",
            "actor_role",
            "document_type",
            "amount_claimed",
            "amount_settled",
        ]

        counts = {
            "lb_agent_queue": upsert_many(
                conn, "collections_serving.lb_agent_queue", "account_id", queue, q_cols
            ),
            "lb_case_snapshot": upsert_many(
                conn, "collections_serving.lb_case_snapshot", "account_id", cases, c_cols
            ),
            "lb_open_ptp": upsert_many(
                conn, "collections_serving.lb_open_ptp", "ptp_id", ptps, p_cols
            ),
            "lb_legal_timeline": upsert_many(
                conn, "collections_serving.lb_legal_timeline", "event_id", legal, l_cols
            ),
        }
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO collections_serving.lb_sync_meta (sync_key, last_success_at, row_counts, notes)
                VALUES ('main', NOW(), %s::jsonb, %s)
                ON CONFLICT (sync_key) DO UPDATE
                SET last_success_at = EXCLUDED.last_success_at,
                    row_counts = EXCLUDED.row_counts,
                    notes = EXCLUDED.notes
                """,
                (json.dumps(counts), f"elapsed_s={time.time()-started:.1f}"),
            )
        conn.commit()
        result["ok"] = True
        result["counts"] = counts
        result["elapsed_s"] = round(time.time() - started, 2)
    finally:
        conn.close()
    return result


if __name__ == "__main__":
    os.environ.setdefault("LB_USE_SDK", "0")
    out = sync(skip_on_lb_error=False)
    print(json.dumps(out, indent=2, default=str))
    sys.exit(0 if out.get("ok") else 1)
