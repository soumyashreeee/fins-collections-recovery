# Warm-up & quota runbook (Free Edition)

**Workspace:** existing Free Edition · catalog `demo_collections_recovery`  
**Warehouse:** `Serverless Starter Warehouse` id `c51274e45c15c41f` (2X-Small, only WH)  
**Lakebase:** project id `demo-collections-lb` (display name `demo_collections_lb`)

## Pre-demo checklist (T−10 min)

1. **Start Lakebase** — open project `demo-collections-lb` / first `SELECT 1` to wake compute (scale-to-zero).
2. **Restart App** — `collections-workbench` (FE Apps auto-stop after 24h). See `app/demo/app-restart-24h-runbook.md`.
3. **Warm SQL warehouse** — start warehouse `c51274e45c15c41f`; run `SELECT 1`.
4. **Smoke synced case table** — `collections_serving.lb_case_snapshot` / App Warm button; if slow/fail → Delta fallback banner.
5. **Open AI/BI bookmark** (after M3) — CRO dashboard.

## Quota operating rules

- 1× SQL warehouse 2X-Small shared by BI / Genie / App analytics.
- ≤4 concurrent Job tasks (FE max 5).
- One active SDP pipeline only (M2).
- ≤3 Apps; one demo App.
- One Lakebase project; cold-start mitigation + Delta fallback required.
- No classic clusters, online tables, or GPU Model Serving.
- Fair-use compute: prefer triggered pipelines; 50k account cap.

## Personas (workspace groups)

| Group | Role |
|---|---|
| `grp_field_tele_agent` | Field / tele agent |
| `grp_collections_manager` | Collections manager |
| `grp_compliance_audit` | Compliance / audit (unmasked PII) |
| `grp_executive_analyst` | Executive / analyst |
| `grp_app_service` | App identity (not a live switch persona) |

Grants/masks/row filters: Milestone 5 (re-applied in M9 after ML data refresh).

## Headline numbers (post ML signal refresh)

| Signal | Value |
|---|---|
| WEST GNPA (2025-11-28) | ~2.88% (still #1) |
| TEAM_WEST_02 PTP kept | ~18.4% vs peers ~58% |
| VEND_NORTH_01 outages | 81 |
| Diwali NACH bounces | 6,019 |
| Lok Adalat WEST awards | 201 |
| Model AUC (propensity / roll / EWS) | 0.771 / 0.885 / 0.920 |

See also `demo/demo-script.md` and `demo/pre-demo-checklist.md`.
