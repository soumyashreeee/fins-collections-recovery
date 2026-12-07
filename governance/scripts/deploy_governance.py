#!/usr/bin/env python3
"""Deploy M5 governance SQL (masks, views, grants, tags) to demo_collections_recovery."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service import iam
from databricks.sdk.service.sql import StatementState

WH = "c51274e45c15c41f"
ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
EVIDENCE = ROOT / "evidence"

ORDER = [
    "00_persona_map.sql",
    "01_mask_udfs.sql",
    "02_row_filters.sql",
    "03_app_views.sql",
    "04_governed_table_masks.sql",
    "05_grants.sql",
    "06_tags.sql",
]

# Persona group ↔ SP display name ↔ grant placeholder
PERSONAS = [
    ("grp_field_tele_agent", "sp_persona_field_tele_agent", "SP_FIELD_TELE_AGENT"),
    ("grp_collections_manager", "sp_persona_collections_manager", "SP_COLLECTIONS_MANAGER"),
    ("grp_compliance_audit", "sp_persona_compliance_audit", "SP_COMPLIANCE_AUDIT"),
    ("grp_executive_analyst", "sp_persona_executive_analyst", "SP_EXECUTIVE_ANALYST"),
    ("grp_app_service", "sp_persona_app_service", "SP_APP_SERVICE"),
]


def split_sql(text: str) -> list[str]:
    """Split SQL on semicolons outside single-quoted strings / line comments."""
    stmts: list[str] = []
    buf: list[str] = []
    i = 0
    in_str = False
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if not in_str and ch == "-" and nxt == "-":
            # skip to EOL
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "'":
            buf.append(ch)
            if in_str and nxt == "'":
                buf.append(nxt)
                i += 2
                continue
            in_str = not in_str
            i += 1
            continue
        if ch == ";" and not in_str:
            stmt = "".join(buf).strip()
            if stmt:
                stmts.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts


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
    return ok, (st.name if hasattr(st, "name") else str(st)), msg


def group_by_name(w: WorkspaceClient, name: str):
    for g in w.groups.list(filter=f'displayName eq "{name}"'):
        return g
    for g in w.groups.list():
        if g.display_name == name:
            return g
    return None


def ensure_sp(w: WorkspaceClient, display_name: str):
    for sp in w.service_principals.list(filter=f'displayName eq "{display_name}"'):
        return sp
    for sp in w.service_principals.list():
        if sp.display_name == display_name:
            return sp
    return w.service_principals.create(
        display_name=display_name,
        entitlements=[
            iam.ComplexValue(value="workspace-access"),
            iam.ComplexValue(value="databricks-sql-access"),
        ],
    )


def ensure_sp_in_group(w: WorkspaceClient, group, sp_id: str):
    """Add SP to workspace group via SCIM PatchOp (SDK patch body is flaky on FE)."""
    import os
    import requests

    g = w.groups.get(group.id)
    members = {m.value for m in (g.members or []) if m.value}
    if sp_id in members:
        return False
    host = os.environ["DATABRICKS_HOST"].rstrip("/")
    token = os.environ["DATABRICKS_TOKEN"]
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
        "Operations": [
            {"op": "add", "path": "members", "value": [{"value": sp_id}]}
        ],
    }
    r = requests.patch(
        f"{host}/api/2.0/preview/scim/v2/Groups/{group.id}",
        headers=headers,
        json=payload,
        timeout=60,
    )
    if r.status_code >= 300:
        raise RuntimeError(f"add SP {sp_id} to group {group.display_name}: {r.status_code} {r.text[:300]}")
    return True


def ensure_personas(w: WorkspaceClient) -> dict[str, dict]:
    mapping = {}
    for group_name, sp_name, placeholder in PERSONAS:
        g = group_by_name(w, group_name)
        if not g:
            raise RuntimeError(f"Missing group {group_name}")
        sp = ensure_sp(w, sp_name)
        added = ensure_sp_in_group(w, g, sp.id)
        mapping[placeholder] = {
            "group": group_name,
            "sp_display_name": sp.display_name,
            "sp_id": sp.id,
            "application_id": sp.application_id,
            "added_to_group": added,
        }
        print(
            f"persona {group_name} -> SP {sp.display_name} "
            f"app={sp.application_id} added_to_group={added}"
        )
    # Rename/repurpose leftover demo SP if present (keep, no delete — avoid disrupting)
    return mapping


def apply_placeholders(sql: str, mapping: dict[str, dict]) -> str:
    out = sql
    for key, meta in mapping.items():
        out = out.replace("{{" + key + "}}", meta["application_id"])
    return out


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    w = WorkspaceClient()
    mapping = ensure_personas(w)
    (EVIDENCE / "persona_sp_mapping.json").write_text(json.dumps(mapping, indent=2))

    # Clean up one-off SP from exploration: leave it; optional grant already additive
    results = []
    failures = 0
    for name in ORDER:
        path = SQL_DIR / name
        print(f"\n=== {name} ===")
        text = apply_placeholders(path.read_text(), mapping)
        stmts = split_sql(text)
        for i, stmt in enumerate(stmts, 1):
            preview = re.sub(r"\s+", " ", stmt)[:120]
            ok, st, msg = run_sql(w, stmt)
            results.append(
                {
                    "file": name,
                    "i": i,
                    "ok": ok,
                    "state": st,
                    "error": msg,
                    "preview": preview,
                }
            )
            status = "OK" if ok else "FAIL"
            print(f"  [{status}] {i}/{len(stmts)} {preview}")
            if not ok:
                print(f"       {msg}")
                failures += 1
    out = EVIDENCE / "deploy_results.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"\nWrote {out} ({failures} failures / {len(results)} statements)")
    print(f"Wrote {EVIDENCE / 'persona_sp_mapping.json'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
