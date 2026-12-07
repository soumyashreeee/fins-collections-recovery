# Hackathon demo script — 5–10 minutes

**Product:** Bharat Trust Bank (synthetic) Collections & Recovery  
**Workspace:** [REDACTED_DATABRICKS_HOST]  
**Catalog:** `demo_collections_recovery` · **50k accounts** · seed 42  
**App:** https://collections-workbench-1788071229250230.aws.databricksapps.com  
**Framing:** Non-commercial hackathon · Free Edition · illustrative KPIs · synthetic PII only

Pre-flight: [`pre-demo-checklist.md`](pre-demo-checklist.md) + [`warmup-quota-runbook.md`](warmup-quota-runbook.md).

---

## Story beats (timed)

| Time | Surface | Beat | Live link / action | Talking points (updated numbers) |
|---|---|---|---|---|
| **0:00–1:00** | AI/BI CRO | “What broke in the West?” | [CRO Collections Pulse]([REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce63e13299a1604ff93cff542/published) | WEST GNPA **~2.88%** (highest of 5 circles); collection-efficiency proxy **~76.8%** (lowest). Diwali NACH tile: **6,019** MH/GJ CC+PL bounces. |
| **1:00–2:30** | Genie | Ask → answer with SQL | [BTB Genie room]([REDACTED_DATABRICKS_HOST]/genie/rooms/01f1f25d41bd149794bc0c7878feffce) | Q1: highest GNPA → **WEST ~2.88%**. Q4: Diwali NACH → **6,019**. Optional Q5: MH SMA-0 flow by product → KCC stress pocket. |
| **2:30–3:30** | AI/BI Legal | Legal recovery wow | [Legal Recovery Funnel]([REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce764186ab9ed8ddf8585aa85/published) | SARFAESI funnel stages; Lok Adalat **WEST AWARD_CONSENT = 201** settle cluster lifts recovery. |
| **3:30–5:00** | Governance | Masked vs unmasked | App persona switcher **or** SQL `demo_persona_map` | Flip **Agent → Compliance**: Aadhaar/PAN/phone masked vs full. Mention UC masks + row filter on `governance_demo.dim_customer_pii`; agent limited to WEST + TN_CIRCLE. Lineage: gold → silver → bronze. |
| **5:00–8:30** | AppKit Copilot | Case + Tamil + guardrail | [collections-workbench](https://collections-workbench-1788071229250230.aws.databricksapps.com) | Open TN Tamil-pref case; draft script in **Tamil**; propose **22:30 IST** call → **guardrail block** (08:00–19:00 IST). Accept NBA + PTP; show legal timeline advance. Serving chip: Lakebase (or Delta fallback banner). |
| **8:30–10:00** | Close | Models + ops cost | [Model Monitoring]([REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce7e01ec1acd29a0913840815/published) · [Ops Floor]([REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce6e91d11ab4ea23960524e9e/published) | Propensity AUC **0.771**, roll **0.885**, EWS **0.920**; dialer-priority list from `gold.score_*`. Ops: **TEAM_WEST_02** PTP kept **~18.4%** vs peers **~58%**; VEND_NORTH_01 outage **81**. Optional: mention paused SQL alerts on outage/NACH spikes + `collections-e2e-demo-refresh` job. |

---

## Suggested spoken open (15s)

> “This is a fully synthetic Indian bank collections demo on Databricks Free Edition — 50,000 accounts, Unity Catalog, Metric Views, Genie, and an AppKit workbench with Lakebase. Metrics are illustrative. Let’s start with the CRO pulse.”

## Suggested close (20s)

> “End-to-end: medallion SDP → Metric Views & four AI/BI dashboards → Genie → governed personas → CPU MLflow scores → EN/HI/TA copilot with RBI call-window guardrails → Lakebase-backed App. One DAB deploys the chain; Free Edition quotas respected with sequential jobs and warm-up.”

---

## Backup if App / Lakebase cold

1. Stretch CRO + Genie + Legal to ~7 minutes.  
2. Show governance via SQL persona map notebook.  
3. Show copilot eval evidence / Model dashboard AUCs instead of live chat.  
4. Delta fallback banner on App still demos the circuit breaker if App is up but LB is cold.

## Bookmark cheat-sheet

| Asset | URL |
|---|---|
| CRO | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce63e13299a1604ff93cff542/published |
| Ops | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce6e91d11ab4ea23960524e9e/published |
| Legal | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce764186ab9ed8ddf8585aa85/published |
| Model | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce7e01ec1acd29a0913840815/published |
| Genie | [REDACTED_DATABRICKS_HOST]/genie/rooms/01f1f25d41bd149794bc0c7878feffce |
| App | https://collections-workbench-1788071229250230.aws.databricksapps.com |
