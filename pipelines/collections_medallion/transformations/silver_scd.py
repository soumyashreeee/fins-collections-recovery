"""Silver: SCD Type 2 for customers/accounts + legal case stage history.

Customer/account: Auto CDC from periodic bronze snapshots.
Legal stages: Auto CDC SCD2 sequenced by event_ts (multi-step SARFAESI/DRT/Lok Adalat).
"""

from pyspark import pipelines as dp
from pyspark.sql import functions as F

CATALOG = "demo_collections_recovery"

# ---------------------------------------------------------------------------
# Customer SCD2 (snapshot CDC)
# ---------------------------------------------------------------------------

dp.create_streaming_table(
    name=f"{CATALOG}.silver.dim_customer_scd",
    comment="SCD Type 2 customer dimension (language_pref en/hi/ta, synthetic PII)",
    table_properties={"quality": "silver", "layer": "silver", "scd": "type2"},
    # Expectations not supported on APPLY CHANGES FROM SNAPSHOT targets;
    # enforced on silver.dim_customer MV instead.
)

dp.create_auto_cdc_from_snapshot_flow(
    target=f"{CATALOG}.silver.dim_customer_scd",
    source=f"{CATALOG}.bronze.customers",
    keys=["customer_id"],
    stored_as_scd_type=2,
    track_history_except_column_list=["_ingested_at", "_source_file", "_rescued_data"],
)

# ---------------------------------------------------------------------------
# Account SCD2 (snapshot CDC)
# ---------------------------------------------------------------------------

dp.create_streaming_table(
    name=f"{CATALOG}.silver.dim_account_scd",
    comment="SCD Type 2 account dimension",
    table_properties={"quality": "silver", "layer": "silver", "scd": "type2"},
    # Expectations not supported on APPLY CHANGES FROM SNAPSHOT targets;
    # enforced on silver.dim_account MV instead.
)

dp.create_auto_cdc_from_snapshot_flow(
    target=f"{CATALOG}.silver.dim_account_scd",
    source=f"{CATALOG}.bronze.accounts",
    keys=["account_id"],
    stored_as_scd_type=2,
    track_history_except_column_list=["_ingested_at", "_source_file", "_rescued_data"],
)

# ---------------------------------------------------------------------------
# Legal case stage SCD2 (event stream → stage history)
# ---------------------------------------------------------------------------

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


@dp.temporary_view()
def legal_stage_cdc_events():
    """Normalize bronze legal events into CDC rows for SCD2 stage history."""
    return (
        spark.readStream.table(f"{CATALOG}.bronze.legal_stage_event")
        .where("event_id IS NOT NULL AND case_id IS NOT NULL AND event_ts IS NOT NULL")
        .select(
            "case_id",
            "account_id",
            "process",
            "from_stage",
            F.col("to_stage").alias("stage"),
            "to_stage",
            "event_ts",
            "actor_role",
            "document_type",
            "amount_claimed",
            "amount_settled",
            "circle",
            "state_code",
            "product_code",
            "event_id",
        )
    )


dp.create_streaming_table(
    name=f"{CATALOG}.silver.legal_case_stage_scd",
    comment="SCD Type 2 legal case stage history (SARFAESI/DRT/Lok Adalat)",
    table_properties={"quality": "silver", "layer": "silver", "scd": "type2"},
    expect_all_or_drop={
        "case_id_not_null": "case_id IS NOT NULL",
        "stage_not_null": "stage IS NOT NULL",
        "valid_process": "process IN ('SARFAESI','DRT','LOK_ADALAT')",
    },
)

dp.create_auto_cdc_flow(
    target=f"{CATALOG}.silver.legal_case_stage_scd",
    source="legal_stage_cdc_events",
    keys=["case_id"],
    sequence_by="event_ts",
    stored_as_scd_type=2,
    track_history_column_list=[
        "stage",
        "from_stage",
        "to_stage",
        "actor_role",
        "document_type",
        "amount_claimed",
        "amount_settled",
        "event_id",
    ],
)


@dp.temporary_view()
def legal_stage_events_clean():
    return (
        spark.readStream.table(f"{CATALOG}.bronze.legal_stage_event")
        .where("event_id IS NOT NULL")
        .drop("_rescued_data")
    )


@dp.table(
    name=f"{CATALOG}.silver.fact_legal_stage_event",
    comment="Append-only cleaned legal stage events with transition DQ",
    table_properties={"quality": "silver", "layer": "silver"},
)
@dp.expect_or_drop("valid_legal_transition", LEGAL_TRANSITION_OK)
@dp.expect_or_drop("event_id_not_null", "event_id IS NOT NULL")
def silver_fact_legal_stage_event():
    return spark.readStream.table("legal_stage_events_clean")
