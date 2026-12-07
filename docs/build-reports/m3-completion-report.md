---
cursor:
  subagentId: "bc-cc7a2784-a439-5c41-8607-7ea035063a79"
---

# M3 completion report — Metric Views + AI/BI dashboards

## Created (names)

### Gold helpers
- `demo_collections_recovery.gold.helper_roll_transitions` (550,000 consecutive month-end transitions)
- `demo_collections_recovery.gold.helper_contact_cost` (500,000 attempts with synthetic INR unit cost)

### Metric Views (`demo_collections_recovery.metrics`)
| View | KPIs |
|---|---|
| `portfolio_kpis` | Outstanding, NPA %, GNPA %, PCR (illustrative), collection-efficiency proxy |
| `ptp_kpis` | PTP kept rate, resolution rate, kept/broken amounts |
| `contact_ops_kpis` | Contact/RPC rates, vendor outage, agent productivity, channel spend |
| `nach_bounce_kpis` | Bounce count/amount, Diwali MH/GJ CC+PL cohort |
| `legal_funnel_kpis` | Demand→possession rate, Lok Adalat settle rate, recovery rate |
| `roll_flow_kpis` | Roll / cure / SMA-0 & SMA-1 flow rates |
| `cost_to_collect_kpis` | Contact spend / kept-PTP recovery |

### AI/BI dashboards (published, embed credentials)
| Display name | ID | Published URL |
|---|---|---|
| BTB CRO Collections Pulse | `01f1f25ce63e13299a1604ff93cff542` | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce63e13299a1604ff93cff542/published |
| BTB Collections Ops Floor | `01f1f25ce6e91d11ab4ea23960524e9e` | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce6e91d11ab4ea23960524e9e/published |
| BTB Legal Recovery Funnel | `01f1f25ce764186ab9ed8ddf8585aa85` | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce764186ab9ed8ddf8585aa85/published |
| BTB Model Monitoring (M6 placeholder) | `01f1f25ce7e01ec1acd29a0913840815` | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce7e01ec1acd29a0913840815/published |

Workspace folder: `/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/dashboards/`

### Code (store)
`/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/metrics-dashboards/`
- `star-schema.md`, `bookmarks.md`
- `sql/00_helpers.sql` + `sql/01`–`07` Metric View definitions
- `dashboards/{cro_executive,collections_ops,legal_funnel,model_monitoring}.json`
- `scripts/deploy_metrics.py`, `scripts/deploy_dashboards.sh`

`README.md` not edited (owned by another worker).

## Verification evidence

### Metric Views (`MEASURE()` queries on 2X-Small warehouse)
- Portfolio as-of 2025-11-28: WEST highest GNPA (~3.83%) and lowest collection-efficiency proxy (~70.5%) among circles.
- PTP: `TEAM_WEST_02` kept rate **18.6%** vs peers ~61–62%.
- Contact: `VEND_NORTH_01` outage rows = 81.
- NACH Oct–Nov Diwali cohort `MH_GJ_CC_PL`: 6,019 bounces (all current NACH rows are that planted spike).
- Legal: Lok Adalat `AWARD_CONSENT` = 201 awards, all WEST, settled ~₹288.7M, recovery rate ~55%.
- Roll/flow: SMA-0 flow by product for from_month 2025-10-28 returns non-null rates (KCC highest ~13%).
- Cost to collect: `TEAM_WEST_02` highest (~0.025 spend/recovery) vs peers ~0.007.

### Dashboards
- All four created + published (`embed_credentials=true`) on warehouse `c51274e45c15c41f`.
- All **11** dashboard dataset SQL statements re-executed successfully against gold helpers/facts (0 failures).
- Tagged `aidevkit_project=ai-dev-kit`.

### Quota posture
- Still **1×** Serverless Starter Warehouse `c51274e45c15c41f` (2X-Small).
- Queries kept aggregated / helper-backed; no extra warehouses.

## Deviations
1. Metric View DDL deployed via **SQL Statements REST API** — CLI `aitools tools query --file` strips leading YAML indentation inside `AS $$...$$`, which breaks Metric View parse.
2. Plan layout suggested separate `metrics/` + `dashboards/`; assignment required single **`metrics-dashboards/`** subfolder — followed assignment.
3. Collection efficiency exposed as **month-end current-OS / total-OS proxy** (plus PTP resolution rate); no separate demand ledger in synthetic data.
4. PCR is **illustrative** bucket-weighted provisions / NPA OS (per plan “illustrative” banner).
5. Model dashboard is an explicit **M6 placeholder** (stub AUC/PR + delinquency mix proxy) as authorized.
6. `scripts/deploy_metrics.sh` left as legacy attempt; use `scripts/deploy_metrics.py` for redeploy.

## Blockers
None for M3. Stopped after M3 as assigned (M4+ not started).
