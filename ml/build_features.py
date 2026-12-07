# Databricks notebook source
# MAGIC %md
# MAGIC # M6 — Offline feature tables
# MAGIC Builds `features.account_features` (scoring snapshot) and
# MAGIC `features.account_month_features` (month-end history for train labels).
# MAGIC Free Edition: Spark-only, no Feature Store online tables; cheap monthly rollups.

# COMMAND ----------

import json
from pyspark.sql import functions as F, Window

CATALOG = "demo_collections_recovery"
AS_OF = "2025-11-28"
BUCKET_ORD = {
    "CURRENT": 0,
    "SMA-0": 1,
    "SMA-1": 2,
    "SMA-2": 3,
    "NPA_SUBSTANDARD": 4,
    "NPA_DOUBTFUL": 5,
    "NPA_LOSS": 6,
}

spark.conf.set("spark.sql.shuffle.partitions", "8")
as_of_date = F.lit(AS_OF).cast("date")
bucket_map = F.create_map([F.lit(x) for kv in BUCKET_ORD.items() for x in kv])

# COMMAND ----------

accounts = spark.table(f"{CATALOG}.gold.dim_account").select(
    "account_id",
    "customer_id",
    "product_code",
    "sanctioned_amount",
    "disbursed_on",
    "secured_flag",
    "state_code",
    "circle",
    "language_pref",
    "segment",
    "kcc_ew_district",
    "anom_diwali_bounce_eligible",
    "anom_vendor_north",
    "anom_broken_ptp_field",
)

month_end = (
    spark.table(f"{CATALOG}.gold.fact_dpd_snapshot")
    .where(F.col("snapshot_grain") == "month_end")
    .where(F.col("snapshot_date") <= as_of_date)
)

w_prev = Window.partitionBy("account_id").orderBy("snapshot_date")
month_dpd = (
    month_end.withColumn("prev_dpd", F.lag("dpd").over(w_prev))
    .withColumn(
        "dpd_delta_1m",
        F.col("dpd") - F.coalesce(F.col("prev_dpd"), F.col("dpd")),
    )
    .withColumn("next_bucket", F.lead("bucket").over(w_prev))
)

# COMMAND ----------

# Bureau: already monthly
bureau = (
    spark.table(f"{CATALOG}.gold.fact_bureau_monthly")
    .select(
        "customer_id",
        F.col("bureau_month").alias("bureau_month"),
        "cibil_like_score",
        "enquiries_3m",
        "overdue_tradelines",
    )
    .withColumn(
        "bureau_month_end",
        F.last_day(F.col("bureau_month")),
    )
)
w_b = Window.partitionBy("customer_id").orderBy("bureau_month")
bureau = bureau.withColumn(
    "bureau_score_delta_1m",
    F.col("cibil_like_score")
    - F.coalesce(F.lag("cibil_like_score").over(w_b), F.col("cibil_like_score")),
)

# Monthly rollups (avoid range joins)
contact_m = (
    spark.table(f"{CATALOG}.gold.fact_contact_attempt")
    .withColumn("m", F.last_day(F.to_date("attempt_ts")))
    .groupBy("account_id", "m")
    .agg(
        F.count(F.lit(1)).alias("contacts_m"),
        F.sum(
            F.when(
                F.col("contact_result").isin("RPC", "PTP", "PROMISE_PARTIAL", "PAYMENT"),
                1,
            ).otherwise(0)
        ).alias("rpc_m"),
    )
)

ptp_m = (
    spark.table(f"{CATALOG}.gold.fact_ptp")
    .withColumn("m", F.last_day("ptp_date"))
    .groupBy("account_id", "m")
    .agg(
        F.count(F.lit(1)).alias("ptp_m"),
        F.sum(F.col("kept_flag").cast("int")).alias("ptp_kept_m"),
    )
)

bounce_m = (
    spark.table(f"{CATALOG}.gold.fact_nach_bounce")
    .withColumn("m", F.last_day("bounce_date"))
    .groupBy("account_id", "m")
    .agg(
        F.count(F.lit(1)).alias("bounce_m"),
        F.coalesce(F.sum("bounce_amount"), F.lit(0.0)).alias("bounce_amt_m"),
    )
)

ptp_last = (
    spark.table(f"{CATALOG}.gold.fact_ptp")
    .withColumn(
        "rn",
        F.row_number().over(
            Window.partitionBy("account_id").orderBy(F.col("ptp_date").desc())
        ),
    )
    .where(F.col("rn") == 1)
    .select(
        "account_id",
        F.col("ptp_date").alias("last_ptp_date"),
        F.col("kept_flag").cast("int").alias("last_ptp_kept_flag"),
    )
)

# COMMAND ----------

# Attach trailing 1m / 3m / 6m sums via self-join on month offsets (small distinct month set)
base = month_dpd.select(
    "account_id",
    F.col("snapshot_date").alias("feature_month"),
    "dpd",
    "bucket",
    "dpd_delta_1m",
    "os_principal",
    "os_interest",
    "npa_flag",
    "next_bucket",
).join(accounts, "account_id")

# Helper: sum metric over last N months including current feature_month
def trail_sum(monthly_df, value_cols, months_back, prefix):
    """Left-join trailing monthly facts so every account-month row is preserved."""
    m = monthly_df.withColumn(
        "month_idx",
        F.floor(F.months_between(F.col("m"), F.lit("2020-01-01"))).cast("int"),
    )
    b = base.select("account_id", "feature_month").withColumn(
        "feature_idx",
        F.floor(F.months_between(F.col("feature_month"), F.lit("2020-01-01"))).cast(
            "int"
        ),
    )
    j = (
        b.join(
            m,
            (b.account_id == m.account_id)
            & (F.col("month_idx") <= F.col("feature_idx"))
            & (F.col("month_idx") > F.col("feature_idx") - F.lit(months_back)),
            "left",
        )
        .groupBy(b.account_id, b.feature_month)
        .agg(
            *[
                F.coalesce(F.sum(c), F.lit(0)).alias(f"{prefix}_{c}")
                for c in value_cols
            ]
        )
    )
    return j

contact_30 = trail_sum(contact_m, ["contacts_m"], 1, "c30")
contact_90 = trail_sum(contact_m, ["contacts_m", "rpc_m"], 3, "c90")
ptp_180 = trail_sum(ptp_m, ["ptp_m", "ptp_kept_m"], 6, "p180")
bounce_90 = trail_sum(bounce_m, ["bounce_m", "bounce_amt_m"], 3, "b90")

# COMMAND ----------

month_features = (
    base.join(contact_30, ["account_id", "feature_month"], "left")
    .join(contact_90, ["account_id", "feature_month"], "left")
    .join(ptp_180, ["account_id", "feature_month"], "left")
    .join(bounce_90, ["account_id", "feature_month"], "left")
    .join(
        bureau,
        (base.customer_id == bureau.customer_id)
        & (F.col("feature_month") == F.col("bureau_month_end")),
        "left",
    )
    .join(ptp_last, "account_id", "left")
    .select(
        base.account_id,
        base.customer_id,
        F.col("feature_month"),
        base.product_code,
        base.circle,
        base.state_code,
        base.segment,
        base.language_pref,
        base.secured_flag.cast("int").alias("secured_flag"),
        base.sanctioned_amount,
        F.datediff(F.col("feature_month"), base.disbursed_on).alias(
            "days_since_disbursement"
        ),
        F.when(base.kcc_ew_district.isNotNull(), F.lit(1))
        .otherwise(F.lit(0))
        .alias("kcc_ew_flag"),
        base.anom_diwali_bounce_eligible.cast("int").alias("anom_diwali_bounce"),
        base.anom_vendor_north.cast("int").alias("anom_vendor_north"),
        base.anom_broken_ptp_field.cast("int").alias("anom_broken_ptp_field"),
        F.col("dpd").alias("current_dpd"),
        F.col("bucket").alias("current_bucket"),
        bucket_map[F.col("bucket")].alias("bucket_ord"),
        F.coalesce(F.col("dpd_delta_1m"), F.lit(0)).alias("dpd_delta_1m"),
        F.col("os_principal"),
        F.col("os_interest"),
        F.col("npa_flag").cast("int").alias("npa_flag"),
        F.coalesce(F.col("cibil_like_score"), F.lit(650)).alias("cibil_like_score"),
        F.coalesce(F.col("enquiries_3m"), F.lit(0)).alias("enquiries_3m"),
        F.coalesce(F.col("overdue_tradelines"), F.lit(0)).alias("overdue_tradelines"),
        F.coalesce(F.col("bureau_score_delta_1m"), F.lit(0)).alias(
            "bureau_score_delta_1m"
        ),
        F.coalesce(F.col("c30_contacts_m"), F.lit(0)).alias("contacts_30d"),
        F.coalesce(F.col("c90_contacts_m"), F.lit(0)).alias("contacts_90d"),
        (
            F.when(
                F.coalesce(F.col("c90_contacts_m"), F.lit(0)) > 0,
                F.coalesce(F.col("c90_rpc_m"), F.lit(0))
                / F.col("c90_contacts_m"),
            ).otherwise(F.lit(0.0))
        ).alias("rpc_rate_90d"),
        F.coalesce(F.col("p180_ptp_m"), F.lit(0)).alias("ptp_count_180d"),
        (
            F.when(
                F.coalesce(F.col("p180_ptp_m"), F.lit(0)) > 0,
                F.coalesce(F.col("p180_ptp_kept_m"), F.lit(0))
                / F.col("p180_ptp_m"),
            ).otherwise(F.lit(0.0))
        ).alias("ptp_kept_rate_180d"),
        F.when(
            (F.col("last_ptp_date").isNotNull())
            & (F.col("last_ptp_date") <= F.col("feature_month")),
            F.col("last_ptp_kept_flag"),
        )
        .otherwise(F.lit(0))
        .alias("last_ptp_kept"),
        F.coalesce(F.col("b90_bounce_m"), F.lit(0)).alias("bounce_count_90d"),
        F.coalesce(F.col("b90_bounce_amt_m"), F.lit(0.0)).alias("bounce_amount_90d"),
        F.col("next_bucket"),
        bucket_map[F.col("next_bucket")].alias("next_bucket_ord"),
    )
    .withColumn(
        "label_roll_rate",
        F.when(F.col("next_bucket_ord").isNull(), F.lit(None).cast("int")).otherwise(
            (F.col("next_bucket_ord") > F.col("bucket_ord")).cast("int")
        ),
    )
    .withColumn(
        "label_early_warning",
        F.when(F.col("next_bucket_ord").isNull(), F.lit(None).cast("int"))
        .when((F.col("bucket_ord") <= 1) & (F.col("next_bucket_ord") >= 2), F.lit(1))
        .when(F.col("bucket_ord") <= 1, F.lit(0))
        .otherwise(F.lit(None).cast("int")),
    )
)

(
    month_features.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.features.account_month_features")
)

# COMMAND ----------

latest = (
    spark.table(f"{CATALOG}.features.account_month_features")
    .where(F.col("feature_month") <= as_of_date)
    .withColumn(
        "rn",
        F.row_number().over(
            Window.partitionBy("account_id").orderBy(F.col("feature_month").desc())
        ),
    )
    .where(F.col("rn") == 1)
    .drop("rn", "next_bucket", "next_bucket_ord", "label_roll_rate", "label_early_warning")
    .withColumn("feature_as_of", as_of_date)
)

(
    latest.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.features.account_features")
)

# COMMAND ----------

ptp = spark.table(f"{CATALOG}.gold.fact_ptp").select(
    "ptp_id",
    "account_id",
    "ptp_date",
    "ptp_amount",
    "kept_flag",
)
feat = spark.table(f"{CATALOG}.features.account_month_features")
# Exact prior calendar month-end — matches generator keep_score inputs (no leakage)
ptp_train = (
    ptp.withColumn(
        "feat_month",
        F.last_day(F.add_months(F.trunc(F.col("ptp_date"), "month"), -1)),
    )
    .join(
        feat,
        (ptp.account_id == feat.account_id)
        & (F.col("feat_month") == feat.feature_month),
        "inner",
    )
    .select(
        ptp.ptp_id,
        ptp.account_id,
        ptp.ptp_date,
        ptp.ptp_amount,
        F.col("kept_flag").cast("int").alias("label_ptp_kept"),
        feat.product_code,
        feat.circle,
        feat.state_code,
        feat.segment,
        feat.language_pref,
        feat.secured_flag,
        feat.sanctioned_amount,
        feat.days_since_disbursement,
        feat.kcc_ew_flag,
        feat.anom_diwali_bounce,
        feat.anom_vendor_north,
        feat.anom_broken_ptp_field,
        feat.current_dpd,
        feat.current_bucket,
        feat.bucket_ord,
        feat.dpd_delta_1m,
        feat.os_principal,
        feat.os_interest,
        feat.npa_flag,
        feat.cibil_like_score,
        feat.enquiries_3m,
        feat.overdue_tradelines,
        feat.bureau_score_delta_1m,
        feat.contacts_30d,
        feat.contacts_90d,
        feat.rpc_rate_90d,
        feat.ptp_count_180d,
        feat.ptp_kept_rate_180d,
        feat.last_ptp_kept,
        feat.bounce_count_90d,
        feat.bounce_amount_90d,
    )
)

(
    ptp_train.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.ml.training_propensity")
)

roll = spark.table(f"{CATALOG}.features.account_month_features").where(
    F.col("label_roll_rate").isNotNull()
)
(
    roll.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.ml.training_roll_rate")
)

ews = spark.table(f"{CATALOG}.features.account_month_features").where(
    F.col("label_early_warning").isNotNull()
)
(
    ews.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{CATALOG}.ml.training_early_warning")
)

# COMMAND ----------

counts = {
    "account_features": spark.table(f"{CATALOG}.features.account_features").count(),
    "account_month_features": spark.table(
        f"{CATALOG}.features.account_month_features"
    ).count(),
    "training_propensity": spark.table(f"{CATALOG}.ml.training_propensity").count(),
    "training_roll_rate": spark.table(f"{CATALOG}.ml.training_roll_rate").count(),
    "training_early_warning": spark.table(
        f"{CATALOG}.ml.training_early_warning"
    ).count(),
}
dbutils.notebook.exit(json.dumps({"status": "ok", "counts": counts, "as_of": AS_OF}))
