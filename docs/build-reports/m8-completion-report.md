---
cursor:
  subagentId: "bc-417bf823-2458-5885-9c91-b3f0f319c29d"
---

# M8 completion report — App workbench + copilot on Lakebase

## Done

Shipped Milestone 8 UX surface #3: **Collections Workbench + EN/HI/TA Copilot** backed by **Lakebase** (with Delta fallback), deployed as a Databricks App on Free Edition.

**App URL:** https://collections-workbench-1788071229250230.aws.databricksapps.com  
**App name:** `collections-workbench` · status **RUNNING**  
**Workspace:** [REDACTED_DATABRICKS_HOST]  
**Catalog:** `demo_collections_recovery`

SSO required to open the hosted App (PAT cannot call Apps APIs). Local E2E against the same code/data path verified Lakebase serving, personas, PTP/legal actions, Tamil copilot, and after-hours guardrail.

## Created

### Code (`/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/app/`)

| Path | Purpose |
|---|---|
| `main.py` | FastAPI app — health/warm, personas, worklist, account 360, KPIs, PTP, legal advance, actions, **M7 copilot** |
| `app.yaml` | Databricks Apps runtime + warehouse / Lakebase / FM endpoint resources |
| `requirements.txt` | FastAPI, psycopg2, SDK, SQL connector, openai, mlflow |
| `backend/` | Lakebase client, Delta client, circuit-breaker data service, persona/legal config |
| `lakebase/schema.sql` | `collections_serving.lb_*` tables |
| `lakebase/sync.py` | Idempotent gold→Lakebase upsert Job script |
| `static/` | Polished SPA (manager pulse, workbench, legal board, copilot) |
| `demo/app-restart-24h-runbook.md` | 24h App restart + Lakebase warm-up |
| `agent/` | Vendored M7 agent (SP-aware auth for Apps) |
| `evidence/` | Sync + E2E smoke JSON |

Also: `resources/lakebase_sync.job.yml`; Job **`collections-lakebase-sync`** id `348861126681930`.  
Updated `demo/warmup-quota-runbook.md` with App name pointers. **Did not edit `README.md`.**

### Lakebase serving (project `demo-collections-lb`)

Synced snapshot counts:

| Table | Rows |
|---|---|
| `collections_serving.lb_agent_queue` | 5,000 |
| `collections_serving.lb_case_snapshot` | 8,000 |
| `collections_serving.lb_open_ptp` | 15,000 |
| `collections_serving.lb_legal_timeline` | 12,117 |

Plus `lb_actions`, `lb_sync_meta`. Sync is **Job upsert** (not online tables / not CDC Connect).

### App features (demo)

1. **Persona switcher** — agent / manager / compliance / executive; updates `governance_demo.demo_persona_map`; row filter for agent circles; compliance unmasked PII via `app.v_customer_pii`.
2. **Prioritized worklist** — dialer priority / propensity / NBA.
3. **Account 360** — scores, masked PII, open PTPs, action log.
4. **Legal stage board** — SARFAESI/DRT/Lok Adalat stages + allowed transitions only; advance logs to Lakebase + `gold.action_log`.
5. **Manager KPIs** — worklist/SMA/NPA, propensity, PTP, language mix, legal process counts.
6. **Copilot EN/HI/TA** — calls `run_collections_copilot` (M7); after-hours → `guardrail_block`.
7. **Cold-start mitigation** — boot warm thread, Warm button, loading skeletons, **Delta fallback banner** when Lakebase ping fails/slow.
8. **24h restart runbook** — `app/demo/app-restart-24h-runbook.md`.

## Evidence

Screenshots: `/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/media/app/`

- `01-manager-pulse.png` — Lakebase KPIs
- `02-case-workbench.png` / `03-account-360-tamil.png` — TN Tamil case, masked PII
- `04-persona-compliance-pii.png` — compliance unmasked contrast
- `05-legal-stage-board.png` — SARFAESI board + timeline
- `06-copilot-tamil.png` — Tamil NBA via M7
- `07-copilot-guardrail.png` — 22:30 IST block
- `08-manager-kpis-final.png`

Local E2E (same backend):

- Serving chip: **Lakebase**
- Manager phone `XXXXXX1262` vs compliance `7773011262` / full Aadhaar
- PTP `PTP-APP-4b563c65e8` → Lakebase + Delta
- Legal `DEMAND_13_2 → POSSESSION_13_4` on `ACC-0003281`
- Copilot Tamil NBA + after-hours block (`I cannot place a collection call after 19:00 IST`)

Deploy: workspace `/Workspace/Users/soumyashree.patra@gmail.com/apps/collections-workbench` · deployment succeeded · app **RUNNING**.

## Deviations

1. **AppKit scaffolded successfully** (probe), but **M7 agent is Python in-process** (`run_collections_copilot` + mlflow/SQL/FM). AppKit server is Node-only, so delivery used **FastAPI + polished SPA** per `databricks-apps-python` (AppKit-first blocked by M7 callable requirement). UX surfaces match the plan.
2. Lakebase sync covers top priority subsets (5k/8k/15k/12k) for FE quota/latency — not full 50k case denormalization; Delta fallback covers misses.
3. Legal stage advance validates + updates Lakebase snapshot / action log (same posture as M7 — does not mutate gold legal SCD).
4. Hosted App access is **workspace SSO** (expected); PAT returns 401 on Apps URL.
5. `databricks apps logs` unavailable with PAT auth.

## Concurrent-work safety

- Stable names only (`app.v_*`, `gold.score_*`, `gold.action_log`, Lakebase `collections_serving.*`).
- No README edits; no edits to dashboards/Genie/ML train jobs.
- Additive grants to App SP; Lakebase schema grants to App SP role.

## Blockers

None for M8. Stopped after M8 as assigned.

## Pre-demo note

T−10: warm Lakebase → ensure App started (24h auto-stop) → Warm in UI → confirm green **Serving: Lakebase** chip (or proceed with Delta banner).
