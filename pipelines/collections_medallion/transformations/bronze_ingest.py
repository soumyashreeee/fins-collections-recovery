"""Bronze: Auto Loader ingest from UC Volumes (Parquet).

Publishes streaming tables into demo_collections_recovery.bronze.
"""

from pyspark import pipelines as dp
from pyspark.sql import functions as F

CATALOG = "demo_collections_recovery"
VOL_LMS = f"/Volumes/{CATALOG}/bronze/raw_lms"
VOL_BUREAU = f"/Volumes/{CATALOG}/bronze/raw_bureau"
VOL_CHANNELS = f"/Volumes/{CATALOG}/bronze/raw_channels"
VOL_LEGAL = f"/Volumes/{CATALOG}/bronze/raw_field_legal"


def _autoload_parquet(path: str):
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "parquet")
        .option("cloudFiles.schemaEvolutionMode", "rescue")
        .option("rescuedDataColumn", "_rescued_data")
        .load(path)
        .withColumn("_ingested_at", F.current_timestamp())
        .withColumn("_source_file", F.col("_metadata.file_path"))
    )


@dp.table(
    name=f"{CATALOG}.bronze.customers",
    comment="Bronze customers from raw_lms/dim_customer",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("customer_id_not_null", "customer_id IS NOT NULL")
@dp.expect("aadhaar_len_12", "aadhaar_synth IS NULL OR length(aadhaar_synth) = 12")
def bronze_customers():
    return _autoload_parquet(f"{VOL_LMS}/dim_customer")


@dp.table(
    name=f"{CATALOG}.bronze.accounts",
    comment="Bronze accounts from raw_lms/dim_account",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
@dp.expect_or_drop("customer_id_not_null", "customer_id IS NOT NULL")
@dp.expect(
    "valid_product",
    "product_code IN ('PL','CC','HL','AL','MSME','GL','KCC')",
)
def bronze_accounts():
    return _autoload_parquet(f"{VOL_LMS}/dim_account")


@dp.table(
    name=f"{CATALOG}.bronze.dpd_snapshot",
    comment="Bronze DPD snapshots (month-end + daily delinquent)",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
@dp.expect_or_drop("snapshot_date_not_null", "snapshot_date IS NOT NULL")
@dp.expect_or_drop("dpd_non_negative", "dpd IS NOT NULL AND dpd >= 0")
@dp.expect(
    "valid_bucket",
    "bucket IN ('CURRENT','SMA-0','SMA-1','SMA-2','NPA_SUBSTANDARD','NPA_DOUBTFUL','NPA_LOSS')",
)
def bronze_dpd_snapshot():
    return _autoload_parquet(f"{VOL_LMS}/fact_dpd_snapshot")


@dp.table(
    name=f"{CATALOG}.bronze.bureau_monthly",
    comment="Bronze synthetic bureau monthly scores",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("customer_id_not_null", "customer_id IS NOT NULL")
@dp.expect("score_range", "cibil_like_score IS NULL OR (cibil_like_score BETWEEN 300 AND 900)")
def bronze_bureau_monthly():
    return _autoload_parquet(f"{VOL_BUREAU}/fact_bureau_monthly")


@dp.table(
    name=f"{CATALOG}.bronze.contact_attempt",
    comment="Bronze contact attempts (SMS/WA/IVR/tele/field)",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("attempt_id_not_null", "attempt_id IS NOT NULL")
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
@dp.expect(
    "valid_channel",
    "channel IN ('SMS','WHATSAPP','IVR','TELE','FIELD')",
)
def bronze_contact_attempt():
    return _autoload_parquet(f"{VOL_CHANNELS}/fact_contact_attempt")


@dp.table(
    name=f"{CATALOG}.bronze.ptp",
    comment="Bronze promise-to-pay records",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("ptp_id_not_null", "ptp_id IS NOT NULL")
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
@dp.expect("valid_outcome", "outcome IS NULL OR outcome IN ('KEPT','BROKEN')")
def bronze_ptp():
    return _autoload_parquet(f"{VOL_CHANNELS}/fact_ptp")


@dp.table(
    name=f"{CATALOG}.bronze.nach_bounce",
    comment="Bronze NACH/e-mandate bounces (Diwali spike story)",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("bounce_id_not_null", "bounce_id IS NOT NULL")
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
def bronze_nach_bounce():
    return _autoload_parquet(f"{VOL_CHANNELS}/fact_nach_bounce")


@dp.table(
    name=f"{CATALOG}.bronze.legal_case",
    comment="Bronze legal cases (SARFAESI/DRT/Lok Adalat)",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("case_id_not_null", "case_id IS NOT NULL")
@dp.expect_or_drop("account_id_not_null", "account_id IS NOT NULL")
@dp.expect("valid_process", "process IN ('SARFAESI','DRT','LOK_ADALAT')")
def bronze_legal_case():
    return _autoload_parquet(f"{VOL_LEGAL}/fact_legal_case")


LEGAL_TRANSITION_OK = """(
  (process = 'SARFAESI' AND from_stage = 'NONE' AND to_stage = 'DEMAND_13_2')
  OR (process = 'SARFAESI' AND from_stage = 'DEMAND_13_2' AND to_stage = 'POSSESSION_13_4')
  OR (process = 'SARFAESI' AND from_stage = 'POSSESSION_13_4' AND to_stage = 'SALE_NOTICE')
  OR (process = 'SARFAESI' AND from_stage = 'SALE_NOTICE' AND to_stage = 'SALE_COMPLETED')
  OR (process = 'DRT' AND from_stage = 'NONE' AND to_stage = 'FILED')
  OR (process = 'DRT' AND from_stage = 'FILED' AND to_stage = 'HEARING')
  OR (process = 'DRT' AND from_stage = 'HEARING' AND to_stage = 'ORDER')
  OR (process = 'DRT' AND from_stage = 'ORDER' AND to_stage = 'EXECUTION')
  OR (process = 'LOK_ADALAT' AND from_stage = 'NONE' AND to_stage = 'REFERRED')
  OR (process = 'LOK_ADALAT' AND from_stage = 'REFERRED' AND to_stage = 'SITTING')
  OR (process = 'LOK_ADALAT' AND from_stage = 'SITTING' AND to_stage = 'AWARD_CONSENT')
)"""


@dp.table(
    name=f"{CATALOG}.bronze.legal_stage_event",
    comment="Bronze legal stage transition events (append-only)",
    table_properties={"quality": "bronze", "layer": "bronze"},
)
@dp.expect_or_drop("event_id_not_null", "event_id IS NOT NULL")
@dp.expect_or_drop("case_id_not_null", "case_id IS NOT NULL")
@dp.expect_or_drop("valid_legal_transition", LEGAL_TRANSITION_OK)
def bronze_legal_stage_event():
    return _autoload_parquet(f"{VOL_LEGAL}/fact_legal_stage_event")
