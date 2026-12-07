# App 24h restart + Lakebase warm-up runbook (M8)

**App name:** `collections-workbench`  
**Lakebase project:** `demo-collections-lb`  
**Warehouse:** `c51274e45c15c41f` (Serverless Starter Warehouse)  
**Catalog:** `demo_collections_recovery`

Free Edition Apps **auto-stop after 24 hours**. Lakebase **scales to zero**. Warm before every judging slot.

## T−10 minutes (pre-demo)

1. **Wake Lakebase**
   - Open project `demo_collections_lb` / `demo-collections-lb`, or
   - Run: `databricks postgres generate-database-credential projects/demo-collections-lb/branches/production/endpoints/primary`
   - Connect and `SELECT 1;` / hit App **Warm** button.
2. **Restart App** (if stopped overnight)
   - Workspace → Compute → Apps → `collections-workbench` → **Start**
   - Or CLI: `databricks apps start collections-workbench`
3. **Warm SQL warehouse** `c51274e45c15c41f` — `SELECT 1`
4. **Smoke Lakebase serving**
   - In App: confirm chip shows `Serving: Lakebase`
   - Or SQL/PG: `SELECT COUNT(*) FROM collections_serving.lb_agent_queue;`
5. **If Lakebase still cold**
   - App auto-switches to **Delta fallback** with orange banner — demo continues on `app.v_*` views.
6. **Optional sync refresh**
   - Run job `collections-lakebase-sync` (idempotent upsert). If LB down, sync skips without failing the chain.

## During demo window

- Use in-app **Warm** every few minutes if idle, or reload Manager pulse.
- Persona switcher flips `governance_demo.demo_persona_map` for mask/row-filter wow.
- Copilot EN/HI/TA calls M7 `run_collections_copilot` (Foundation Model pay-per-token).

## After 24h auto-stop

1. Start the App again (step 2).
2. Warm Lakebase (step 1).
3. Confirm `/api/health` → `serving: lakebase` (or accept Delta banner).

## Quota reminders

- ≤3 Apps on Free Edition — keep only this demo App.
- 1 Lakebase project — no HA; Delta fallback is mandatory.
- Shared 2X-Small warehouse with AI/BI + Genie.
