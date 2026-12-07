---
cursor:
  subagentId: "bc-d34ec08b-d959-52b7-b84d-17041960daa8"
---

# M0 + M1 completion report

Auth succeeded after secrets injection (supersedes `/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/internal/m0-m1-auth-blocker.md`).

## M0 — created (names only)

- Catalog: `demo_collections_recovery` (via SQL `CREATE CATALOG` for Free Edition Default Storage)
- Schemas: `bronze`, `silver`, `gold`, `features`, `metrics`, `ml`, `app`, `governance_demo`
- Volumes (bronze): `raw_lms`, `raw_bureau`, `raw_channels`, `raw_field_legal`, `ref_rbi`, `ref_i18n`
- SQL warehouse verified: `Serverless Starter Warehouse` / `c51274e45c15c41f` (2X-Small) — `SELECT 1` OK
- Lakebase project id: `demo-collections-lb` (display name `demo_collections_lb`)
- Groups: `grp_field_tele_agent`, `grp_collections_manager`, `grp_compliance_audit`, `grp_executive_analyst`, `grp_app_service`
- Mask UDFs: `governance_demo.mask_aadhaar|mask_pan|mask_phone`
- DAB: `collections-recovery-demo` — `bundle validate -t dev` OK; job `collections-generate-synthetic` deployed to bundle path
- Runbook: `demo/warmup-quota-runbook.md`

## M1 — synthetic data

| Entity | Count |
|---|---|
| customers | 40,000 |
| accounts | 50,000 (±0%) |
| dpd snapshots | 1,644,630 (600k month_end + 1,044,630 daily) |
| bureau monthly | 480,000 |
| contact attempts | 500,000 |
| PTPs | 150,038 |
| legal cases | 4,790 |
| legal stage events | 12,117 |
| NACH bounces | 6,019 |

Language mix: en 32.0% / hi 48.3% / ta 19.6%. Legal transition assert: **pass** (0 violations). Seed 42. As-of `2025-11-28`.

### Anomaly verification (SQL-detectable)

- Diwali NACH: MH/GJ CC+PL bounce spike in Oct–Nov window
- Vendor outage: `VENDOR_OUTAGE` rows for `VEND_NORTH_01` / NORTH mid-Sep
- KCC EWS: AHMEDNAGAR + SOLAPUR districts tagged
- Broken PTP: `TEAM_WEST_02` broken ≫ kept
- Lok Adalat settle cluster: WEST `AWARD_CONSENT` with settled amounts (201)

## Code locations

- Store: `/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/`
- Workspace: `/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/`
- Bundle deploy root: `/Workspace/Users/soumyashree.patra@gmail.com/.bundle/collections-recovery-demo/dev/`

## Deviations from plan

1. Catalog created via SQL warehouse (not CLI `catalogs create`) — Free Edition Default Storage requirement.
2. Lakebase project **id** is `demo-collections-lb` (RFC1123 hyphens); **display_name** remains `demo_collections_lb`.
3. Synthetic PII via pure Spark expressions (not Faker pandas UDFs) — serverless sandbox UDF startup failed (`exec format error`).
4. PTP count ~150k above plan band 40–80k (contact→PTP rate high); still usable for demos.
5. Full UC grants/row filters deferred to M5 (M0 has groups + mask UDF scaffolding only).

## Not started

M2–M9 (SDP, AI/BI, Genie, full governance grants, ML, agent, AppKit, automation polish).

## Blockers

None remaining for M0/M1.
