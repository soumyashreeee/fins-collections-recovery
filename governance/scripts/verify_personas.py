#!/usr/bin/env python3
"""Persona verification matrix for M5 (Free Edition single-user honest demo).

Primary simulation: UPDATE governance_demo.demo_persona_map (is_member on custom
WorkspaceGroups does not flip in Serverless SQL on this FE workspace).

Also captures: SHOW GRANTS (SP principals), DESCRIBE masks/filters, lineage, audit.
Never revokes owner access. Restores persona map to 'none' on exit.
"""

from __future__ import annotations

import json
import sys
import time
import traceback
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

WH = "c51274e45c15c41f"
ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"

PERSONAS = ["none", "agent", "manager", "compliance", "executive"]


def run_sql(w: WorkspaceClient, sql: str, timeout: int = 300):
    resp = w.statement_execution.execute_statement(
        warehouse_id=WH, statement=sql, wait_timeout="50s"
    )
    sid = resp.statement_id
    st = resp.status.state
    start = time.time()
    while st in (StatementState.PENDING, StatementState.RUNNING) and time.time() - start < timeout:
        time.sleep(1.5)
        resp = w.statement_execution.get_statement(sid)
        st = resp.status.state
    err = getattr(resp.status, "error", None)
    msg = getattr(err, "message", None) if err else None
    ok = st == StatementState.SUCCEEDED
    cols = (
        [c.name for c in (resp.manifest.schema.columns or [])]
        if ok and resp.manifest and resp.manifest.schema
        else []
    )
    rows = (resp.result.data_array if ok and resp.result else None) or []
    return ok, msg, cols, rows


def set_persona(w: WorkspaceClient, persona: str):
    sql = f"""
    DELETE FROM demo_collections_recovery.governance_demo.demo_persona_map
    WHERE principal = current_user();
    """
    ok, msg, _, _ = run_sql(w, sql)
    if not ok:
        raise RuntimeError(f"clear persona map: {msg}")
    sql = f"""
    INSERT INTO demo_collections_recovery.governance_demo.demo_persona_map
    VALUES (current_user(), '{persona}', 'verify_personas.py', current_timestamp())
    """
    ok, msg, _, _ = run_sql(w, sql)
    if not ok:
        raise RuntimeError(f"set persona {persona}: {msg}")


def snapshot_sql(label: str, w: WorkspaceClient) -> dict:
    checks = {}
    q_member = """
    SELECT current_user() AS u,
      is_member('grp_field_tele_agent') AS agent_grp,
      is_member('grp_compliance_audit') AS compliance_grp,
      demo_collections_recovery.governance_demo.is_compliance() AS is_compliance_fn,
      demo_collections_recovery.governance_demo.is_agent_only() AS is_agent_only_fn,
      demo_collections_recovery.governance_demo.is_executive_only() AS is_executive_only_fn,
      (SELECT persona FROM demo_collections_recovery.governance_demo.demo_persona_map
       WHERE principal = current_user() LIMIT 1) AS mapped_persona
    """
    ok, msg, cols, rows = run_sql(w, q_member)
    checks["membership"] = {"ok": ok, "error": msg, "cols": cols, "rows": rows}

    q_mask = """
    SELECT
      demo_collections_recovery.governance_demo.mask_aadhaar('123456789012') AS aadhaar,
      demo_collections_recovery.governance_demo.mask_pan('ABCDE1234F') AS pan,
      demo_collections_recovery.governance_demo.mask_phone('9876543210') AS phone,
      demo_collections_recovery.governance_demo.mask_customer_name('Priya Sharma') AS name_mask
    """
    ok, msg, cols, rows = run_sql(w, q_mask)
    checks["mask_udfs"] = {"ok": ok, "error": msg, "cols": cols, "rows": rows}

    q_circle = """
    SELECT circle,
      demo_collections_recovery.governance_demo.row_filter_agent_circle(circle) AS visible
    FROM VALUES ('WEST'), ('TN_CIRCLE'), ('NORTH'), ('SOUTH'), ('EAST') AS t(circle)
    """
    ok, msg, cols, rows = run_sql(w, q_circle)
    checks["row_filter_circle"] = {"ok": ok, "error": msg, "cols": cols, "rows": rows}

    q_queue = """
    SELECT circle, COUNT(*) AS n
    FROM demo_collections_recovery.app.v_agent_queue
    GROUP BY circle
    ORDER BY circle
    """
    ok, msg, cols, rows = run_sql(w, q_queue)
    checks["v_agent_queue_by_circle"] = {"ok": ok, "error": msg, "cols": cols, "rows": rows}

    q_case = """
    SELECT customer_id, aadhaar_synth, pan_synth, phone_synth, customer_name, circle
    FROM demo_collections_recovery.app.v_case_360
    LIMIT 3
    """
    ok, msg, cols, rows = run_sql(w, q_case)
    checks["v_case_360_sample"] = {"ok": ok, "error": msg, "cols": cols, "rows": rows}

    q_gov = """
    SELECT customer_id, aadhaar_synth, pan_synth, phone_synth, circle
    FROM demo_collections_recovery.governance_demo.dim_customer_pii
    LIMIT 3
    """
    ok, msg, cols, rows = run_sql(w, q_gov)
    checks["governed_table_select"] = {"ok": ok, "error": msg, "cols": cols, "rows": rows}

    q_pii = """
    SELECT customer_id, aadhaar_synth, pan_synth, phone_synth
    FROM demo_collections_recovery.app.v_customer_pii
    LIMIT 2
    """
    ok, msg, cols, rows = run_sql(w, q_pii)
    checks["v_customer_pii"] = {
        "ok": ok,
        "error": msg,
        "cols": cols,
        "rows": rows,
        "note": "Owner can always read this view; GRANT restricts non-owner SPs to compliance only",
    }
    return {"persona": label, "checks": checks}


def expect_pass(matrix: list[dict]) -> list[str]:
    """Soft assertions for completion evidence."""
    issues = []
    by = {b["persona"]: b["checks"] for b in matrix}
    # agent should filter north out
    agent_rf = by.get("agent", {}).get("row_filter_circle", {}).get("rows") or []
    agent_map = {r[0]: r[1] for r in agent_rf}
    if agent_map.get("NORTH") != "false" or agent_map.get("WEST") != "true":
        issues.append(f"agent row_filter unexpected: {agent_map}")
    agent_q = by.get("agent", {}).get("v_agent_queue_by_circle", {}).get("rows") or []
    agent_circles = {r[0] for r in agent_q}
    if "NORTH" in agent_circles or "WEST" not in agent_circles:
        issues.append(f"agent queue circles unexpected: {agent_circles}")
    # compliance unmasked via UDF
    comp_mask = (by.get("compliance", {}).get("mask_udfs", {}).get("rows") or [[None]])[0]
    if not comp_mask or comp_mask[0] != "123456789012":
        issues.append(f"compliance mask_udfs unexpected: {comp_mask}")
    # non-compliance masked
    none_mask = (by.get("none", {}).get("mask_udfs", {}).get("rows") or [[None]])[0]
    if not none_mask or not str(none_mask[0]).startswith("XXXX"):
        issues.append(f"none mask_udfs unexpected: {none_mask}")
    # executive initials
    exec_mask = (by.get("executive", {}).get("mask_udfs", {}).get("rows") or [[None, None, None, None]])[0]
    if len(exec_mask) < 4 or exec_mask[3] != "P.":
        issues.append(f"executive name mask unexpected: {exec_mask}")
    return issues


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    w = WorkspaceClient()
    me = w.current_user.me()
    print(f"User {me.user_name}")

    mapping_path = EVIDENCE / "persona_sp_mapping.json"
    sp_mapping = json.loads(mapping_path.read_text()) if mapping_path.exists() else {}

    matrix = []
    try:
        for persona in PERSONAS:
            print(f"\n--- persona map = {persona} ---")
            set_persona(w, persona)
            matrix.append(snapshot_sql(persona, w))

        extras = {}
        for label, sql in [
            ("show_grants_catalog", "SHOW GRANTS ON CATALOG demo_collections_recovery"),
            (
                "show_grants_app_case360",
                "SHOW GRANTS ON VIEW demo_collections_recovery.app.v_case_360",
            ),
            (
                "show_grants_app_pii",
                "SHOW GRANTS ON VIEW demo_collections_recovery.app.v_customer_pii",
            ),
            ("show_grants_bronze", "SHOW GRANTS ON SCHEMA demo_collections_recovery.bronze"),
            ("show_grants_features", "SHOW GRANTS ON SCHEMA demo_collections_recovery.features"),
            ("show_grants_ml", "SHOW GRANTS ON SCHEMA demo_collections_recovery.ml"),
            (
                "describe_governed_table",
                "DESCRIBE TABLE EXTENDED demo_collections_recovery.governance_demo.dim_customer_pii",
            ),
            (
                "table_lineage",
                """
                SELECT source_table_full_name, target_table_full_name, event_time
                FROM system.access.table_lineage
                WHERE target_table_full_name LIKE 'demo_collections_recovery.%'
                  AND event_date >= current_date() - 14
                ORDER BY event_time DESC
                LIMIT 30
                """,
            ),
            (
                "column_lineage_pii",
                """
                SELECT source_table_full_name, source_column_name,
                       target_table_full_name, target_column_name, event_time
                FROM system.access.column_lineage
                WHERE target_table_full_name LIKE 'demo_collections_recovery.%'
                  AND (
                    lower(coalesce(target_column_name,'')) LIKE '%aadhaar%'
                    OR lower(coalesce(target_column_name,'')) LIKE '%pan%'
                    OR lower(coalesce(target_column_name,'')) LIKE '%phone%'
                  )
                  AND event_date >= current_date() - 14
                ORDER BY event_time DESC
                LIMIT 30
                """,
            ),
            (
                "audit_grants",
                """
                SELECT event_time, user_identity.email AS actor, action_name
                FROM system.access.audit
                WHERE event_date >= current_date() - 3
                  AND (
                    action_name ILIKE '%grant%'
                    OR action_name ILIKE '%Mask%'
                    OR action_name ILIKE '%RowFilter%'
                    OR action_name ILIKE '%Tag%'
                  )
                ORDER BY event_time DESC
                LIMIT 50
                """,
            ),
        ]:
            ok, msg, cols, rows = run_sql(w, sql)
            extras[label] = {"ok": ok, "error": msg, "cols": cols, "rows": rows[:80]}
            print(f"extra {label}: ok={ok} rows={len(rows)} err={msg}")
    finally:
        print("\n--- restore persona map to none ---")
        try:
            set_persona(w, "none")
        except Exception as e:
            print("restore failed", e)

    issues = expect_pass(matrix)
    payload = {
        "user": me.user_name,
        "limits": {
            "free_edition_single_user": True,
            "workspace_groups_not_uc_grant_principals": True,
            "grants_applied_to_persona_service_principals": True,
            "is_member_custom_workspace_groups_not_visible_in_serverless_sql": True,
            "demo_persona_map_used_for_udf_simulation": True,
            "owner_can_read_all_owned_views": True,
            "system_catalog_grants_denied_no_manage": True,
        },
        "sp_mapping": sp_mapping,
        "assertion_issues": issues,
        "matrix": matrix,
        "extras": extras,
    }
    out = EVIDENCE / "persona_verification_matrix.json"
    out.write_text(json.dumps(payload, indent=2, default=str))
    print(f"Wrote {out}")
    print("assertion_issues:", issues)

    md = ["# Persona verification matrix (M5)", "", f"User: `{me.user_name}`", ""]
    md.append("## Limits")
    for k, v in payload["limits"].items():
        md.append(f"- **{k}**: `{v}`")
    md.append("")
    md.append(f"## Assertion issues: `{issues or 'none'}`")
    md.append("")
    md.append("## Matrix (via demo_persona_map)")
    for block in matrix:
        md.append(f"### {block['persona']}")
        ch = block["checks"]
        md.append(f"- membership: `{ch.get('membership', {}).get('rows')}`")
        md.append(f"- mask_udfs: `{ch.get('mask_udfs', {}).get('rows')}`")
        md.append(f"- row_filter_circle: `{ch.get('row_filter_circle', {}).get('rows')}`")
        md.append(f"- v_agent_queue_by_circle: `{ch.get('v_agent_queue_by_circle', {}).get('rows')}`")
        md.append(f"- v_case_360_sample: `{ch.get('v_case_360_sample', {}).get('rows')}`")
        md.append(f"- governed_table_select: `{ch.get('governed_table_select', {}).get('rows')}`")
        md.append("")
    md.append("## SP mapping")
    md.append("```json")
    md.append(json.dumps(sp_mapping, indent=2))
    md.append("```")
    md_path = EVIDENCE / "persona_verification_matrix.md"
    md_path.write_text("\n".join(md))
    print(f"Wrote {md_path}")
    return 1 if issues else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
