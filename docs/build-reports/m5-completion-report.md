---
cursor:
  subagentId: "bc-d61a5d44-8071-5d9d-b35b-93e9948a2702"
---

# M5 completion report — Governance personas

## Done

Applied Milestone 5 governance on catalog `demo_collections_recovery` without revoking owner access and without touching dashboards, Genie, or ML objects beyond additive `SELECT`/`USE SCHEMA` grants on `features` / `ml`.

### Code
`/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/governance/`

| Path | Purpose |
|---|---|
| `sql/00_persona_map.sql` | FE single-user `demo_persona_map` |
| `sql/01_mask_udfs.sql` | Mask + entitlement helper UDFs |
| `sql/02_row_filters.sql` | Agent circle/team row filters |
| `sql/03_app_views.sql` | `app.v_customer`, `v_customer_pii`, `v_agent_queue`, `v_case_360`, `v_account_scores` + `gold.action_log` |
| `sql/04_governed_table_masks.sql` | `governance_demo.dim_customer_pii` with real UC `SET MASK` / `SET ROW FILTER` + dual views |
| `sql/05_grants.sql` | Exact §5.5 grant matrix → persona service principals |
| `sql/06_tags.sql` | PII + DQ/governance tags |
| `sql/07_lineage_audit.sql` | Lineage/audit demo queries |
| `sql/08_persona_switch.sql` | Demo flip snippets |
| `scripts/deploy_governance.py` | Deploy + SP provisioning |
| `scripts/verify_personas.py` | Persona test matrix |
| `evidence/*` | Deploy + verification artifacts |

`README.md` not edited.

### UC objects created / updated
- Mask UDFs (in correct catalog): `mask_aadhaar`, `mask_pan`, `mask_phone`, `mask_customer_name`, plus `is_compliance` / `is_agent_only` / `is_executive_only`
- Row filters: `row_filter_agent_circle`, `row_filter_agent_team`
- Governed table masks attached (DESCRIBE shows masks + row filter)
- App secured views + governance dual views / persona contrast
- Additive grants to 5 persona SPs (bound 1:1 to workspace groups)
- Tags on bronze/silver/gold PII columns and key facts; schema/catalog tags

### Persona SP mapping (UC grant principals)
| Group | SP display name | application_id (grant target) |
|---|---|---|
| `grp_field_tele_agent` | `sp_persona_field_tele_agent` | `8d6a0454-cbe0-4a3e-ac3a-276ab185e103` |
| `grp_collections_manager` | `sp_persona_collections_manager` | `0658c2c7-656f-44a6-b516-c4fec2402532` |
| `grp_compliance_audit` | `sp_persona_compliance_audit` | `bd093b90-2146-4125-a074-712590e3b4a5` |
| `grp_executive_analyst` | `sp_persona_executive_analyst` | `abf154bb-4b34-449b-8c2f-d165c865b4c6` |
| `grp_app_service` | `sp_persona_app_service` | `7833fb8d-8916-4919-8a0d-ba387e72463b` |

`SHOW GRANTS`: `v_customer_pii` → compliance SP only; `bronze` → compliance SP only; `features`/`ml` → additive SELECT only (no MODIFY).

## Test matrix evidence (assertions: none failing)

Simulation via `governance_demo.demo_persona_map` (see Limits). Full JSON:
`/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/governance/evidence/persona_verification_matrix.json`

| Persona | PII masks | Row filter | `v_agent_queue` circles |
|---|---|---|---|
| `none` | masked | all circles | all 5 |
| `agent` | masked | NORTH/SOUTH/EAST = false | WEST + TN_CIRCLE only |
| `manager` | masked | all | all 5 |
| `compliance` | **full** Aadhaar/PAN/phone | all | all 5 |
| `executive` | masked PII + name initials (`P.` / `D.`) | all | all 5 |

Also verified: table/column lineage rows for `demo_collections_recovery.*`; audit events; DESCRIBE shows column masks + row filter on `governance_demo.dim_customer_pii`; owner still `SELECT` on `gold.dim_customer` (40,000 rows) — dashboards/Genie/ML owner path intact.

Deploy: **0 failures / 177 statements** (`evidence/deploy_results.json`).

## Limits (stated plainly)

1. **Free Edition single-user** — no multi-login for live persona switch.
2. **WorkspaceGroup ≠ UC grant principal** — `GRANT … TO \`grp_*\`` → `PRINCIPAL_DOES_NOT_EXIST`. Grants applied to **service principals** bound into those groups.
3. **`is_member('grp_*')` stays false** in Serverless SQL even when SCIM membership is present (`admins`/`users` work). Mask/row-filter demos use **`demo_persona_map`** + group checks for portability.
4. **Cannot GRANT on `system` catalog** (no MANAGE) — lineage/audit demo runs as owner.
5. **No SP OAuth secrets retained** for run-as SQL (avoid secret sprawl); grant matrix proven via `SHOW GRANTS`, behavior via map + UDFs/views.
6. Masks/filters **not** attached to gold/silver MVs (avoid SDP/dashboard/ML disruption); proven on dedicated governed table + app dynamic views.

## Deviations

1. Grant principals = persona SPs, not group names (FE UC limitation).
2. FE persona wow path = `demo_persona_map` + dynamic views/UDFs (in addition to real UC MASK/ROW FILTER on `governance_demo.dim_customer_pii`).
3. `app.v_account_scores` is a null-score stub until M6 `gold.score_*` exists (agents still granted SELECT).
4. M0 mask UDFs had been created under `workspace.governance_demo`; M5 recreated them under `demo_collections_recovery.governance_demo` with `is_member` + map.
5. Leftover exploratory SP `sp_collections_demo_compliance` may remain in `grp_compliance_audit` (additive; not used in grant matrix).

## Concurrent-work safety

- No REVOKE on owner / users / dashboard principals.
- No edits to published dashboards, Genie, or ML training code.
- `features` / `ml`: additive `USE SCHEMA` + `SELECT` only (compliance + app; manager/exec on `ml`).
- Gold/silver MVs: tags only; no MASK/ROW FILTER attach.

## Blockers

None for M5. Stopped after M5 as assigned.
