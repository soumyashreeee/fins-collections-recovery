# Indian Bank Collections & Recovery Demo

Synthetic Indian retail/MSME collections and recovery hackathon demo on an **existing Databricks Free Edition** workspace (serverless only). Catalog: **`demo_collections_recovery`**. Scale: **50,000 accounts**, seed **42**, agent languages **`en` / `hi` / `ta`**.

Hero UX (sequenced): **AI/BI dashboards → Genie → App workbench + copilot** on Lakebase with Delta fallback. Covers medallion SDP, gold star schema + Metric Views, multi-step SARFAESI/DRT/Lok Adalat, UC RBAC personas with PII masking, CPU ML (propensity / roll-rate / EWS), and an EN/HI/TA collections copilot with RBI fair-practices guardrails.

Non-commercial hackathon use only. Bank name in synthetic data: *Bharat Trust Bank*.

**Workspace:** [REDACTED_DATABRICKS_HOST]  
**App:** https://collections-workbench-1788071229250230.aws.databricksapps.com (`collections-workbench`)

### Quick facts

- **Catalog:** `demo_collections_recovery`
- **Scale:** 50,000 accounts · seed 42 · languages `en`/`hi`/`ta`
- **Workspace path:** `/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo`
- **Bundle:** `DATABRICKS_BUNDLE_ENGINE=direct-exp databricks bundle validate|deploy -t dev`
- **E2E job:** `collections-e2e-demo-refresh` (generate → SDP full refresh → batch score → Lakebase sync)
- **Headline KPIs (post ML signal refresh):** WEST GNPA **~2.88%** (#1); TEAM_WEST_02 PTP **~18.4%** vs peers **~58%**; VENDOR_OUTAGE **81**; Diwali NACH **6,019**; Lok Adalat awards **201**; model AUCs **0.771 / 0.885 / 0.920**

---

## Architecture overview

```text
Synthetic generators (Job, seed=42, 50k accounts)
        │  Parquet/JSON + multi-step legal events
        ▼
 UC Volumes: raw_lms / raw_bureau / raw_channels / raw_field_legal (+ ref_rbi, ref_i18n)
        │  Auto Loader
        ▼
 ┌──────────────── Lakeflow SDP (ONE active pipeline) ────────────────┐
 │  BRONZE  raw append + quarantine                                    │
 │  SILVER  SCD2 customer/account + legal_case_stage history           │
 │  GOLD    star schema + scores + legal pipeline facts                │
 └───────────────────────────────┬────────────────────────────────────┘
                                 │
     ┌───────────────────────────┼───────────────────────────┐
     ▼                           ▼                           ▼
 Metric Views              Feature tables              UC Model Registry
     │                           │                           │
     ▼                           ▼                           ▼
 AI/BI Dashboards         Batch score Job            Foundation Model API
 (UX #1)                  → gold.score_*             (agent LLM)
     │                                                     │
     ▼                                                     │
 Genie Agent (UX #2)                                       │
     │                                                     │
     └──────────────────────┬──────────────────────────────┘
                            ▼
              App workbench + Copilot (UX #3)
                            │
              ┌─────────────┴─────────────┐
              ▼                           ▼
     Lakebase (fast case/PTP/legal)       Delta fallback: gold.* + action_log
```

**Free Edition envelope:** 1× SQL warehouse (2X-Small), ≤5 concurrent job tasks, one active SDP pipeline, ≤3 Apps (24h auto-stop), one Lakebase (scale-to-zero), no classic clusters / online tables / GPU Model Serving.

---

## Live demo links

| Surface | Link |
|---|---|
| CRO AI/BI | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce63e13299a1604ff93cff542/published |
| Ops AI/BI | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce6e91d11ab4ea23960524e9e/published |
| Legal AI/BI | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce764186ab9ed8ddf8585aa85/published |
| Model AI/BI | [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/01f1f25ce7e01ec1acd29a0913840815/published |
| Genie | [REDACTED_DATABRICKS_HOST]/genie/rooms/01f1f25d41bd149794bc0c7878feffce |
| App | https://collections-workbench-1788071229250230.aws.databricksapps.com |

**Demo script:** [`demo/demo-script.md`](demo/demo-script.md) · **Checklist:** [`demo/pre-demo-checklist.md`](demo/pre-demo-checklist.md) · **Warm-up:** [`demo/warmup-quota-runbook.md`](demo/warmup-quota-runbook.md) · **Screenshots:** [`docs/screenshots/`](docs/screenshots/)
---

## Repo / workspace layout

**Workspace folder:** `/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/`  
**Bundle deploy root:** `/Workspace/Users/<user>/.bundle/collections-recovery-demo/dev/`

```text
.
  databricks.yml
  README.md
  generators/                 # synthetic data (config.yaml + generate_all.py)
  pipelines/collections_medallion/
  metrics-dashboards/         # Metric Views SQL + 4 AI/BI dashboards
  genie/                      # Genie agent payload + bookmarks + tests
  governance/                 # masks, grants, persona verification
  ml/                         # features, train, batch score
  agent/                      # EN/HI/TA copilot + evals
  app/                        # workbench + Lakebase sync + SPA
  resources/                  # DAB jobs/pipeline (+ optional/alerts.yml)
  demo/                       # script, checklist, warm-up runbook
  docs/                       # plan, screenshots, milestone build reports
  .github/workflows/          # optional CI bundle deploy
```

**Docs:** [`docs/plan.md`](docs/plan.md) · [`docs/screenshots/`](docs/screenshots/) · [`docs/build-reports/`](docs/build-reports/)
---

## Catalogs, schemas, volumes, personas

### Catalog & schemas

| Object | Name | Status |
|---|---|---|
| Catalog | `demo_collections_recovery` | **Done** |
| Schemas | `bronze`, `silver`, `gold`, `features`, `metrics`, `ml`, `app`, `governance_demo` | **Done** |

### Volumes (bronze)

`/Volumes/demo_collections_recovery/bronze/{raw_lms,raw_bureau,raw_channels,raw_field_legal,ref_rbi,ref_i18n}`

### Compute / serving

| Resource | Id / name | Notes |
|---|---|---|
| SQL warehouse | `c51274e45c15c41f` · Serverless Starter Warehouse · 2X-Small | Shared by BI / Genie / App |
| Lakebase | project id `demo-collections-lb` (display `demo_collections_lb`) | Scale-to-zero; warm before demo |
| App | `collections-workbench` | 24h auto-stop; restart before live demo |
| Bundle | `collections-recovery-demo` | targets `dev` / `demo` |

### Personas (UC grants via persona service principals + workspace groups)

| Group | Role | PII | Row scope |
|---|---|---|---|
| `grp_field_tele_agent` | Field / tele agent | Masked | WEST + TN_CIRCLE |
| `grp_collections_manager` | Collections manager | Masked | All circles |
| `grp_compliance_audit` | Compliance / audit | **Unmasked** | All |
| `grp_executive_analyst` | Executive / analyst | Masked (+ name initials) | All |
| `grp_app_service` | App / service identity | Masked via app views | App path |

Free Edition demo switch uses `governance_demo.demo_persona_map` (+ App persona switcher) because custom-group `is_member()` does not flip in Serverless SQL. Real UC `SET MASK` / `SET ROW FILTER` proven on `governance_demo.dim_customer_pii`.

### Synthetic data snapshot (post ML signal refresh)

| Entity | Count |
|---|---|
| Customers | 40,000 |
| Accounts | 50,000 |
| DPD snapshots | ~1.38M |
| Bureau monthly | 480,000 |
| Contact attempts | 500,000 |
| PTPs | ~109k |
| Legal cases / stage events | ~4.8k / ~12k |
| NACH bounces | 6,019 |
| Scores (`gold.score_*`) | 50,000 each |

Injected anomalies (stable): Diwali NACH **6,019**, vendor outage **81**, TEAM_WEST_02 broken PTP, KCC EWS districts (AHMEDNAGAR + SOLAPUR), Lok Adalat WEST settle **201**.

---

## Milestone status

| Milestone | Status |
|---|---|
| **M0** Workspace bootstrap | **Done** |
| **M1** Synthetic generators → UC Volumes | **Done** |
| **M2** Medallion SDP + refresh job | **Done** |
| **M3** AI/BI dashboards + Metric Views (UX #1) | **Done** |
| **M4** Genie Agent (UX #2) | **Done** |
| **M5** Governance grants / masks / row filters | **Done** |
| **M6** ML feature tables + MLflow CPU models | **Done** |
| **M7** Collections copilot agent (EN/HI/TA) | **Done** |
| **M8** App + Lakebase (UX #3) | **Done** |
| **M9** Automation polish + hackathon script | **Done** |

---

## How to deploy and run

Prerequisites: `DATABRICKS_HOST` and `DATABRICKS_TOKEN` in the environment (never commit them). Free Edition profile only — serverless, no classic clusters.

```bash
# Validate & deploy (use direct-exp if Terraform checksum/OpenPGP fails on older hosts)
export DATABRICKS_BUNDLE_ENGINE=direct-exp   # optional workaround
databricks bundle validate -t dev
databricks bundle deploy -t dev --auto-approve

# Full refresh chain (sequential; FE concurrency-safe)
databricks bundle run e2e_demo_refresh -t dev
# Or individual jobs: collections-generate-synthetic → medallion → ml-batch-score → lakebase-sync

# Local regenerate (Databricks Connect serverless)
python generators/generate_all.py
```

Optional CI: [`.github/workflows/databricks-bundle.yml`](.github/workflows/databricks-bundle.yml) (needs `DATABRICKS_HOST` / `DATABRICKS_TOKEN` secrets). CLI deploy remains primary.

**Alerts:** SQL alerts on vendor outage (≥50) and Diwali NACH (≥1000) — created muted/paused for demo control; e2e job also has `email_notifications.on_failure`. Optional DAB Alert v2 YAML lives under `resources/optional/alerts.yml` (newer CLI resource schema).

**Pre-demo warm-up:** [`demo/pre-demo-checklist.md`](demo/pre-demo-checklist.md) — wake Lakebase → restart App (24h) → warm warehouse → smoke CRO + Genie + App.

---

## Free Edition constraints / known limits

| Constraint | Demo posture |
|---|---|
| Serverless only; **no classic clusters** | Never reference classic configs |
| **1×** SQL warehouse **2X-Small** | Shared across BI / Genie / App |
| **≤5** concurrent job tasks | E2E job chains via `run_job_task` (sequential) |
| **One** active SDP pipeline per type | Single `collections-medallion` pipeline |
| **≤3** Apps; **24h** auto-stop | One demo App; restart before live demo |
| **One** Lakebase project; scale-to-zero | Warm before demo; Delta fallback required |
| No online tables; no GPU Model Serving | CPU train + batch score Jobs; FM APIs for agent |
| No account console / SSO / SCIM | Local workspace groups + persona SPs for UC grants |
| Fair-use compute; non-commercial | Triggered pipelines; 50k account cap |
| Custom-group `is_member()` false in Serverless SQL | Persona map + App switcher for live wow |
| Alert v2 not in this CLI’s DAB `resources` schema | Alerts created via SQL Alerts API; YAML under `resources/optional/` |
| Terraform OpenPGP key expiry on some hosts | `DATABRICKS_BUNDLE_ENGINE=direct-exp` deploy path |

---

## How this scales to a real bank

This demo packs medallion layers, features, metrics, ML, app views, and governance into **one catalog** so Free Edition stays simple. A production Indian bank should organize Unity Catalog **domain-first**, not layer-first.

### Domain-first Unity Catalog (recommended)

1. **One metastore per region** — aligns with RBI data-residency expectations (e.g., India region metastore; no cross-border raw PII).
2. **Catalog per domain per environment**, for example:
   - `prod_collections`, `prod_lending`, `prod_risk`, `prod_finance`, `prod_customer360`
   - Parallel `dev_*` / `test_*` (or `uat_*`) catalogs bound to the matching workspaces
3. **Schemas as medallion layers *or* subdomains** inside the domain catalog. Collections example:
   - Layers: `bronze`, `silver`, `gold`
   - Subdomains: `soft_collections`, `field_collections`, `legal` (schemas inside the domain catalog)
4. **Shared catalogs** (cross-domain, tightly governed):
   - `prod_reference` — RBI calendar, product master, branch/geo, holiday calendars
   - `prod_governance` — masking UDFs, tags, audit views, policy tables
   - `prod_sandbox` — analyst scratch (TTL / quarantine)
   - `prod_ml` / `prod_features` — feature store & model artifacts consumed across domains
5. **Data products, not raw sharing** — domains publish curated **gold tables, views, and Metric Views**. Other domains (`risk`, `finance`, `customer360`) read those products — **never** peer bronze/silver.
6. **Promote code, not data** — DAB/Terraform pipelines deploy the same code to `dev_*` → `test_*` → `prod_*` catalogs. Workspaces bind to environment catalogs; do not copy production tables into lower envs as the promotion path.
7. **Identity & grants** — IdP-synced groups only (`grp_collections_reader`, `grp_collections_writer`, `grp_collections_steward`, …). **Never** grant to individuals. Reader / writer / steward roles at catalog or schema scope.
8. **PII once in governance** — column tags for `aadhaar`, `pan`, `phone` (and similar); attribute-based masking + row filters defined in `prod_governance` and applied centrally. Service principals for Jobs/Apps/pipelines; **managed storage per catalog**.
9. **Everything as code** — DABs for jobs/pipelines/dashboards; Terraform (or equivalent) for metastore bindings, catalogs, storage credentials, external locations, and group grants.

### Contrast with other layouts

| Layout | Pattern | When it hurts |
|---|---|---|
| **Domain-first (recommended)** | `prod_collections.gold.*` | Slightly more catalogs to manage; clearest ownership & blast radius |
| **Layer-first** | `prod_bronze` / `prod_silver` / `prod_gold` spanning all domains | Cross-domain grant sprawl; hard to give Collections ownership without over-sharing Risk/Lending raw data |
| **Hybrid** | Domain catalogs + shared `prod_bronze_landing` | Acceptable for a single landing zone; still publish gold products per domain — do not let hybrid become “everyone reads everyone else’s bronze” |

### Demo → real-bank mapping

| This demo | Real-bank equivalent |
|---|---|
| Single metastore (FE default) | One metastore per region (India residency) |
| `demo_collections_recovery` (one catalog) | `prod_collections` (+ `dev_collections`, `test_collections`) |
| Schemas `bronze` / `silver` / `gold` | Same layers **inside** `prod_collections`; optionally split `soft_collections`, `field_collections`, `legal` |
| Schemas `features` / `ml` | `prod_features` / `prod_ml` (shared) or `prod_collections.features` if domain-owned |
| Schema `metrics` | Metric Views in `prod_collections.gold` or `prod_collections.metrics` |
| Schema `app` | Secured views in domain catalog; App SP reads only `app` / gold products |
| Schema `governance_demo` + local mask UDFs | `prod_governance` catalog: tags, masking functions, row-filter policies, audit views |
| Volumes `ref_rbi`, `ref_i18n` under bronze | `prod_reference` (RBI calendar, product master, notice templates, i18n banks) |
| Workspace groups `grp_*` | IdP-synced AD/Okta groups with reader/writer/steward roles |
| Single FE workspace | Dev / test / prod workspaces bound to matching catalogs |
| DAB only | DABs + Terraform for metastore, storage, grants |
| Synthetic PII + demo masks | Tagged PII columns + ABAC masks/row filters enforced for all consumers |

---

## Volumes (quick path)

`/Volumes/demo_collections_recovery/bronze/{raw_lms,raw_bureau,raw_channels,raw_field_legal,ref_rbi,ref_i18n}`
