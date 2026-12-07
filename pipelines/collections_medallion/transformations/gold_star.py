"""Gold star schema for AI/BI / Genie (M3+) — dimensions + facts as MVs."""

from pyspark import pipelines as dp
from pyspark.sql import functions as F

CATALOG = "demo_collections_recovery"


@dp.materialized_view(
    name=f"{CATALOG}.gold.dim_customer",
    comment="Gold customer dim (current SCD2)",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_dim_customer():
    return spark.read.table(f"{CATALOG}.silver.dim_customer").select(
        "customer_id",
        "customer_name",
        "aadhaar_synth",
        "pan_synth",
        "phone_synth",
        "language_pref",
        "state_code",
        "state_name",
        "circle",
        "segment",
        "kcc_ew_district",
        "__START_AT",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.dim_account",
    comment="Gold account dim (current SCD2)",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_dim_account():
    return spark.read.table(f"{CATALOG}.silver.dim_account").select(
        "account_id",
        "customer_id",
        "product_code",
        "sanctioned_amount",
        "disbursed_on",
        "secured_flag",
        "assigned_team",
        "agent_id",
        "state_code",
        "circle",
        "language_pref",
        "segment",
        "kcc_ew_district",
        "anom_diwali_bounce_eligible",
        "anom_vendor_north",
        "anom_broken_ptp_field",
        "__START_AT",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.dim_product",
    comment="Gold product dimension",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_dim_product():
    rows = [
        ("PL", "Personal loan", False),
        ("CC", "Credit card", False),
        ("HL", "Home loan", True),
        ("AL", "Auto / two-wheeler", True),
        ("MSME", "MSME / business", True),
        ("GL", "Gold loan", True),
        ("KCC", "KCC / agri", True),
    ]
    return spark.createDataFrame(rows, "product_code string, product_name string, secured_typical boolean")


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_dpd_snapshot",
    comment="Gold DPD fact (star)",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_dpd_snapshot():
    return spark.read.table(f"{CATALOG}.silver.fact_dpd_snapshot").select(
        "account_id",
        "product_code",
        "state_code",
        "circle",
        "snapshot_date",
        "snapshot_grain",
        "dpd",
        "bucket",
        "os_principal",
        "os_interest",
        "npa_flag",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_contact_attempt",
    comment="Gold contact attempts",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_contact_attempt():
    return spark.read.table(f"{CATALOG}.silver.fact_contact_attempt").select(
        "attempt_id",
        "account_id",
        "agent_id",
        "assigned_team",
        "channel",
        "vendor_id",
        "attempt_ts",
        "call_hour_ist",
        "language_pref",
        "state_code",
        "circle",
        "contact_result",
        "product_code",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_ptp",
    comment="Gold PTP fact",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_ptp():
    return spark.read.table(f"{CATALOG}.silver.fact_ptp").select(
        "ptp_id",
        "account_id",
        "agent_id",
        "assigned_team",
        "ptp_date",
        "due_date",
        "ptp_amount",
        "kept_flag",
        "outcome",
        "circle",
        "state_code",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_nach_bounce",
    comment="Gold NACH bounce fact (Diwali anomaly)",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_nach_bounce():
    return spark.read.table(f"{CATALOG}.silver.fact_nach_bounce").select(
        "bounce_id",
        "account_id",
        "product_code",
        "state_code",
        "bounce_date",
        "reason_code",
        "bounce_amount",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_bureau_monthly",
    comment="Gold bureau monthly fact",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_bureau_monthly():
    return spark.read.table(f"{CATALOG}.silver.fact_bureau_monthly").select(
        "customer_id",
        "bureau_month",
        "cibil_like_score",
        "enquiries_3m",
        "overdue_tradelines",
        "segment",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_legal_case",
    comment="Gold legal case fact (current stage)",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_legal_case():
    return spark.read.table(f"{CATALOG}.silver.dim_legal_case").select(
        "case_id",
        "account_id",
        "process",
        "current_stage",
        "filed_on",
        "status",
        "secured_flag",
        "product_code",
        "state_code",
        "circle",
        "sanctioned_amount",
        "stage_effective_at",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_legal_stage_event",
    comment="Gold legal stage event fact (funnel)",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_legal_stage_event():
    return spark.read.table(f"{CATALOG}.silver.fact_legal_stage_event").select(
        "event_id",
        "case_id",
        "account_id",
        "process",
        "from_stage",
        "to_stage",
        "event_ts",
        "actor_role",
        "document_type",
        "amount_claimed",
        "amount_settled",
        "circle",
        "state_code",
        "product_code",
    )


@dp.materialized_view(
    name=f"{CATALOG}.gold.fact_legal_stage_history",
    comment="Gold legal stage SCD2 history (validity via __START_AT/__END_AT)",
    table_properties={"quality": "gold", "layer": "gold"},
)
def gold_fact_legal_stage_history():
    return spark.read.table(f"{CATALOG}.silver.legal_case_stage_scd").select(
        "case_id",
        "account_id",
        "process",
        "stage",
        "from_stage",
        "to_stage",
        "event_id",
        "actor_role",
        "document_type",
        "amount_claimed",
        "amount_settled",
        "circle",
        "state_code",
        "product_code",
        "__START_AT",
        "__END_AT",
    )
