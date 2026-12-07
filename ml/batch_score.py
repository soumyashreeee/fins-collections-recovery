# Databricks notebook source
# MAGIC %md
# MAGIC # M6 — Batch score → `gold.score_*`
# MAGIC Loads UC `@prod` models and writes propensity / roll-rate / early-warning scores
# MAGIC for downstream dashboards, Genie, agent, and App.

# COMMAND ----------

import json
from datetime import datetime, timezone

import mlflow
import pandas as pd
from pyspark.sql import functions as F

CATALOG = "demo_collections_recovery"
FEATURE_TABLE = f"{CATALOG}.features.account_features"

FEATURE_COLS_NUM = [
    "secured_flag",
    "sanctioned_amount",
    "days_since_disbursement",
    "kcc_ew_flag",
    "anom_diwali_bounce",
    "anom_vendor_north",
    "anom_broken_ptp_field",
    "current_dpd",
    "bucket_ord",
    "dpd_delta_1m",
    "os_principal",
    "os_interest",
    "npa_flag",
    "cibil_like_score",
    "enquiries_3m",
    "overdue_tradelines",
    "bureau_score_delta_1m",
    "contacts_30d",
    "contacts_90d",
    "rpc_rate_90d",
    "ptp_count_180d",
    "ptp_kept_rate_180d",
    "last_ptp_kept",
    "bounce_count_90d",
    "bounce_amount_90d",
]
FEATURE_COLS_CAT = ["product_code", "circle", "segment", "language_pref"]
ALL_FEATURES = FEATURE_COLS_NUM + FEATURE_COLS_CAT

MODELS = {
    "propensity": f"{CATALOG}.ml.propensity_to_pay",
    "roll_rate": f"{CATALOG}.ml.roll_rate",
    "early_warning": f"{CATALOG}.ml.early_warning",
}

mlflow.set_registry_uri("databricks-uc")

# COMMAND ----------

feat_sdf = spark.table(FEATURE_TABLE)
feat_pdf = feat_sdf.toPandas()
X = feat_pdf[ALL_FEATURES].copy()
scored_at = datetime.now(timezone.utc).isoformat()

loaded = {}
for key, model_name in MODELS.items():
    uri = f"models:/{model_name}@prod"
    loaded[key] = mlflow.pyfunc.load_model(uri)
    # pyfunc predict may return DF or series depending on signature
    raw = loaded[key].predict(X)
    if isinstance(raw, pd.DataFrame):
        # Prefer probability column if present
        if raw.shape[1] == 1:
            scores = raw.iloc[:, 0].astype(float)
        elif "1" in raw.columns:
            scores = raw["1"].astype(float)
        else:
            scores = raw.iloc[:, -1].astype(float)
    else:
        scores = pd.Series(raw).astype(float)
    # If model returns class labels only, try predict_proba via unwrapping
    if scores.nunique() <= 3 and set(scores.unique()).issubset({0, 1, 0.0, 1.0}):
        try:
            sk = mlflow.sklearn.load_model(uri)
            scores = pd.Series(sk.predict_proba(X)[:, 1])
        except Exception:
            pass
    feat_pdf[f"score_{key}"] = scores.values

# COMMAND ----------

out = feat_pdf[
    [
        "account_id",
        "customer_id",
        "product_code",
        "circle",
        "state_code",
        "segment",
        "current_bucket",
        "current_dpd",
        "feature_as_of",
        "score_propensity",
        "score_roll_rate",
        "score_early_warning",
    ]
].copy()
out["scored_at"] = scored_at
out["model_propensity_uri"] = f"models:/{MODELS['propensity']}@prod"
out["model_roll_rate_uri"] = f"models:/{MODELS['roll_rate']}@prod"
out["model_early_warning_uri"] = f"models:/{MODELS['early_warning']}@prod"

# Rank for dialer wow: high propensity among non-CURRENT first
out["dialer_priority"] = (
    (out["current_bucket"] != "CURRENT").astype(int) * 1000
    + (out["score_propensity"] * 100).round().astype(int)
)

sdf = spark.createDataFrame(out)

# Combined gold table for app/agent convenience
(
    sdf.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.gold.score_account")
)

# Per-model gold.score_* tables (plan exit criteria naming)
(
    sdf.select(
        "account_id",
        "customer_id",
        "product_code",
        "circle",
        "current_bucket",
        F.col("score_propensity").alias("score"),
        "feature_as_of",
        "scored_at",
        F.col("model_propensity_uri").alias("model_uri"),
        "dialer_priority",
    )
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.gold.score_propensity")
)

(
    sdf.select(
        "account_id",
        "customer_id",
        "product_code",
        "circle",
        "current_bucket",
        F.col("score_roll_rate").alias("score"),
        "feature_as_of",
        "scored_at",
        F.col("model_roll_rate_uri").alias("model_uri"),
    )
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.gold.score_roll_rate")
)

(
    sdf.select(
        "account_id",
        "customer_id",
        "product_code",
        "circle",
        "current_bucket",
        F.col("score_early_warning").alias("score"),
        "feature_as_of",
        "scored_at",
        F.col("model_early_warning_uri").alias("model_uri"),
    )
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.gold.score_early_warning")
)

# Archive copy in ml schema
(
    sdf.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.ml.prediction_archive")
)

# COMMAND ----------

counts = {
    "score_account": spark.table(f"{CATALOG}.gold.score_account").count(),
    "score_propensity": spark.table(f"{CATALOG}.gold.score_propensity").count(),
    "score_roll_rate": spark.table(f"{CATALOG}.gold.score_roll_rate").count(),
    "score_early_warning": spark.table(f"{CATALOG}.gold.score_early_warning").count(),
}
summary = {
    "status": "ok",
    "counts": counts,
    "score_means": {
        "propensity": float(out["score_propensity"].mean()),
        "roll_rate": float(out["score_roll_rate"].mean()),
        "early_warning": float(out["score_early_warning"].mean()),
    },
    "scored_at": scored_at,
}
dbutils.notebook.exit(json.dumps(summary))
