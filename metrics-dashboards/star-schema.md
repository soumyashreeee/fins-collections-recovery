# Gold star schema (M3 consumption)

Catalog: `demo_collections_recovery`. Facts and dims are materialized views from the medallion SDP (M2). Metric Views live in schema `metrics`.

## Dimensions

| Table | Grain | Keys / attributes |
|---|---|---|
| `gold.dim_customer` | customer (current) | `customer_id`, language, state, circle, segment, KCC EWS district, synthetic PII |
| `gold.dim_account` | account (current) | `account_id` → customer, product, team/agent, circle/state, anomaly flags |
| `gold.dim_product` | product | `product_code`, name, secured_typical |

## Facts

| Table | Grain | Measures / notes |
|---|---|---|
| `gold.fact_dpd_snapshot` | account × date × grain | DPD, bucket, OS principal/interest, NPA flag (month_end + daily) |
| `gold.fact_contact_attempt` | attempt | channel, vendor, result, language, team |
| `gold.fact_ptp` | promise | amount, kept_flag, outcome, team |
| `gold.fact_nach_bounce` | bounce | amount, reason, product/state (Diwali anomaly) |
| `gold.fact_bureau_monthly` | customer × month | CIBIL-like score, enquiries |
| `gold.fact_legal_case` | case (current stage) | process, stage, status, sanctioned amount |
| `gold.fact_legal_stage_event` | stage transition | from/to stage, claimed/settled amounts |
| `gold.fact_legal_stage_history` | SCD2 stage | validity via `__START_AT` / `__END_AT` |

## Helpers (M3)

| Table | Purpose |
|---|---|
| `gold.helper_roll_transitions` | Consecutive month-end bucket transitions for roll/flow/cure rates |
| `gold.helper_contact_cost` | Contact attempts with synthetic INR unit cost by channel |

## Metric Views (`metrics`)

| View | Primary source | Story KPIs |
|---|---|---|
| `portfolio_kpis` | DPD month-end | NPA %, GNPA %, outstanding, collection efficiency proxy, PCR (illustrative) |
| `ptp_kpis` | PTP | PTP kept rate, resolution rate, kept/broken amounts |
| `contact_ops_kpis` | Contacts | Contact rate proxies, RPC rate, agent productivity, vendor outage |
| `nach_bounce_kpis` | NACH | Bounce counts/amounts (Diwali MH/GJ CC+PL) |
| `legal_funnel_kpis` | Legal events/cases | Stage conversion, Lok Adalat settle rate/recovery |
| `roll_flow_kpis` | Roll helper | SMA-0→worse roll, flow, cure |
| `cost_to_collect_kpis` | Contact cost (+ PTP join grain) | Cost to collect, channel spend |

## Hackathon anomaly bookmarks

1. Diwali NACH bounce spike — MH/GJ × CC/PL, Oct–Nov 2025  
2. Vendor outage — `VEND_NORTH_01` / `VENDOR_OUTAGE`, mid-Sep 2025  
3. Broken PTP field team — `TEAM_WEST_02` kept rate ≪ peers  
4. Lok Adalat settle cluster — WEST `AWARD_CONSENT` recovery bump  
