"""Silver: cleaned conformed facts (streaming) + current-view dims."""

from pyspark import pipelines as dp
from pyspark.sql import functions as F

CATALOG = "demo_collections_recovery"

BUCKETS = "('CURRENT','SMA-0','SMA-1','SMA-2','NPA_SUBSTANDARD','NPA_DOUBTFUL','NPA_LOSS')"


@dp.materialized_view(
    name=f"{CATALOG}.silver.dim_customer",
    comment="Current customer dimension (__END_AT IS NULL from SCD2)",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("customer_id_not_null", "customer_id IS NOT NULL")
@dp.expect_or_drop("valid_language", "language_pref IS NULL OR language_pref IN ('en','hi','ta')")
def silver_dim_customer():
    return (
        spark.read.table(f"{CATALOG}.silver.dim_customer_scd")
        .where(F.col("__END_AT").isNull())
        .drop("_rescued_data", "_source_file")
    )


@dp.materialized_view(
    name=f"{CATALOG}.silver.dim_account",
    comment="Current account dimension (__END_AT IS NULL from SCD2)",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
@dp.expect_or_drop("customer_id_not_null", "customer_id IS NOT NULL")
@dp.expect_or_drop(
    "valid_product",
    "product_code IN ('PL','CC','HL','AL','MSME','GL','KCC')",
)
def silver_dim_account():
    return (
        spark.read.table(f"{CATALOG}.silver.dim_account_scd")
        .where(F.col("__END_AT").isNull())
        .drop("_rescued_data", "_source_file")
    )


@dp.materialized_view(
    name=f"{CATALOG}.silver.dim_legal_case",
    comment="Current legal case with stage from SCD2 history",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("case_id_not_null", "case_id IS NOT NULL")
@dp.expect("valid_process", "process IN ('SARFAESI','DRT','LOK_ADALAT')")
def silver_dim_legal_case():
    cases = spark.read.table(f"{CATALOG}.bronze.legal_case").drop(
        "_rescued_data", "_source_file", "_ingested_at"
    )
    stage = (
        spark.read.table(f"{CATALOG}.silver.legal_case_stage_scd")
        .where(F.col("__END_AT").isNull())
        .select(
            F.col("case_id"),
            F.col("stage").alias("scd_current_stage"),
            F.col("__START_AT").alias("stage_effective_at"),
        )
    )
    return (
        cases.join(stage, "case_id", "left")
        .withColumn(
            "current_stage",
            F.coalesce(F.col("scd_current_stage"), F.col("current_stage")),
        )
        .drop("scd_current_stage")
    )


@dp.table(
    name=f"{CATALOG}.silver.fact_dpd_snapshot",
    comment="Cleaned DPD snapshots",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("dpd_non_negative", "dpd IS NOT NULL AND dpd >= 0")
@dp.expect_or_drop(f"valid_bucket", f"bucket IN {BUCKETS}")
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
def silver_fact_dpd_snapshot():
    return (
        spark.readStream.table(f"{CATALOG}.bronze.dpd_snapshot")
        .drop("_rescued_data")
    )


@dp.table(
    name=f"{CATALOG}.silver.fact_bureau_monthly",
    comment="Cleaned bureau monthly",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("customer_id_not_null", "customer_id IS NOT NULL")
@dp.expect("score_range", "cibil_like_score BETWEEN 300 AND 900")
def silver_fact_bureau_monthly():
    return (
        spark.readStream.table(f"{CATALOG}.bronze.bureau_monthly")
        .drop("_rescued_data")
    )


@dp.table(
    name=f"{CATALOG}.silver.fact_contact_attempt",
    comment="Cleaned contact attempts",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("attempt_id_not_null", "attempt_id IS NOT NULL")
@dp.expect(
    "valid_channel",
    "channel IN ('SMS','WHATSAPP','IVR','TELE','FIELD')",
)
def silver_fact_contact_attempt():
    return (
        spark.readStream.table(f"{CATALOG}.bronze.contact_attempt")
        .drop("_rescued_data")
    )


@dp.table(
    name=f"{CATALOG}.silver.fact_ptp",
    comment="Cleaned PTP outcomes",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("ptp_id_not_null", "ptp_id IS NOT NULL")
@dp.expect("valid_outcome", "outcome IN ('KEPT','BROKEN')")
def silver_fact_ptp():
    return spark.readStream.table(f"{CATALOG}.bronze.ptp").drop("_rescued_data")


@dp.table(
    name=f"{CATALOG}.silver.fact_nach_bounce",
    comment="Cleaned NACH bounces",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("bounce_id_not_null", "bounce_id IS NOT NULL")
def silver_fact_nach_bounce():
    return (
        spark.readStream.table(f"{CATALOG}.bronze.nach_bounce")
        .drop("_rescued_data")
    )
