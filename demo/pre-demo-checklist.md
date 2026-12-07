# Pre-demo checklist (hackathon)

**Catalog:** `demo_collections_recovery`  
**Warehouse:** `c51274e45c15c41f`  
**Lakebase:** `demo-collections-lb`  
**App:** `collections-workbench` → https://collections-workbench-1788071229250230.aws.databricksapps.com  
**Workspace:** [REDACTED_DATABRICKS_HOST]

## T−24h (day before)

- [ ] Confirm fair-use quota headroom (no long train/score runs mid-day of demo).
- [ ] Optional dry-run of `collections-e2e-demo-refresh` **or** just `collections-lakebase-sync` if data already fresh.
- [ ] Confirm model metrics still live: propensity AUC ~0.771, roll ~0.885, EWS ~0.920.
- [ ] Bookmark tabs: CRO / Ops / Legal / Model dashboards + Genie room + App.

## T−10 min (warm-up)

1. [ ] **Wake Lakebase** — open project / `SELECT 1` / App **Warm**.
2. [ ] **Restart App** if 24h auto-stop — `databricks apps start collections-workbench` (see `app/demo/app-restart-24h-runbook.md`).
3. [ ] **Warm warehouse** `c51274e45c15c41f` — `SELECT 1`.
4. [ ] **Smoke App** — open URL; chip shows `Serving: Lakebase` (or proceed with Delta banner).
5. [ ] **Smoke AI/BI** — open CRO published dashboard; WEST GNPA ~2.88%.
6. [ ] **Smoke Genie** — ask “Which circle has the highest GNPA…?” → WEST.
7. [ ] Confirm alerts exist (paused by default): vendor outage + Diwali NACH (unpause only if you want live fire during demo).

## Quota guardrails

- 1× SQL warehouse 2X-Small shared (BI + Genie + App).
- ≤4 concurrent Job tasks; prefer sequential `collections-e2e-demo-refresh`.
- One active SDP pipeline; ≤3 Apps; one Lakebase.
- No classic clusters / online tables / GPU serving.

## Backup path (App / Lakebase cold)

Stretch AI/BI + Genie to ~7 minutes; show copilot via notebook eval evidence if App unavailable.
