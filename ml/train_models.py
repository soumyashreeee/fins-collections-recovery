# Databricks notebook source
# MAGIC %md
# MAGIC # M6 — Train propensity / roll-rate / early-warning (CPU)
# MAGIC MLflow tracking → UC registry (`demo_collections_recovery.ml.*`) with `@prod` aliases.
# MAGIC Free Edition: serverless CPU only; small XGBoost / sklearn; no GPU serving.

# COMMAND ----------

import json
import warnings

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow.models import infer_signature
from mlflow.tracking import MlflowClient
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    classification_report,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

warnings.filterwarnings("ignore")

CATALOG = "demo_collections_recovery"
SCHEMA_ML = "ml"
EXPERIMENT_PATH = "/Users/soumyashree.patra@gmail.com/collections-recovery-demo/m6_mlflow"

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

# COMMAND ----------

mlflow.set_registry_uri("databricks-uc")
mlflow.set_experiment(EXPERIMENT_PATH)


def make_estimator(scale_pos_weight: float = 1.0):
    """Prefer XGBoost; fall back to HistGradientBoosting on CPU."""
    try:
        from xgboost import XGBClassifier

        return (
            "xgboost",
            XGBClassifier(
                n_estimators=120,
                max_depth=5,
                learning_rate=0.08,
                subsample=0.9,
                colsample_bytree=0.9,
                reg_lambda=1.0,
                objective="binary:logistic",
                eval_metric="auc",
                n_jobs=4,
                random_state=42,
                scale_pos_weight=scale_pos_weight,
            ),
        )
    except Exception:
        from sklearn.ensemble import HistGradientBoostingClassifier

        return (
            "sklearn_hgb",
            HistGradientBoostingClassifier(
                max_depth=6,
                learning_rate=0.08,
                max_iter=120,
                random_state=42,
            ),
        )


def build_pipeline(clf):
    pre = ColumnTransformer(
        transformers=[
            (
                "num",
                SimpleImputer(strategy="median"),
                FEATURE_COLS_NUM,
            ),
            (
                "cat",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "ohe",
                            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                        ),
                    ]
                ),
                FEATURE_COLS_CAT,
            ),
        ]
    )
    return Pipeline([("pre", pre), ("clf", clf)])


def load_pdf(table: str, label_col: str, max_rows: int = 120_000) -> pd.DataFrame:
    df = spark.table(table)
    n = df.count()
    if n > max_rows:
        # Stratified-ish sample via Spark fraction
        frac = min(1.0, max_rows / float(n))
        df = df.sample(False, frac, seed=42)
    pdf = df.toPandas()
    # Ensure numeric label
    pdf[label_col] = pdf[label_col].astype(int)
    return pdf


def train_one(name: str, table: str, label_col: str) -> dict:
    pdf = load_pdf(table, label_col)
    use_cols = [c for c in ALL_FEATURES if c in pdf.columns]
    X = pdf[use_cols]
    y = pdf[label_col]
    pos = int(y.sum())
    neg = int(len(y) - pos)
    if pos == 0 or neg == 0:
        raise RuntimeError(f"{name}: degenerate label (pos={pos}, neg={neg})")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    scale = neg / max(pos, 1)
    framework, base_clf = make_estimator(scale_pos_weight=scale)
    pipe = build_pipeline(base_clf)
    model_uri_name = f"{CATALOG}.{SCHEMA_ML}.{name}"

    with mlflow.start_run(run_name=name) as run:
        mlflow.set_tags(
            {
                "milestone": "m6",
                "model_name": name,
                "framework": framework,
                "catalog": CATALOG,
            }
        )
        mlflow.log_param("n_rows", int(len(pdf)))
        mlflow.log_param("n_train", int(len(X_train)))
        mlflow.log_param("n_test", int(len(X_test)))
        mlflow.log_param("pos_rate", float(y.mean()))
        mlflow.log_param("framework", framework)

        pipe.fit(X_train, y_train)
        proba = pipe.predict_proba(X_test)[:, 1]
        pred = (proba >= 0.5).astype(int)
        auc = float(roc_auc_score(y_test, proba))
        ap = float(average_precision_score(y_test, proba))
        brier = float(brier_score_loss(y_test, proba))
        mlflow.log_metric("auc", auc)
        mlflow.log_metric("average_precision", ap)
        mlflow.log_metric("brier_score", brier)
        mlflow.log_metric("pos_rate_test", float(y_test.mean()))
        # Simple calibration bins (believable, not perfect)
        try:
            bins = np.linspace(0, 1, 6)
            cal = []
            for i in range(len(bins) - 1):
                mask = (proba >= bins[i]) & (proba < bins[i + 1])
                if mask.sum() >= 20:
                    cal.append(
                        {
                            "bin_lo": float(bins[i]),
                            "bin_hi": float(bins[i + 1]),
                            "mean_pred": float(proba[mask].mean()),
                            "frac_pos": float(y_test.values[mask].mean()),
                            "n": int(mask.sum()),
                        }
                    )
            mlflow.log_dict(cal, "calibration_bins.json")
        except Exception as ex:
            mlflow.log_param("calibration_error", str(ex)[:120])

        report = classification_report(y_test, pred, output_dict=True)
        mlflow.log_dict(report, "classification_report.json")

        # Explainability: permutation-free importances when available
        try:
            clf = pipe.named_steps["clf"]
            pre = pipe.named_steps["pre"]
            cat_names = list(
                pre.named_transformers_["cat"]
                .named_steps["ohe"]
                .get_feature_names_out(FEATURE_COLS_CAT)
            )
            feat_names = FEATURE_COLS_NUM + cat_names
            if hasattr(clf, "feature_importances_"):
                imps = clf.feature_importances_
            elif hasattr(clf, "coef_"):
                imps = np.abs(clf.coef_).ravel()
            else:
                imps = None
            if imps is not None and len(imps) == len(feat_names):
                imp_df = (
                    pd.DataFrame({"feature": feat_names, "importance": imps})
                    .sort_values("importance", ascending=False)
                    .head(30)
                )
                mlflow.log_dict(imp_df.to_dict(orient="records"), "feature_importance_top30.json")
        except Exception as ex:
            mlflow.log_param("explainability_error", str(ex)[:200])

        signature = infer_signature(X_train.head(50), pipe.predict_proba(X_train.head(50))[:, 1])
        # sklearn flavor works for Pipeline wrapping xgboost too
        info = mlflow.sklearn.log_model(
            sk_model=pipe,
            artifact_path="model",
            signature=signature,
            input_example=X_train.head(5),
            registered_model_name=model_uri_name,
        )
        client = MlflowClient(registry_uri="databricks-uc")
        versions = client.search_model_versions(f"name='{model_uri_name}'")
        version = max(int(v.version) for v in versions)
        client.set_registered_model_alias(model_uri_name, "prod", version)
        client.set_registered_model_alias(model_uri_name, "challenger", version)
        try:
            client.update_registered_model(
                name=model_uri_name,
                description=f"Collections {name} CPU model (M6). AUC={auc:.4f}, AP={ap:.4f}",
            )
        except Exception:
            pass

        return {
            "name": name,
            "framework": framework,
            "run_id": run.info.run_id,
            "version": version,
            "auc": auc,
            "average_precision": ap,
            "brier_score": brier,
            "n_rows": int(len(pdf)),
            "pos_rate": float(y.mean()),
            "model_uri": f"models:/{model_uri_name}@prod",
        }


# COMMAND ----------

results = []
results.append(
    train_one(
        "propensity_to_pay",
        f"{CATALOG}.ml.training_propensity",
        "label_ptp_kept",
    )
)
results.append(
    train_one(
        "roll_rate",
        f"{CATALOG}.ml.training_roll_rate",
        "label_roll_rate",
    )
)
results.append(
    train_one(
        "early_warning",
        f"{CATALOG}.ml.training_early_warning",
        "label_early_warning",
    )
)

# Persist metrics table for Model Lab / AI/BI tiles
from pyspark.sql import functions as F

metrics_rows = [
    (
        r["name"],
        r["version"],
        r["framework"],
        r["auc"],
        r["average_precision"],
        r.get("brier_score"),
        r["n_rows"],
        r["pos_rate"],
        r["run_id"],
        r["model_uri"],
    )
    for r in results
]
metrics_df = spark.createDataFrame(
    metrics_rows,
    schema="""
        model_name string,
        model_version int,
        framework string,
        auc double,
        average_precision double,
        brier_score double,
        n_rows int,
        pos_rate double,
        run_id string,
        model_uri string
    """,
).withColumn("trained_at", F.current_timestamp())

(
    metrics_df.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.ml.model_metrics")
)

dbutils.notebook.exit(json.dumps({"status": "ok", "models": results}))
