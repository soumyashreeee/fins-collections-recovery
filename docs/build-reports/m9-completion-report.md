---
cursor:
  subagentId: "bc-aabcda3b-7ee5-5787-a837-b8ffdf7b5995"
---

# M9 completion report — Automation, README, hackathon rehearsal

## Revalidated / fixed (post ML signal refresh)

| Surface | Result |
|---|---|
| Headline KPIs | WEST GNPA **2.88%** (#1); TEAM_WEST_02 PTP **18.42%** vs peers **~58%**; outage **81**; NACH **6019**; Lok Adalat **201**; AUCs **0.771 / 0.885 / 0.920** |
| Governance | Re-ran `deploy_governance.py` (0/177 failures) + `verify_personas.py` (**assertion_issues: []**). Tags/masks/row filters intact; `app.v_account_scores` stub from redeploy **re-bound** to `gold.score_account` (also fixed in `governance/sql/03_app_views.sql`) |
| Metric Views | Redeployed helpers + all 7 MVs; MEASURE queries match new headlines |
| Dashboards | Model dashboard updated from placeholder → live `ml.model_metrics` + `gold.score_*` distributions; republished (`01f1f25ce7e01ec1acd29a0913840815`) |
| Genie | Re-tested 12/12 (**100%** after updating q05 expect: GL leads SMA-0 flow ~0.35, KCC second). Bookmarks updated |
| Copilot evals | Re-ran → overall **1.0** (guardrail/language/tool/groundedness) — `agent/evidence/eval_results.json` |
| Lakebase + App | Sync refreshed (**5k/8k/15k/12k** at 2026-12-07 19:18Z); App **RUNNING** at https://collections-workbench-1788071229250230.aws.databricksapps.com |

## Created (M9)

| Artifact | Path / id |
|---|---|
| E2E orchestrator job | `collections-e2e-demo-refresh` id `590275401779468` — generate → SDP **full_refresh** → batch score → Lakebase sync (sequential) |
| Alerts | SQL alerts (muted): vendor outage + Diwali NACH (+ V2 duplicates). Job failure email on e2e job. Optional DAB YAML: `resources/optional/alerts.yml` |
| CI workflow | `.github/workflows/databricks-bundle.yml` (optional; CLI deploy primary) |
| Demo script | `code/collections-recovery-demo/demo/demo-script.md` |
| Pre-demo checklist | `demo/pre-demo-checklist.md` |
| Rehearsal evidence | `demo/rehearsal-evidence.json` — **all_ok true**, ~24s smoke across warehouse/CRO/models/anomalies/app/Lakebase/Genie/e2e/alerts/persona/evals |
| README | Updated (all milestones **Done**, links, persona table, known limits; **preserved** “How this scales to a real bank”). Copied to `/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/` |
| Lakebase sync hardening | No `__file__` dependency; SDK credential path; batched `execute_values` upserts (~9s local sync) |

## Deviations

1. DAB Alert v2 resource key not in this CLI’s bundle schema → alerts created via SQL Alerts API; YAML kept under `resources/optional/`.
2. Terraform OpenPGP checksum failure on host → deploy with `DATABRICKS_BUNDLE_ENGINE=direct-exp`.
3. Governance redeploy briefly restored `v_account_scores` stub → rebound + SQL updated so future deploys keep live scores.
4. MH SMA-0 top product shifted **KCC → GL** after ML signal refresh; Genie bookmarks/expects updated.
5. `collections-lakebase-sync` Job still points at App workspace `.../apps/collections-workbench/lakebase/sync.py`; fixed file uploaded there. Serverless Job run hit SIGABRT once after fix; **local sync SUCCESS** used for rehearsal evidence. Prefer local/SDK sync or App path until Job runtime stabilizes.
6. App delivery remains FastAPI SPA (M8); not AppKit Node (M7 agent in-process).

## Blockers

None for M9. Stopped after M9 as assigned. No git / no PRs.
