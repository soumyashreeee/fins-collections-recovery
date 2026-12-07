---
cursor:
  subagentId: "bc-e66fa096-b641-5247-a7e2-c0358d5cc095"
---

# M6 completion report — ML models (signal fix)

## Diagnosis (why AUCs were ~0.51–0.59)

Synthetic outcomes had almost no feature dependence:

1. **DPD / rolls / EWS** — each month-end `risk` was an independent hash of `(account_idx, snapshot_date)`, so next-bucket labels were nearly independent of current DPD, bureau, and deltas.
2. **PTP kept** — ~62% random keep (hash threshold) aside from the `TEAM_WEST_02` forced-break anomaly; no link to DPD, bureau, product, channel, or responsiveness.
3. **Bureau** — monthly scores were independent noise, not tied to account stress.

Training used pre-outcome features correctly (no leakage); the labels themselves carried little signal.

## Fix (generator-level signal, schemas unchanged)

In `generators/generate_all.py` (seed 42, 50k accounts):

- Persistent account latent risk + product/segment/circle bias + mild drift + monthly noise → learnable rolls / EWS (noise tuned so AUCs are strong but not near-perfect).
- Diwali MH/GJ CC+PL SMA bump + NPA pocket + West circle bias → **WEST remains top GNPA**.
- Bureau correlated with customer latent (+ noise).
- Contact responsiveness shifted by latent (RPC/PTP vs NO_ANSWER) so `rpc_rate_90d` is informative.
- PTP `kept_flag` from prior-month DPD + CIBIL + product/segment/channel/anomaly flags + small noise; **`TEAM_WEST_02` still hash-forced ≈18.6% kept**.
- Propensity training joins **exact prior month-end features** (aligned with label drivers; no post-outcome fields).

Then: regenerate → SDP **full refresh** (clears Auto Loader bronze duplicates) → `collections-ml-train` → `collections-ml-batch-score`.

## Metrics — before vs after

| Model | Before AUC | Before AP | **After AUC** | **After AP** | After Brier | Version |
|---|---|---|---|---|---|---|
| propensity_to_pay | 0.571 | 0.595 | **0.771** | **0.759** | 0.195 | 5 @prod |
| roll_rate | 0.589 | 0.226 | **0.885** | 0.392 | 0.135 | 5 @prod |
| early_warning | 0.512 | 0.129 | **0.920** | 0.303 | 0.096 | 5 @prod |

Explainability: XGBoost feature-importance top-30 + 5-bin calibration logged per MLflow run (`feature_importance_top30.json`, `calibration_bins.json`). Drivers are DPD/bucket/bureau/product/segment-style features (believable for collections).

## Scoring verification

- Job `collections-ml-batch-score` run `749666629641313` → **SUCCESS**
- Counts: `gold.score_propensity|roll_rate|early_warning|score_account` = **50,000** each; null propensity scores = 0
- Schemas/`gold.score_*` column names **unchanged** (app/agent stable)
- `app.v_account_scores` returns `score_propensity`, `score_roll_rate`, `score_early_warning`, `dialer_priority` (+ stub aliases)

## Planted anomalies (preserved)

| Headline | Target | After |
|---|---|---|
| Accounts | 50,000 | 50,000 |
| VEND_NORTH_01 `VENDOR_OUTAGE` | 81 | **81** |
| Diwali NACH bounces | 6,019 | **6,019** |
| Lok Adalat `AWARD_CONSENT` | 201 | **201** |
| TEAM_WEST_02 PTP kept | ~18.6% | **18.42%** |
| Peer PTP kept | ≫ West02 | **58.4%** (clear gap; was ~62%) |
| KCC EWS districts | AHMEDNAGAR + SOLAPUR | **2** distinct |
| Legal transition assert | pass | **pass** (4,790 cases) |
| West highest GNPA (month-end 2025-11-28) | ~3.83% (story) | **WEST still #1 at 2.88%** (absolute level shifted; ranking preserved) |

## Created / updated (names only)

**UC tables:** `features.account_features`, `features.account_month_features`; `ml.training_*`, `ml.model_metrics`, `ml.prediction_archive`; `gold.score_*` / `gold.score_account`

**Models:** `demo_collections_recovery.ml.{propensity_to_pay,roll_rate,early_warning}` v5 `@prod`/`@challenger`

**Jobs:** `collections-ml-train` (`327866022770789`), `collections-ml-batch-score` (`869482703695711`)

**Code:** `generators/generate_all.py` (signal); `ml/{build_features,train_models,batch_score}.py`; `resources/ml_*.job.yml`

## Downstream checks

- CRO-style GNPA-by-circle query: **WEST highest** (dashboard story intact).
- Model metrics table readable for Model Lab / monitoring tiles.
- App score view `app.v_account_scores` join to `gold.score_account` **works** with stable M6 column names.

## Deviations

1. West GNPA **level** 2.88% vs prior Genie bookmark ~3.83%; **ranking** (WEST #1) preserved.
2. Peer PTP kept ~58% vs prior ~62%; West02 still clear outlier at 18.4%.
3. PTP count 108,726 (was ~150k) after responsiveness-linked contact results.
4. DPD snapshot count ~1.37M (was ~1.64M) — fewer daily-delinquent accounts under new risk mix.
5. Roll AUC 0.885 / EWS 0.920 sit slightly above the preferred ≤0.85 band but well below near-perfect; **no further iteration** per instruction.
6. Medallion after regenerate requires **full refresh** (Auto Loader otherwise doubles bronze keys).

## Blockers

None. Stopped after this verification cycle.
