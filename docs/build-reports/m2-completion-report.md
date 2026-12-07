---
cursor:
  subagentId: "bc-e6165e3a-4d4d-5aa8-b2d5-54b1e9a494da"
---

# M2 completion report — Medallion SDP

## Created (names only)

### Pipeline / job
- Pipeline: `[dev soumyashree_patra] collections-medallion` (`dda39ad2-f388-4c56-8ac4-efc6e570626b`)
- Job: `[dev soumyashree_patra] collections-medallion-refresh` (`129344456752153`)
- Bundle target: `dev` → `/Workspace/Users/soumyashree.patra@gmail.com/.bundle/collections-recovery-demo/dev/`
- Workspace code copy: `/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/pipelines/` (+ `resources/`)

### Bronze tables (`demo_collections_recovery.bronze`)
`customers`, `accounts`, `dpd_snapshot`, `bureau_monthly`, `contact_attempt`, `ptp`, `nach_bounce`, `legal_case`, `legal_stage_event`

### Silver tables (`demo_collections_recovery.silver`)
- SCD2: `dim_customer_scd`, `dim_account_scd`, `legal_case_stage_scd`
- Current dims / facts: `dim_customer`, `dim_account`, `dim_legal_case`, `fact_dpd_snapshot`, `fact_bureau_monthly`, `fact_contact_attempt`, `fact_ptp`, `fact_nach_bounce`, `fact_legal_stage_event`

### Gold tables (`demo_collections_recovery.gold`)
`dim_customer`, `dim_account`, `dim_product`, `fact_dpd_snapshot`, `fact_contact_attempt`, `fact_ptp`, `fact_nach_bounce`, `fact_bureau_monthly`, `fact_legal_case`, `fact_legal_stage_event`, `fact_legal_stage_history`

### Code (store)
`/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/`
- `pipelines/collections_medallion/transformations/{bronze_ingest,silver_scd,silver_facts,gold_star}.py`
- `resources/collections_medallion.pipeline.yml`
- `resources/medallion_refresh.job.yml`

## Verification evidence

### Triggered run
- Dry-run validate-only: update `54991e72-304b-4d04-8d17-651801e11766` → **COMPLETED**
- Job run: `collections-medallion-refresh` → **TERMINATED SUCCESS** (~2 min)
- Pipeline update: `543751ab-3eec-4869-b696-62f510836a6a` → **COMPLETED**

### Row counts (match M1 volumes)

| Table | Count |
|---|---|
| bronze/gold customers | 40,000 |
| bronze/gold accounts | 50,000 |
| bronze/gold dpd_snapshot | 1,644,630 |
| gold fact_contact_attempt | 500,000 |
| gold fact_ptp | 150,038 |
| gold fact_bureau_monthly | 480,000 |
| gold fact_nach_bounce | 6,019 |
| gold fact_legal_case | 4,790 |
| gold/silver legal stage events | 12,117 |
| gold fact_legal_stage_history (SCD2) | 12,117 total / 4,790 current (`__END_AT IS NULL`) / 4,790 distinct cases |

### Expectations
All observed expectation metrics: **failed_records = 0**, **dropped_records = 0** on bronze + silver flows (keys, DPD≥0, bucket/product/channel/language enums, legal transition graph). Snapshot-CDC SCD targets cannot carry expectations (platform limit); DQ applied on downstream current-dim MVs instead.

### Sample gold queries
- Language mix: en 32.0% / hi 48.3% / ta 19.6%
- Legal funnel transitions all in allowed set; **0 transition violations**
- Lok Adalat `AWARD_CONSENT`: 201 awards, all WEST settle cluster
- SCD current stages populated for SARFAESI/DRT/LOK_ADALAT
- As-of 2025-11-28 month-end buckets: CURRENT 38393, SMA-0 5063, SMA-1 3499, SMA-2 1727, NPA_SUBSTANDARD 1318

### Quota posture
- Warehouses: still **1×** `Serverless Starter Warehouse` / `c51274e45c15c41f` (2X-Small)
- Pipelines after run: medallion **IDLE**; pre-existing dbdemos IoT pipeline also **IDLE** (not started by this milestone)

## Deviations
1. Expectations removed from `APPLY CHANGES FROM SNAPSHOT` targets (`dim_customer_scd`, `dim_account_scd`) — platform error `APPLY_CHANGES_FROM_SNAPSHOT_EXPECTATIONS_NOT_SUPPORTED`; enforced on `silver.dim_customer` / `silver.dim_account` MVs.
2. Pipeline YAML omits deprecated `development: true` (bundle target `mode: development` already applies).
3. Transformation files grouped by layer (4 Python modules) rather than one-file-per-dataset.
4. Pre-existing workspace pipeline `dbdemos_sdp_iot_main_dbdemos_iot_turbine` remains; FE “one active pipeline” respected by leaving it IDLE and only running medallion.

## Blockers
None for M2. Stopped after M2 as assigned (M3+ not started).
