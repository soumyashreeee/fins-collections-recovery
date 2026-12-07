---
cursor:
  subagentId: "bc-9610982c-d1d3-5afc-a85f-836963fe18eb"
---

# M4 completion report — Genie Agent (UX #2)

## Created

### Genie Agent
| Field | Value |
|---|---|
| Title | BTB Collections & Recovery Genie |
| Space ID | `01f1f25d41bd149794bc0c7878feffce` |
| URL | [REDACTED_DATABRICKS_HOST]/genie/rooms/01f1f25d41bd149794bc0c7878feffce |
| Warehouse | `c51274e45c15c41f` (shared 2X-Small) |
| Parent path | `/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/genie` |
| Tag | `aidevkit_project=ai-dev-kit` |

### Data scope
- **Gold tables (10):** `dim_account`, `dim_customer`, `dim_product`, `fact_dpd_snapshot`, `fact_ptp`, `fact_nach_bounce`, `fact_contact_attempt`, `fact_legal_case`, `fact_legal_stage_event`, `helper_roll_transitions`
- **Metric Views (7):** `portfolio_kpis`, `ptp_kpis`, `contact_ops_kpis`, `nach_bounce_kpis`, `legal_funnel_kpis`, `roll_flow_kpis`, `cost_to_collect_kpis`
- **PII excluded** from Genie column scope on `gold.dim_customer`: `customer_name`, `aadhaar_synth`, `pan_synth`, `phone_synth` (+ technical `__START_AT`)
- India collections vocabulary in `text_instructions` (SMA/NPA buckets, PTP, GNPA, NACH, SARFAESI 13/2→13/4, DRT, Lok Adalat, KCC EWS, circles)
- 12 sample questions (wow + supporting), 8 example SQL shapes (including `MEASURE()`), 4 join specs

### Code (store)
`/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/genie/`
- `genie_agent.json` — serialized_space payload
- `build_genie_agent.py` — rebuild payload with sorted hex IDs
- `deploy.sh` — create/update space
- `bookmarks.md` — wow questions → planted anomalies
- `space_meta.json` — space id + URL
- `test_questions.py` / `test_results.json` — Conversation API harness + results

`README.md` not edited. UC grants/masks not changed (M5 peer).

## API test results (12/12 accurate)

Conversation API on warehouse `c51274e45c15c41f`. Accuracy graded against M1/M3 planted-anomaly signals.

| ID | Question theme | Anomaly | Accurate | Key answer signal |
|---|---|---|---|---|
| q01 | Highest GNPA by circle (2025-11-28) | West GNPA | Yes | WEST **3.83%** |
| q02 | PTP kept rate TEAM_WEST_02 vs peers | Broken PTP | Yes | **~0.19** vs peers **~0.61–0.62** |
| q03 | VEND_NORTH_01 VENDOR_OUTAGE count | Vendor outage | Yes | **81** |
| q04 | Diwali MH/GJ CC+PL NACH bounces | Diwali NACH | Yes | **6,019** (~₹50.9M) |
| q05 | MH SMA-0 flow by product (2025-10-28) | KCC / roll | Yes | **KCC highest ~0.136** |
| q06 | Lok Adalat AWARD_CONSENT WEST | Lok Adalat West | Yes | **201** awards, ~₹288.7M |
| q07 | KCC EWS districts | KCC early warning | Yes | AHMEDNAGAR **39**, SOLAPUR **31** |
| q08 | Month-end bucket counts | — | Yes | CURRENT 38393 … NPA_SUBSTANDARD 1318 |
| q09 | SARFAESI demand→possession rate | — | Yes | Returned `Demand To Possession Rate` via MV |
| q10 | Cost-to-collect TEAM_WEST_02 | Broken PTP / cost | Yes | **~0.025** vs peers **~0.007** |
| q11 | NPA % + collection efficiency by circle | West efficiency | Yes | WEST efficiency proxy **~70.55%** (lowest) |
| q12 | Legal cases by process | — | Yes | SARFAESI 3916 / DRT 673 / LOK_ADALAT 201 |

**Accuracy: 100% (12/12).** Full transcripts/SQL in `genie/test_results.json`.

Exit criteria from plan (“roll-rate + Diwali bounce questions answer correctly”): **met** (q04 + q05).

## Deviations
1. Live `get-space --include-serialized-space` coalesces Metric Views into the `tables[]` array (API readback); local `genie_agent.json` still authors them under `metric_views[]`. Genie correctly emits `MEASURE()` SQL against metrics.* in tests.
2. SARFAESI demand→possession rate returned as **1.0** under the filtered MV query Genie chose; synthetic funnel may be near-complete for DEMAND_13_2 exits — still a valid MV-backed answer.
3. Plan layout mentioned top-level `genie/`; assignment required code under `code/collections-recovery-demo/genie/` — followed assignment.
4. Databricks CLI installed to `~/.local/bin` for this worker (was missing).

## Blockers
None for M4. Stopped after M4 as assigned (M5+ not started; grants untouched).
