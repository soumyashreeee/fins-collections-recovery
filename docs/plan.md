---
name: Indian Bank Collections & Recovery Demo (Databricks Free Edition)
overview: >-
  Planning-only blueprint for a fully synthetic Indian retail/MSME collections and
  recovery hackathon demo on an existing Databricks Free Edition workspace
  (serverless-only), catalog `demo_collections_recovery`. Hero UX is all three
  surfaces in sequence: AI/BI dashboards → Genie → AppKit copilot (EN/HI/TA) on
  Lakebase with Delta fallback. Covers medallion SDP, star schema + Metric Views,
  multi-step SARFAESI/DRT/Lok Adalat, four UC RBAC personas with PII masking,
  MLflow propensity/roll-rate/early-warning (CPU/batch), RBI fair-practices
  guardrails, and DABs/Jobs — sized for a polished 5–10 minute wow demo at ~50k accounts.
todos:
  - id: m0-workspace-bootstrap
    content: "Milestone 0 — Existing FE workspace: catalog demo_collections_recovery, schemas/volumes, SQL WH check, Lakebase project (1), DAB skeleton, quota/warm-up runbook"
    status: pending
  - id: m1-synthetic-data
    content: "Milestone 1 — Synthetic generators at 50k accounts; EN/HI/TA language prefs; multi-step legal case transitions; anomalies; seed reproducibility"
    status: pending
  - id: m2-medallion-pipelines
    content: "Milestone 2 — Single Lakeflow SDP bronze→silver→gold with expectations; legal stage SCD; triggered Job update"
    status: pending
  - id: m3-aibi-dashboards
    content: "Milestone 3 — UX surface 1: star schema + Metric Views + AI/BI dashboards (CRO/ops/legal/model) for hackathon story beats"
    status: pending
  - id: m4-genie-agent
    content: "Milestone 4 — UX surface 2: Genie Agent over gold + Metric Views; India collections vocabulary; bookmarked wow questions"
    status: pending
  - id: m5-governance-personas
    content: "Milestone 5 — Four RBAC personas (field/tele agent, collections manager, compliance/audit, executive/analyst) with exact UC grants/masks + lineage demo"
    status: pending
  - id: m6-ml-models
    content: "Milestone 6 — Offline feature tables; propensity/roll-rate/EWS on CPU; MLflow + UC registry; batch scoring Job"
    status: pending
  - id: m7-agentic-ai
    content: "Milestone 7 — Collections copilot agent EN/HI/TA; tools over UC; RBI guardrails; MLflow tracing & evaluation"
    status: pending
  - id: m8-appkit-lakebase
    content: "Milestone 8 — UX surface 3: AppKit workbench+copilot; Lakebase sync for fast loads; cold-start mitigation; Delta fallback; 24h App restart runbook"
    status: pending
  - id: m9-automation-hackathon
    content: "Milestone 9 — DABs/Jobs/alerts/CI-friendly deploy; 5–10 min hackathon demo script polish; end-to-end rehearsal + handoff"
    status: pending
---

# Indian Bank Collections & Recovery Demo — Build Plan

**Status:** Planning only — decisions locked from user answers; remaining items are **assumptions** (§9). Do not implement until final go-ahead.  
**Target platform:** Databricks Free Edition (serverless only) — **existing workspace**.  
**Catalog:** `demo_collections_recovery`  
**Success bar:** Non-commercial **hackathon** demo — polished **5–10 minute** story with clear wow moments.  
**Scale:** **~50,000 accounts**.  
**Agent languages:** English, Hindi, Tamil (`en` / `hi` / `ta`).  
**Hero UX (all three, sequenced):** (1) AI/BI dashboards → (2) Genie → (3) AppKit copilot on Lakebase.  
**Primary sources for Free Edition constraints:** [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) (updated Nov 16, 2026), [Free Edition overview](https://docs.databricks.com/aws/en/getting-started/free-edition), Databricks product skills.

---

## 0. Executive summary

Build a **quota-aware, serverless-only** hackathon demo on the **existing** Free Edition workspace that walks judges through Indian collections & recovery with three sequenced UX surfaces:

1. Ingest synthetic LMS, bureau, channel, field, and **multi-step legal** feeds into **Volumes → Bronze**.
2. Clean via **one Lakeflow Spark Declarative Pipeline (SDP)** with **data quality expectations**.
3. Publish a **gold star schema** + **Metric Views** → **AI/BI dashboards** (UX #1) and a **Genie Agent** (UX #2).
4. Enforce **Unity Catalog** with **four RBAC personas** and **row/column masking** on Aadhaar / PAN / phone.
5. Train **CPU** propensity-to-pay, roll-rate, and early-warning models with **MLflow** + UC registry; **batch score**.
6. Run a **collections copilot** (EN/HI/TA) with NBA, script/notice drafting, **RBI fair-practices** guardrails, UC tool-calling, **MLflow tracing/eval**.
7. Ship **AppKit** workbench + chat (UX #3) backed by **Lakebase** for fast case loads (with **cold-start mitigation** and **Delta fallback**).
8. Package as **DABs** + Jobs/alerts; rehearse a **5–10 minute** wow script.

**Non-negotiable Free Edition posture:** **1× SQL warehouse (2X-Small)**, **≤5 concurrent job tasks**, **one active SDP pipeline per type**, **≤3 Apps (24h auto-stop)**, **one Lakebase (scale-to-zero)**, **no classic clusters**, **no online tables**, **no GPU Model Serving**, **fair-use quota**, **non-commercial use only**.

---

## 0.1 Locked decisions (user answers)

| Topic | Decision |
|---|---|
| Workspace | **Existing** Free Edition workspace (not greenfield) |
| Catalog | `demo_collections_recovery` |
| Hero UX | **All three:** AI/BI → Genie → AppKit (sequenced in milestones M3 → M4 → M8) |
| Scale | **50k accounts** |
| Agent languages | **English, Hindi, Tamil** |
| Legal workflow | **Multi-step** SARFAESI / DRT / Lok Adalat with stage transitions |
| Success bar | **Non-commercial hackathon**; polish a **5–10 min** demo |
| Lakebase | **Yes** — for fast app loads; design cold-start mitigation + Delta fallback |
| RBAC | **Four personas** with distinct grants/masking (see §5.5) |

---

## 1. Free Edition feasibility matrix (verified)

| Capability | Free Edition status | Plan posture / fallback |
|---|---|---|
| Serverless notebooks / Jobs / pipelines | Supported; fair-use quota | Keep daily compute budget; triggered pipelines; sequential jobs |
| Classic clusters / custom compute | **Not supported** | Never reference classic configs |
| SQL warehouse | **1× 2X-Small only** | BI / Genie / App analytics share this warehouse |
| Concurrent job tasks | **Max 5** | Cap at 4 concurrent; sequentialize heavy steps |
| Lakeflow SDP / pipelines | **One active pipeline per type** | Single medallion pipeline (bronze→silver→gold) |
| Lakeflow Connect CDC | **Unsupported** | Synthetic file drops to UC Volumes + Auto Loader |
| Databricks Apps | **Up to 3**; auto-stop after **24h** | One demo App (+ optional `dev-`); restart before live demo |
| Lakebase Postgres | **1 project**, scale-to-zero | **Use for App fast reads**; warm before demo; **Delta fallback** if cold/unavailable |
| Model Serving | Limited endpoints; **no GPU serving**; **no provisioned throughput**; **no custom models on GPU / batch inference** | CPU train; **batch inference via Jobs**; agent via **Foundation Model APIs** (`system.ai.*`) |
| AI Search | **1 endpoint**, 1 SU; **no Direct Vector Access** | Prefer SQL/tool retrieval; tiny FAQ index only if needed |
| Online tables | **Unsupported** | Offline feature tables + gold score tables as serving layer |
| Unity Catalog | Default / enabled | Four personas, masks, tags, lineage |
| AI/BI + Genie | Supported | UX surfaces #1 and #2 |
| MLflow | Supported | Experiments + UC model versions |
| AI Runtime / GPUs | Limited after LinkedIn verification | **Assumption: CPU-only** — do not depend on GPUs |
| R / Scala | **Unsupported** | Python + SQL only |
| Account console / SSO / SCIM | **Unsupported** | Local workspace groups for personas |
| Commercial use | **Not allowed** | Hackathon / learning framing only |

**Quota operating rules**

- Fixed scale: **50k accounts**; **12 months** history; **month-end snapshots for all** + **daily snapshots for DPD>0 only**.
- Prefer **triggered** SDP updates.
- Cap concurrent Job tasks at **4**.
- Small XGBoost / logistic models; early stopping.
- **Pre-demo warm-up:** start Lakebase → restart App → warm SQL warehouse → smoke query on synced case table → open AI/BI bookmark.

---

## 2. Architecture and data flow

### 2.1 Logical architecture

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│              Existing Free Edition Workspace · catalog demo_collections_recovery │
│              UC metastore (1) · Serverless · 1× SQL WH 2X-Small · 1× Lakebase   │
└──────────────────────────────────────────────────────────────────────────────┘

 Synthetic generators (Job, seed=42, 50k accounts)
        │  Parquet/JSON + multi-step legal events
        ▼
 UC Volumes: raw_lms / raw_bureau / raw_channels / raw_field / raw_legal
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
              AppKit Copilot + workbench (UX #3)
                            │
              ┌─────────────┴─────────────┐
              ▼                           ▼
     Lakebase (fast case/PTP/legal        Delta fallback:
     serving tables, scale-to-zero)       gold.* + action_log
```

### 2.2 Mermaid — end-to-end flow

```mermaid
flowchart TB
  subgraph GEN["Synthetic data Job · 50k accounts"]
    G1[Faker + domain generators<br/>EN/HI/TA · multi-step legal]
  end

  subgraph RAW["UC Volumes · demo_collections_recovery"]
    V1[(raw_lms)]
    V2[(raw_bureau)]
    V3[(raw_channels)]
    V4[(raw_field_legal)]
  end

  subgraph SDP["Single SDP Pipeline"]
    B[Bronze]
    S[Silver + legal stage SCD]
    Go[Gold star schema]
    B --> S --> Go
  end

  subgraph GOV["Four UC personas"]
    P1[Field/Tele Agent]
    P2[Collections Manager]
    P3[Compliance/Audit]
    P4[Executive/Analyst]
  end

  subgraph UX["Hackathon UX sequence"]
    DASH[1 AI/BI Dashboards]
    GENIE[2 Genie Agent]
    APP[3 AppKit + Lakebase]
  end

  subgraph ML["ML + Agent"]
    FT[Offline features]
    TRAIN[MLflow CPU]
    REG[UC Registry]
    SCORE[Batch score]
    AGENT[Copilot EN/HI/TA]
  end

  G1 --> V1 & V2 & V3 & V4 --> B
  Go --> DASH --> GENIE --> APP
  Go --> FT --> TRAIN --> REG --> SCORE --> Go
  Go --> AGENT --> APP
  Go -->|sync / CDC-lite Job| APP
  GOV -.-> Go & DASH & APP
```

### 2.3 Mermaid — collections + multi-step legal

```mermaid
stateDiagram-v2
  [*] --> Current: DPD 0
  Current --> SMA0: 1–30
  SMA0 --> SMA1: 31–60
  SMA1 --> SMA2: 61–90
  SMA2 --> NPA_Substandard: >90 IRAC
  NPA_Substandard --> NPA_Doubtful
  NPA_Doubtful --> NPA_Loss

  SMA0 --> Soft: SMS/WA/IVR/Tele
  SMA1 --> Soft
  SMA2 --> Hard: Field
  Soft --> PTP
  PTP --> Resolved: kept
  PTP --> BrokenPTP: miss
  BrokenPTP --> Hard
  Soft --> RestructureOTS

  NPA_Substandard --> SARFAESI_Demand: §13(2) notice
  SARFAESI_Demand --> SARFAESI_Possession: §13(4)
  SARFAESI_Possession --> SARFAESI_Sale: auction/sale notice
  SARFAESI_Sale --> Recovery: sale proceeds
  SARFAESI_Demand --> DRT_Filed: borrower challenge / bank application
  DRT_Filed --> DRT_Hearing
  DRT_Hearing --> DRT_Order
  DRT_Order --> Recovery
  NPA_Doubtful --> LokAdalat_Referred
  LokAdalat_Referred --> LokAdalat_Settled: consent award
  LokAdalat_Referred --> LokAdalat_Failed: back to SARFAESI/DRT
  LokAdalat_Settled --> Recovery
  Recovery --> [*]
  Resolved --> [*]
```

### 2.4 Catalog / schema layout (**locked**)

```text
catalog: demo_collections_recovery
  schemas:
    bronze           # SDP streaming tables + Volumes
    silver           # conformed entities + legal stage history
    gold             # star schema, scores, action_log (Delta fallback)
    features         # offline feature tables
    metrics          # Metric Views
    ml               # training sets, prediction archive, registered models
    app              # secured views for App / personas
    governance_demo  # policy examples / dual-view demos
```

Volumes:

- `/Volumes/demo_collections_recovery/bronze/raw_lms`
- `/Volumes/demo_collections_recovery/bronze/raw_bureau`
- `/Volumes/demo_collections_recovery/bronze/raw_channels`
- `/Volumes/demo_collections_recovery/bronze/raw_field_legal`
- `/Volumes/demo_collections_recovery/bronze/ref_rbi` (fair-practices + notice templates — synthetic)
- `/Volumes/demo_collections_recovery/bronze/ref_i18n` (EN/HI/TA phrase banks)

**Lakebase (1 project):** `demo_collections_lb` — synced serving tables for App fast path (see §5.9).

---

## 3. India domain model (must-cover content)

### 3.1 Product lines

| Product code | Name | Typical ticket size (synthetic INR) | Notes |
|---|---|---|---|
| PL | Personal loan | 50k–15L | Soft→hard fast |
| CC | Credit card | 10k–5L | Min-due logic |
| HL | Home loan | 15L–2Cr | SARFAESI primary |
| AL | Auto / two-wheeler | 40k–25L | Repossession path |
| MSME | MSME / business | 2L–5Cr | Restructuring / OTS |
| GL | Gold loan | 20k–20L | Pledge auction |
| KCC | KCC / agri | 50k–10L | Seasonal; EWS story |

### 3.2 Delinquency / IRAC (demo taxonomy)

| Bucket | Definition (demo) | Stage bias |
|---|---|---|
| CURRENT | DPD = 0 | Monitoring |
| SMA-0 | 1–30 DPD | Soft |
| SMA-1 | 31–60 DPD | Soft + tele |
| SMA-2 | 61–90 DPD | Field |
| NPA_SUBSTANDARD | >90 DPD / IRAC trigger | Legal prep |
| NPA_DOUBTFUL | aged NPA | Legal / OTS / Lok Adalat |
| NPA_LOSS | written-down | Recovery / write-off |

GNPA %, NPA %, PCR are **illustrative** demo metrics (banner in UI).

### 3.3 Collections stages & channels

Soft (SMS, WhatsApp, IVR, tele), hard/field, restructuring/OTS, NACH/e-mandate bounces, bureau (synthetic CIBIL-like) context.

### 3.4 Multi-step legal workflow (**locked depth**)

Track cases in `fact_legal_case` + `fact_legal_stage_event` (append-only transitions):

| Process | Stages (ordered) | Example transitions |
|---|---|---|
| SARFAESI | `DEMAND_13_2` → `POSSESSION_13_4` → `SALE_NOTICE` → `SALE_COMPLETED` / `WITHDRAWN` | Clock days between stages; secured HL/AL/MSME bias |
| DRT | `FILED` → `HEARING` → `ORDER` → `EXECUTION` / `DISMISSED` | Can branch from SARFAESI challenge |
| Lok Adalat | `REFERRED` → `SITTING` → `AWARD_CONSENT` / `FAILED` | Higher settle rate; feeds recovery KPI |

Each event: `case_id`, `from_stage`, `to_stage`, `event_ts`, `actor_role`, `document_type`, `amount_claimed`, `amount_settled`. Gold exposes pipeline funnel KPIs for the legal AI/BI page and App case timeline.

### 3.5 PTP & outcomes

PTP kept vs broken; outcomes: full/partial pay, restructure, OTS, legal recovery, write-off, roll-forward.

### 3.6 RBI fair-practices guardrails

- Calls only **08:00–19:00 IST** (simplified holiday flag on `dim_calendar`).
- No harassment lexicon; RPC required before sensitive disclosure.
- Honor language preference **en / hi / ta**.
- Legal drafts from **template bank only** (no invented threats).
- Violations → tool refusal + `guardrail_block` in `action_log`.

### 3.7 Regional / language segmentation

- State skew (top 8 ≈ 70%).
- `language_pref` ∈ {`en`,`hi`,`ta`} for agent drafts; additional regional tags optional for routing metrics only.
- TN / Pondicherry skew → `ta`; Hindi belt → `hi`; metros → higher `en`.

### 3.8 KPI definitions (Metric Views)

Collection efficiency, roll/flow rates, resolution rate, PTP kept rate, cost to collect, recovery rate, NPA/GNPA %, PCR, agent productivity, contact rate, RPC rate — plus **legal stage conversion** (e.g., demand→possession, Lok Adalat settle rate).

Dimensions: product, state, bucket, stage, channel, language, agent team, vintage, legal process.

---

## 4. Synthetic data design

### 4.1 Principles

Story-driven skew; masters first; Spark + Faker + Pandas UDFs; no `.cache()`; `SEED = 42`; fake PII only.

### 4.2 Core tables (additions bolded)

Dims/facts as before, plus:

| Table | Key fields |
|---|---|
| `fact_legal_case` | case_id, account_id, process, current_stage, filed_on, status, secured_flag |
| **`fact_legal_stage_event`** | event_id, case_id, from_stage, to_stage, event_ts, actor_role, doc_type, amounts |
| `dim_customer` | …, **language_pref ∈ {en,hi,ta}** |
| Lakebase serving | `lb_case_snapshot`, `lb_open_ptp`, `lb_legal_timeline`, `lb_agent_queue` (denormalized, PK-indexed) |

### 4.3 Target volumes (**locked ~50k**)

| Entity | Target |
|---|---|
| Customers | ~40k |
| Accounts | **50,000** |
| DPD | 12 month-ends × 50k + daily for ~8–12% delinquent cohort |
| Contact attempts | ~400k–800k |
| PTPs | ~40k–80k |
| Legal cases | ~3k–5k with **multiple stage events each** |
| Bureau monthly | ~40k × 12 |

### 4.4 Distributions

Unchanged skew patterns; language mix target roughly **en 35% / hi 45% / ta 20%** (adjust to state logic). Legal: majority SARFAESI on secured; subset DRT branch; Lok Adalat on doubtful MSME/PL pocket for settle wow-moment.

### 4.5 Injected anomalies (hackathon wow hooks)

1. Diwali NACH bounce spike (MH/GJ, CC/PL) → efficiency dip.  
2. Vendor tele outage `VEND_NORTH_01` → contact rate collapse.  
3. KCC early-warning pocket (two districts).  
4. Broken-PTP field team → cost-to-collect ↑.  
5. Persona masking contrast (agent vs compliance vs executive).  
6. After-hours call → guardrail block (copilot wow).  
7. **Lok Adalat settle cluster** lifting recovery rate in one circle (legal funnel wow).

### 4.6 Generator layout

Same `generators/` package; `config.yaml` locks `n_accounts: 50000`, `languages: [en,hi,ta]`, `legal_multistep: true`, `seed: 42`.

---

## 5. Layer-by-layer build steps

### 5.1 Platform bootstrap (existing workspace)

1. Use existing Free Edition workspace profile (user-provided; do not create a new account).
2. Create catalog **`demo_collections_recovery`** + schemas/volumes if missing.
3. Verify **1×** serverless SQL warehouse (2X-Small); record id in DAB.
4. Create **one** Lakebase project `demo_collections_lb` (scale-to-zero).
5. Scaffold DAB targets `dev` / `demo`.
6. Write **warm-up runbook** (Lakebase + App + warehouse).

### 5.2–5.3 Ingestion & medallion SDP

As before: Volumes → Auto Loader bronze → silver (SCD2 + **legal stage history**) → gold; **one** triggered pipeline; expectations on keys, DPD, enums, legal stage graph validity (`from→to` in allowed transition set).

### 5.4 Semantic layer — UX sequencing

**M3 — AI/BI (UX #1):** Metric Views + dashboards: Executive CRO, Ops floor, Legal funnel, Model monitoring. Bookmark tiles that hit anomalies #1/#2/#7.

**M4 — Genie (UX #2):** Agent grounded on gold + Metric Views; instructions for SMA/NPA/PTP/SARFAESI/GNPA/Lok Adalat; saved questions in EN (judges) with optional HI/TA follow-ups.

**Fallback:** non-materialized Metric Views + pre-aggregated gold helpers if 2X-Small struggles.

### 5.5 Governance — four RBAC personas (**locked**)

Workspace groups (Free Edition local groups; no SCIM):

| # | Group | Demo role |
|---|---|---|
| 1 | `grp_field_tele_agent` | Field / tele-caller agent |
| 2 | `grp_collections_manager` | Collections manager |
| 3 | `grp_compliance_audit` | Compliance / audit officer |
| 4 | `grp_executive_analyst` | Executive / credit analyst (CRO view) |

Also: `grp_app_service` (service principal / app identity) — not a live demo switch persona.

#### Column masking policy (shared functions)

Apply on `silver.dim_customer`, `app.v_customer`, and any gold/app views exposing PII:

| Column | Mask expression (conceptual) |
|---|---|
| `aadhaar_synth` | show last 4 only: `XXXX-XXXX-` \|\| right(aadhaar,4) unless unmasked grant |
| `pan_synth` | `XXXXXX` \|\| right(pan,4) unless unmasked |
| `phone_synth` | `XXXXXX` \|\| right(phone,4) unless unmasked |
| `customer_name` | full for ops roles; initials-only for executive aggregate exports if needed |

Implement via UC **column masks** + **row filters**; privileged override via group membership checked in mask UDF / `is_account_group_member`.

#### Row filters

| Group | Row filter |
|---|---|
| `grp_field_tele_agent` | `agent_id = current_agent_id()` **OR** `assigned_team = current_team()` (demo: filter to one team/state circle, e.g. `circle IN ('WEST','TN_CIRCLE')`) |
| `grp_collections_manager` | All accounts in managed circles (multi-state); no customer-level deny |
| `grp_compliance_audit` | All rows (audit scope) |
| `grp_executive_analyst` | All rows on **aggregate** objects; on detailed customer views, same as manager **but** PII remains masked |

#### Grants matrix (exact intent)

Legend: R=`SELECT`, X=`EXECUTE` (functions), NX=no access, M=write via App actions only (`INSERT` on `action_log` / Lakebase action tables).

| Object | Agent | Manager | Compliance | Executive |
|---|---|---|---|---|
| `bronze.*` | NX | NX | R (lineage/audit) | NX |
| `silver.*` raw tables | NX | NX | R | NX |
| `gold.fact_*` / dims (non-PII) | R via `app.v_*` only | R | R | R |
| `app.v_agent_queue` | R (+ team row filter) | R | R | R |
| `app.v_case_360` | R (team filter); **PII masked** | R; **PII masked** | R; **PII unmasked** | R; **PII masked** |
| `app.v_customer_pii` | NX | NX | R unmasked | NX |
| `metrics.*` / Metric Views | NX | R | R | R |
| `ml.*` models & `gold.score_*` | R scores only via app view | R | R | R |
| `features.*` | NX | NX | R | NX |
| `gold.action_log` / LB actions | M (own actions) | R + M | R | R |
| `system.access.audit` (if available) | NX | NX | R | NX |
| CREATE/MODIFY pipelines, masks | NX | NX | NX (demo reader) | NX |

**Compliance** is the only persona that sees **full Aadhaar/PAN/phone** in the dual-view wow moment. **Agent** sees masked PII on the case they work. **Executive** sees portfolio KPIs + masked detail drill. **Manager** sees team performance + masked customer detail.

**Demo switch:** four bookmark logins or “Run as” SQL snippets / App role simulator that sets `demo_persona` for screenshot path if multi-user login is awkward on Free Edition (**assumption:** App includes a **persona switcher** for hackathon that still documents real UC grants applied to groups).

### 5.6 ML

Offline features; three CPU models; MLflow → UC registry; batch score → `gold.score_*`; no online tables / GPU serving.

### 5.7 Agentic AI

Tools: `get_account_snapshot`, `list_open_ptps`, `recommend_nba`, `draft_call_script`, `draft_notice`, `advance_legal_stage` (validate transition), `log_action`, `check_call_window`.

- System prompt: collections assistant; **en/hi/ta**; never invent balances; cite bucket/stage/legal stage.
- Guardrails + MLflow tracing/eval (correctness, policy, toxicity, groundedness, **language match**).
- Phrase banks in Volume `ref_i18n` for Tamil/Hindi quality.

**FM assumption:** use available `system.ai.*` chat model on Free Edition; if unavailable, deterministic NBA + templates.

### 5.8 Automation & DABs

Sequential Job: generate → SDP update → metric helpers → batch_score → **Lakebase sync** → DQ asserts → notify. Weekly train separate. `bundle validate/deploy/run` smoke. Alerts on efficiency drop / bounce spike / legal funnel stall.

**CI assumption:** `databricks bundle` from CLI primary; add GitHub Action only if repo secrets exist.

### 5.9 Demo app UX + Lakebase (**UX #3**)

**AppKit** pages: Portfolio pulse, Case workbench (timeline incl. **legal stages**), Copilot chat (**EN/HI/TA**), Model lab, Governance persona contrast.

#### Lakebase design (fast loads)

- **Why:** Case 360, agent queue, open PTPs, legal timeline need low-latency keyed reads for App wow.
- **What syncs (Job after gold refresh):** denormalized snapshots `lb_case_snapshot`, `lb_agent_queue`, `lb_open_ptp`, `lb_legal_timeline` (subset of columns; PII masked at sync for non-compliance path; compliance path reads UC view).
- **Writes:** PTP create / copilot actions → Lakebase first → async append to `gold.action_log`.

#### Cold-start mitigation (Free Edition scale-to-zero)

1. **T−10 min runbook:** `lakebase start` / first ping SELECT 1; keep connection pool warm with App healthcheck every 2–3 min during demo window.  
2. App boot: parallel warm query + show skeleton UI; never block chat shell on LB.  
3. **Circuit breaker:** if LB ping > N seconds or fails → **automatic Delta fallback** (`app.v_case_360` via SQL warehouse) with banner “Serving: Delta fallback”.  
4. Sync Job is **idempotent** upsert by PK; if LB down, skip sync without failing whole pipeline (alert only).  
5. Hackathon tip: leave a tiny keep-alive Job/notebook tick during judging slot if quota allows; otherwise manual warm.

#### App constraints

- Auto-stop **24h** → restart in runbook.  
- Count against **3 Apps** limit — ship one production name.

---

## 6. Hackathon demo storyline / script (**5–10 minutes**)

Polished path for judges (favor wow density over completeness):

| Time | Surface | Beat |
|---|---|---|
| 0:00–1:00 | **AI/BI** | CRO dashboard: GNPA ↑, West efficiency ↓ — “what broke?” |
| 1:00–2:30 | **Genie** | Ask: roll SMA-0→SMA-1 by product in Maharashtra; then NACH bounce during Diwali week |
| 2:30–3:30 | **AI/BI Legal** | SARFAESI funnel + Lok Adalat settle cluster recovery bump |
| 3:30–5:00 | **Governance** | Flip Agent → Compliance: masked vs full PAN/Aadhaar; quick lineage tile→bronze |
| 5:00–8:30 | **AppKit Copilot** | Open TN Tamil-pref CC case; draft script in **Tamil**; try 22:30 call → **guardrail block**; accept NBA + PTP; show legal timeline advance |
| 8:30–10:00 | **Close** | Propensity-ranked dialer list; cost-to-collect vs PTP kept; optional alert that fired on bounce spike |

**Backup if App/Lakebase cold:** stretch Genie + AI/BI to 7 min; show copilot via traced notebook eval screenshot.

**Speaker notes:** synthetic data; Free Edition; metrics illustrative; non-commercial hackathon.

---

## 7. Phased milestones (worker-sized, UX-sequenced)

### Milestone 0 — Workspace bootstrap
**Owner:** platform  
**Deliverables:** `demo_collections_recovery` catalog/schemas/volumes; Lakebase project; DAB skeleton; warehouse id; warm-up/quota runbook.  
**Exit:** `bundle validate` OK; `SELECT 1` warehouse; Lakebase project exists.

### Milestone 1 — Synthetic data (50k)
**Owner:** data eng / domain  
**Deliverables:** generators; EN/HI/TA prefs; multi-step legal events; anomalies; manifest.  
**Exit:** 50k accounts ±2%; legal transition asserts pass; anomalies SQL-detectable.

### Milestone 2 — Medallion SDP
**Owner:** data eng  
**Deliverables:** single SDP bronze/silver/gold; legal stage expectations; trigger Job.  
**Exit:** full refresh success on FE; DQ clean except quarantines.

### Milestone 3 — AI/BI dashboards (UX #1)
**Owner:** analytics  
**Deliverables:** star schema docs; Metric Views; CRO/Ops/Legal/Model dashboards; hackathon bookmarks.  
**Exit:** all §3.8 KPIs visible; anomaly tiles render.

### Milestone 4 — Genie Agent (UX #2)
**Owner:** analytics / GenAI  
**Deliverables:** Genie over gold+metrics; vocabulary instructions; saved wow questions.  
**Exit:** roll-rate + Diwali bounce questions answer correctly.

### Milestone 5 — Governance personas
**Owner:** governance  
**Deliverables:** four groups; grants/masks/row filters per §5.5; lineage + audit notebook; persona demo path.  
**Exit:** Compliance unmasked vs others masked proven by SQL.

### Milestone 6 — ML
**Owner:** ML eng  
**Deliverables:** features; 3 CPU models; UC registry; batch score Job; monitoring tiles.  
**Exit:** `gold.score_*` populated; AUC/PR noted for propensity.

### Milestone 7 — Agentic AI (EN/HI/TA)
**Owner:** GenAI  
**Deliverables:** tool agent; i18n phrase banks; RBI guardrails; traces + evals.  
**Exit:** after-hours block; TA/HI script grounded; eval gate baseline green.

### Milestone 8 — AppKit + Lakebase (UX #3)
**Owner:** app eng  
**Deliverables:** AppKit workbench+copilot; LB sync; cold-start + Delta fallback; smoke tests; App restart runbook.  
**Exit:** case 360 loads from LB when warm; fallback banner works when LB stopped; smoke green.

### Milestone 9 — Automation + hackathon rehearsal
**Owner:** tech lead / platform  
**Deliverables:** full DAB; alerts; CI-friendly deploy; **5–10 min script** final; dry run notes; README.  
**Exit:** one timed rehearsal ≤10 min on FE with warm-up checklist.

---

## 8. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Fair-use quota mid-demo | Compute off | 50k cap; sequential jobs; day-before rehearsal; warm-up only |
| App 24h auto-stop | UX #3 down | Restart runbook; AI/BI+Genie backup path |
| Lakebase cold start | Slow case loads | T−10 warm; keep-alive; **Delta fallback circuit breaker** |
| Only 1 Lakebase | No HA | Fallback is mandatory design, not afterthought |
| FM unavailable | Weak copilot | Templates + deterministic NBA |
| Tamil quality | Demo risk | Human-reviewed phrase bank; short scripted TA utterance |
| Four personas hard on FE auth | Weak governance wow | App persona switcher + real UC grants still applied |
| Legal stage complexity | Scope creep | Fixed transition enum; no document generation beyond templates |
| ToS non-commercial | Disqualification risk | Hackathon framing only; no customer pilot claims |

---

## 9. Assumptions (remaining open questions — defaults applied)

Confirm only if you disagree; otherwise workers treat these as locked:

1. **LinkedIn / AI Runtime:** **CPU-only**; no GPU dependency.  
2. **CI host:** CLI `bundle deploy` primary; GitHub Actions optional if secrets exist.  
3. **Foundation models:** whichever `system.ai.*` chat model is enabled on this FE workspace; no external paid key.  
4. **Bank branding:** fictional **“Bharat Trust Bank (synthetic)”** — neutral blue/saffron-safe palette; no real bank marks.  
5. **Calendar:** **IST**; simplified Indian bank holiday flag (not full RBI master).  
6. **Workspace access:** workers use the **existing** FE workspace auth the user configures; profile name TBD at M0.  
7. **Persona UX:** App ships a **demo persona switcher** in addition to real UC groups, because FE may lack easy multi-login during judging.  
8. **Lakebase sync mechanism:** scheduled Job upsert from gold (not online tables / not CDC Connect).  
9. **App framework:** **AppKit** first; Streamlit only if AppKit blocked.  
10. **Paid upgrade path:** **out of scope** for this hackathon plan.

---

## 10. Explicit non-goals

- No real customer or bureau data.  
- No classic clusters, CDC Lakeflow Connect, online tables, GPU Model Serving.  
- No production regulatory capital / IRAC engine.  
- No commercial production on Free Edition.  
- No implementation until go-ahead beyond planning.

---

## 11. Suggested repo layout (later)

```text
collections-recovery-demo/
  databricks.yml
  README.md
  generators/
  pipelines/collections_medallion/
  metrics/
  dashboards/
  genie/
  notebooks/ml/
  notebooks/governance/
  agent/
  app/                 # AppKit
  lakebase/            # sync SQL + schema
  resources/jobs/
  evals/
  docs/
  demo/                # 5–10 min script + warm-up checklist
```

---

## 12. Approval checkpoint

User decisions are folded in (§0.1). **Confirm assumptions in §9** (or silence = accept), then assign Milestone 0. Any move off Free Edition requires revisiting Lakebase/App/serving assumptions.
