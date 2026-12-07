#!/usr/bin/env python3
"""Synthetic data generator for Bharat Trust Bank collections & recovery demo.

Free Edition safe: Databricks Connect serverless, no .cache()/.persist(),
Spark + Faker pandas UDFs, seed=42, ~50k accounts, EN/HI/TA, multi-step legal.
Writes Parquet to UC Volumes under demo_collections_recovery.bronze.*.
"""

from __future__ import annotations

import json
import math
import os
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml
from databricks.connect import DatabricksSession
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F
from pyspark.sql.types import (
    ArrayType,
    BooleanType,
    DateType,
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

AS_OF = date(2025, 11, 28)  # stable demo as-of (= last month-end snapshot day)


def _resolve_config_path() -> Path:
    """spark_python_task may exec without __file__; probe common locations."""
    candidates = []
    try:
        candidates.append(Path(__file__).with_name("config.yaml"))
    except NameError:
        pass
    cwd = Path.cwd()
    candidates.extend(
        [
            cwd / "config.yaml",
            cwd / "generators" / "config.yaml",
            Path(
                "/Workspace/Users/soumyashree.patra@gmail.com/"
                ".bundle/collections-recovery-demo/dev/files/generators/config.yaml"
            ),
        ]
    )
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(f"config.yaml not found; tried {[str(c) for c in candidates]}")


def load_config() -> dict:
    with open(_resolve_config_path()) as f:
        return yaml.safe_load(f)


def get_spark():
    return DatabricksSession.builder.serverless(True).getOrCreate()


# ---------------------------------------------------------------------------
# Deterministic synthetic PII via pure Spark (no Python UDFs).
# Free Edition serverless: pandas UDFs hit sandbox isolation failures here.
# ---------------------------------------------------------------------------

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Shaurya", "Atharv", "Advik", "Pranav", "Kabir",
    "Ananya", "Aadhya", "Diya", "Myra", "Aarohi", "Anika", "Pari", "Sara",
    "Navya", "Ira", "Kiara", "Aisha", "Meera", "Saanvi", "Riya",
    "Rahul", "Priya", "Amit", "Sneha", "Rohan", "Neha", "Vikram", "Pooja",
    "Suresh", "Kavitha", "Murugan", "Lakshmi", "Karthik", "Divya", "Ramesh",
]
LAST_NAMES = [
    "Sharma", "Patel", "Singh", "Kumar", "Gupta", "Reddy", "Nair", "Iyer",
    "Pillai", "Mehta", "Joshi", "Shah", "Verma", "Rao", "Das", "Banerjee",
    "Chatterjee", "Mukherjee", "Agarwal", "Jain", "Malhotra", "Kapoor",
    "Bose", "Menon", "Krishnan", "Subramanian", "Narayanan", "Desai", "Kulkarni",
]


def synth_name(id_col):
    first = F.element_at(
        F.array(*[F.lit(n) for n in FIRST_NAMES]),
        (F.abs(F.hash(id_col, F.lit("fn"))) % len(FIRST_NAMES)) + 1,
    )
    last = F.element_at(
        F.array(*[F.lit(n) for n in LAST_NAMES]),
        (F.abs(F.hash(id_col, F.lit("ln"))) % len(LAST_NAMES)) + 1,
    )
    return F.concat_ws(" ", first, last)


def synth_aadhaar(id_col):
    # 12-digit synthetic Aadhaar (not real)
    return F.lpad((F.abs(F.hash(id_col, F.lit("aadhaar"))) % F.lit(10**12)).cast("string"), 12, "0")


def synth_pan(id_col):
    # PAN-like: 5 letters + 1 digit + 1 letter
    letters = F.lit("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    h = F.abs(F.hash(id_col, F.lit("pan")))
    p1 = F.concat(
        *[F.substring(letters, (F.pmod(F.floor(h / F.lit(26**k)), F.lit(26)) + 1).cast("int"), 1) for k in range(5)]
    )
    digit = F.pmod(F.floor(h / F.lit(100)), F.lit(10)).cast("string")
    p2 = F.substring(letters, (F.pmod(F.floor(h / F.lit(7)), F.lit(26)) + 1).cast("int"), 1)
    return F.concat(p1, digit, p2)


def synth_phone(id_col):
    return (F.lit(6000000000) + F.pmod(F.abs(F.hash(id_col, F.lit("phone"))), F.lit(3999999999))).cast("string")


def write_parquet(df: DataFrame, path: str) -> int:
    (
        df.write.mode("overwrite")
        .option("compression", "snappy")
        .parquet(path)
    )
    return df.sparkSession.read.parquet(path).count()


def ensure_dirs(spark, paths):
    for p in paths:
        # Spark mkdir via dbutils not always available on Connect; Volumes exist already.
        spark.sql(f"SELECT '{p}' AS path").collect()


# ---------------------------------------------------------------------------
# Masters
# ---------------------------------------------------------------------------

# Weights sum to 1.0; TN+PY elevated so language_pref ta ≈ 20% after metro en skew.
STATE_ROWS = [
    ("MH", "Maharashtra", "WEST", 0.15, "hi"),
    ("GJ", "Gujarat", "WEST", 0.09, "hi"),
    ("KA", "Karnataka", "SOUTH", 0.08, "en"),
    ("TN", "Tamil Nadu", "TN_CIRCLE", 0.16, "ta"),
    ("DL", "Delhi", "NORTH", 0.06, "hi"),
    ("UP", "Uttar Pradesh", "NORTH", 0.11, "hi"),
    ("RJ", "Rajasthan", "NORTH", 0.05, "hi"),
    ("WB", "West Bengal", "EAST", 0.05, "hi"),
    ("TG", "Telangana", "SOUTH", 0.05, "en"),
    ("KL", "Kerala", "SOUTH", 0.04, "en"),
    ("PY", "Puducherry", "TN_CIRCLE", 0.04, "ta"),
    ("BR", "Bihar", "EAST", 0.04, "hi"),
    ("MP", "Madhya Pradesh", "WEST", 0.04, "hi"),
    ("HR", "Haryana", "NORTH", 0.02, "hi"),
    ("PB", "Punjab", "NORTH", 0.02, "hi"),
]

PRODUCT_META = {
    "PL": (50_000, 1_500_000, 0.22),
    "CC": (10_000, 500_000, 0.18),
    "HL": (1_500_000, 20_000_000, 0.12),
    "AL": (40_000, 2_500_000, 0.14),
    "MSME": (200_000, 50_000_000, 0.12),
    "GL": (20_000, 2_000_000, 0.08),
    "KCC": (50_000, 1_000_000, 0.08),
}


def gen_customers(spark, cfg) -> DataFrame:
    n = int(cfg["n_customers"])
    states = spark.createDataFrame(
        STATE_ROWS,
        "state_code string, state_name string, circle string, weight double, default_lang string",
    )
    # Weighted state assignment via cumulative thresholds
    # Explicit cumulative weights (avoid single-partition window warning)
    ordered = sorted(STATE_ROWS, key=lambda r: r[0])
    # Keep original STATE_ROWS order for stable demo skew
    cum_rows = []
    running = 0.0
    for sc, sn, circle, weight, lang in STATE_ROWS:
        prev = running
        running += weight
        cum_rows.append((sc, sn, circle, weight, lang, prev, running))
    states_c = spark.createDataFrame(
        cum_rows,
        "state_code string, state_name string, circle string, weight double, default_lang string, prev double, cum double",
    )
    base = spark.range(0, n, numPartitions=16).withColumnRenamed("id", "customer_idx")
    base = base.withColumn("u", (F.abs(F.hash(F.col("customer_idx"), F.lit(cfg["seed"]))) % 1_000_000) / F.lit(1_000_000.0))
    joined = (
        base.crossJoin(F.broadcast(states_c))
        .where((F.col("u") >= F.col("prev")) & (F.col("u") < F.col("cum")))
        .drop("u", "weight", "cum", "prev")
    )
    # language preference: TN/PY → ta; elsewhere target ~en 35% / hi 45% / residual
    df = (
        joined.withColumn(
            "language_pref",
            F.when(F.col("state_code").isin("TN", "PY"), F.lit("ta"))
            .when(
                (F.abs(F.hash(F.col("customer_idx"), F.lit("lang"))) % 100) < 40,
                F.lit("en"),
            )
            .otherwise(F.lit("hi")),
        )
        .withColumn("customer_id", F.format_string("CUST-%07d", F.col("customer_idx") + 1))
        .withColumn("customer_name", synth_name(F.col("customer_idx")))
        .withColumn("aadhaar_synth", synth_aadhaar(F.col("customer_idx")))
        .withColumn("pan_synth", synth_pan(F.col("customer_idx")))
        .withColumn("phone_synth", synth_phone(F.col("customer_idx")))
        .withColumn(
            "segment",
            F.when((F.abs(F.hash("customer_idx", F.lit("seg"))) % 100) < 15, "MSME")
            .when((F.abs(F.hash("customer_idx", F.lit("seg"))) % 100) < 40, "AFFLUENT")
            .otherwise("MASS"),
        )
        .withColumn(
            "kcc_ew_district",
            F.when(
                (F.col("state_code") == "MH")
                & ((F.abs(F.hash("customer_idx", F.lit("kcc"))) % 1000) < 8),
                F.element_at(F.array(F.lit("AHMEDNAGAR"), F.lit("SOLAPUR")), (F.abs(F.hash("customer_idx")) % 2) + 1),
            ).otherwise(F.lit(None).cast("string")),
        )
        .drop("default_lang")
    )
    return df


def gen_accounts(spark, customers: DataFrame, cfg) -> DataFrame:
    n = int(cfg["n_accounts"])
    n_cust = int(cfg["n_customers"])
    products = list(PRODUCT_META.keys())
    # product weights
    weights = [0.22, 0.18, 0.12, 0.14, 0.12, 0.08, 0.08]
    cum = []
    s = 0.0
    for w in weights:
        s += w
        cum.append(s)

    base = spark.range(0, n, numPartitions=16).withColumnRenamed("id", "account_idx")
    base = base.withColumn(
        "customer_idx",
        (F.abs(F.hash(F.col("account_idx"), F.lit("cust"))) % n_cust).cast("long"),
    )
    base = base.withColumn(
        "u_prod",
        (F.abs(F.hash(F.col("account_idx"), F.lit("prod"))) % 1_000_000) / F.lit(1_000_000.0),
    )
    prod_expr = F.lit(products[-1])
    for p, c in reversed(list(zip(products, cum))):
        prod_expr = F.when(F.col("u_prod") < F.lit(c), F.lit(p)).otherwise(prod_expr)
    base = base.withColumn("product_code", prod_expr).drop("u_prod")

    # ticket size via lognormal-ish from hash
    base = base.withColumn(
        "ticket_seed",
        (F.abs(F.hash(F.col("account_idx"), F.lit("amt"))) % 10_000_000) / F.lit(10_000_000.0),
    )
    # join product bounds via case
    amt = F.lit(0.0)
    for code, (lo, hi, _) in PRODUCT_META.items():
        # interpolate log-space with ticket_seed
        amt = F.when(
            F.col("product_code") == code,
            F.lit(lo) * F.pow(F.lit(hi / lo), F.col("ticket_seed")),
        ).otherwise(amt)
    base = (
        base.withColumn("sanctioned_amount", F.round(amt, 0))
        .withColumn(
            "disbursed_on",
            F.date_sub(F.lit(AS_OF.isoformat()), (F.abs(F.hash("account_idx", F.lit("dob"))) % 1800) + 30),
        )
        .withColumn("account_id", F.format_string("ACC-%07d", F.col("account_idx") + 1))
        .withColumn(
            "secured_flag",
            F.col("product_code").isin("HL", "AL", "MSME", "GL", "KCC"),
        )
        .withColumn(
            "assigned_team",
            F.element_at(
                F.array(
                    F.lit("TEAM_WEST_01"),
                    F.lit("TEAM_WEST_02"),
                    F.lit("TEAM_NORTH_01"),
                    F.lit("TEAM_TN_01"),
                    F.lit("TEAM_SOUTH_01"),
                    F.lit("TEAM_EAST_01"),
                ),
                (F.abs(F.hash("account_idx", F.lit("team"))) % 6) + 1,
            ),
        )
        .withColumn(
            "agent_id",
            F.format_string(
                "AGT-%04d",
                (F.abs(F.hash("account_idx", F.lit("agent"))) % 120) + 1,
            ),
        )
        .drop("ticket_seed")
    )

    # anomaly tags (account-level flags for later stages)
    base = (
        base.withColumn(
            "anom_diwali_bounce_eligible",
            F.col("product_code").isin("CC", "PL")
            & (F.abs(F.hash("account_idx", F.lit("diwali"))) % 100 < 18),
        )
        .withColumn(
            "anom_vendor_north",
            (F.abs(F.hash("account_idx", F.lit("vend"))) % 100 < 12),
        )
        .withColumn(
            "anom_broken_ptp_field",
            (F.abs(F.hash("account_idx", F.lit("bptp"))) % 100 < 8),
        )
    )

    cust_keys = customers.select(
        "customer_idx",
        "customer_id",
        "state_code",
        "circle",
        "language_pref",
        "kcc_ew_district",
        "segment",
    )
    return base.join(cust_keys, "customer_idx", "inner")


def gen_month_ends(months: int):
    # last day-ish of each of last `months` months ending AS_OF
    ends = []
    y, m = AS_OF.year, AS_OF.month
    for i in range(months):
        # back i months
        mm = m - i
        yy = y
        while mm <= 0:
            mm += 12
            yy -= 1
        # use 28 as safe month-end proxy for demo
        ends.append(date(yy, mm, 28 if mm != 2 else 28))
    return sorted(set(ends))


def bucket_from_dpd(dpd_col):
    return (
        F.when(dpd_col <= 0, "CURRENT")
        .when(dpd_col <= 30, "SMA-0")
        .when(dpd_col <= 60, "SMA-1")
        .when(dpd_col <= 90, "SMA-2")
        .when(dpd_col <= 365, "NPA_SUBSTANDARD")
        .when(dpd_col <= 730, "NPA_DOUBTFUL")
        .otherwise("NPA_LOSS")
    )


def _unit01(col, salt: str):
    """Stable Uniform(0,1) from hash — used as persistent latent drivers."""
    return (F.abs(F.hash(col, F.lit(salt))) % 10000) / F.lit(10000.0)


def _noise01(col_a, col_b, salt: str):
    return (F.abs(F.hash(col_a, col_b, F.lit(salt))) % 10000) / F.lit(10000.0)


def gen_dpd(spark, accounts: DataFrame, cfg) -> DataFrame:
    """Month-end DPD with *persistent* account risk so rolls / EWS are learnable.

    Diagnosis of weak AUC: prior generator re-hashed risk each month independently,
    so next-bucket labels were nearly independent of current features. Here latent
    risk is account-stable; monthly noise is small; high-risk accounts drift up.
    Planted anomalies (KCC EWS, Diwali MH/GJ CC+PL) are preserved as additives.
    """
    months = gen_month_ends(int(cfg["history_months"]))
    month_df = spark.createDataFrame([(d.isoformat(),) for d in months], "snapshot_date string").withColumn(
        "snapshot_date", F.to_date("snapshot_date")
    )
    a = accounts.select(
        "account_id",
        "account_idx",
        "product_code",
        "state_code",
        "circle",
        "segment",
        "sanctioned_amount",
        "kcc_ew_district",
        "anom_diwali_bounce_eligible",
    )
    grid = a.crossJoin(month_df)

    # Persistent latent ∈ [0,1] + product / income-band (segment) bias
    grid = (
        grid.withColumn("latent", _unit01(F.col("account_idx"), "latent_risk_v2"))
        .withColumn(
            "product_bias",
            F.when(F.col("product_code") == "CC", 0.08)
            .when(F.col("product_code") == "PL", 0.06)
            .when(F.col("product_code") == "MSME", 0.05)
            .when(F.col("product_code") == "KCC", 0.04)
            .when(F.col("product_code") == "AL", 0.02)
            .when(F.col("product_code") == "GL", 0.01)
            .otherwise(0.0),  # HL lower unsecured risk
        )
        .withColumn(
            "segment_bias",
            F.when(F.col("segment") == "MASS", 0.05)
            .when(F.col("segment") == "MSME", 0.03)
            .otherwise(-0.02),  # AFFLUENT
        )
        # Mild West stress so Diwali NACH story keeps WEST top of GNPA ranking
        .withColumn(
            "circle_bias",
            F.when(F.col("circle") == "WEST", 0.035).otherwise(0.0),
        )
        .withColumn(
            # Larger monthly noise → roll/EWS AUC believable (~0.75–0.88), not near-perfect
            "month_noise",
            (_noise01(F.col("account_idx"), F.col("snapshot_date").cast("string"), "mn") - 0.5)
            * F.lit(0.28),
        )
        .withColumn(
            "month_idx",
            F.floor(F.months_between(F.col("snapshot_date"), F.lit("2024-12-28"))).cast("int"),
        )
        # Mild upward drift for stressed accounts → early-warning / roll signal
        .withColumn(
            "drift",
            F.greatest(F.lit(0.0), F.col("latent") - 0.55) * 0.022 * F.col("month_idx"),
        )
        .withColumn(
            "risk",
            F.least(
                F.lit(0.999),
                F.greatest(
                    F.lit(0.001),
                    F.col("latent") * 0.72
                    + F.col("product_bias")
                    + F.col("segment_bias")
                    + F.col("circle_bias")
                    + F.col("month_noise")
                    + F.col("drift"),
                ),
            ),
        )
    )

    # Map risk → DPD with similar CURRENT mass (~78%) as the original demo mix
    grid = grid.withColumn(
        "dpd",
        F.when(F.col("kcc_ew_district").isNotNull() & (F.col("product_code") == "KCC"),
               (40 + F.col("risk") * 120).cast("int"))
        .when(F.col("risk") < 0.76, F.lit(0))
        .when(F.col("risk") < 0.86, ((F.col("risk") - 0.76) * 300).cast("int") + 1)
        .when(F.col("risk") < 0.925, ((F.col("risk") - 0.86) * 460).cast("int") + 31)
        .when(F.col("risk") < 0.965, ((F.col("risk") - 0.925) * 750).cast("int") + 61)
        .otherwise(((F.col("risk") - 0.965) * 7000).cast("int") + 91),
    )
    # Diwali window spike (Oct–Nov 2025): MH/GJ CC/PL — SMA bump + NPA pocket for West GNPA
    grid = grid.withColumn(
        "dpd",
        F.when(
            (F.col("snapshot_date").between(F.lit("2025-10-28"), F.lit("2025-11-28")))
            & F.col("anom_diwali_bounce_eligible")
            & F.col("state_code").isin("MH", "GJ")
            & ((F.abs(F.hash("account_idx", F.lit("dw_npa"))) % 100) < 28),
            F.greatest(F.col("dpd"), F.lit(95) + (F.abs(F.hash("account_idx", F.lit("dw2"))) % 50)),
        )
        .when(
            (F.col("snapshot_date").between(F.lit("2025-10-28"), F.lit("2025-11-28")))
            & F.col("anom_diwali_bounce_eligible")
            & F.col("state_code").isin("MH", "GJ"),
            F.greatest(F.col("dpd"), F.lit(25) + (F.abs(F.hash("account_idx", F.lit("dw"))) % 40)),
        )
        .otherwise(F.col("dpd")),
    )
    grid = (
        grid.withColumn("bucket", bucket_from_dpd(F.col("dpd")))
        .withColumn(
            "os_principal",
            F.round(F.col("sanctioned_amount") * (0.35 + F.col("risk") * 0.55), 2),
        )
        .withColumn(
            "os_interest",
            F.round(F.col("os_principal") * (0.01 + F.col("dpd") / 10000.0), 2),
        )
        .withColumn("npa_flag", F.col("dpd") > 90)
        .drop(
            "risk",
            "latent",
            "product_bias",
            "segment_bias",
            "circle_bias",
            "month_noise",
            "month_idx",
            "drift",
        )
    )
    month_end = grid

    delinquent = (
        month_end.where(F.col("snapshot_date") == F.lit(AS_OF.isoformat()))
        .where(F.col("dpd") > 0)
        .select("account_id", "account_idx", "product_code", "state_code", "circle", "sanctioned_amount", "dpd")
        .withColumnRenamed("dpd", "asof_dpd")
    )
    day_list = [(AS_OF - timedelta(days=i)).isoformat() for i in range(0, 90)]
    days = spark.createDataFrame([(d,) for d in day_list], "snapshot_date string").withColumn(
        "snapshot_date", F.to_date("snapshot_date")
    )
    daily = delinquent.crossJoin(days)
    daily = (
        daily.withColumn(
            "dpd",
            F.greatest(
                F.lit(1),
                F.col("asof_dpd") - F.datediff(F.lit(AS_OF.isoformat()), F.col("snapshot_date")),
            ),
        )
        .withColumn("bucket", bucket_from_dpd(F.col("dpd")))
        .withColumn("os_principal", F.round(F.col("sanctioned_amount") * 0.6, 2))
        .withColumn("os_interest", F.round(F.col("os_principal") * 0.02, 2))
        .withColumn("npa_flag", F.col("dpd") > 90)
        .withColumn("snapshot_grain", F.lit("daily"))
        .drop("asof_dpd", "sanctioned_amount")
    )
    month_end = month_end.withColumn("snapshot_grain", F.lit("month_end")).drop(
        "sanctioned_amount", "kcc_ew_district", "anom_diwali_bounce_eligible", "segment"
    )
    cols = [
        "account_id",
        "account_idx",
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
    ]
    return month_end.select(*cols).unionByName(daily.select(*cols))


def gen_bureau(spark, customers: DataFrame, cfg) -> DataFrame:
    """Bureau scores correlated with persistent customer latent risk (+ noise)."""
    months = gen_month_ends(int(cfg["history_months"]))
    month_df = spark.createDataFrame([(d.isoformat(),) for d in months], "bureau_month string").withColumn(
        "bureau_month", F.to_date("bureau_month")
    )
    c = customers.select("customer_id", "customer_idx", "segment")
    grid = c.crossJoin(month_df)
    return (
        grid.withColumn("cust_latent", _unit01(F.col("customer_idx"), "cust_latent_v2"))
        .withColumn(
            "month_jitter",
            (_noise01(F.col("customer_idx"), F.col("bureau_month").cast("string"), "bj") - 0.5) * 40,
        )
        .withColumn(
            "cibil_like_score",
            F.least(
                F.lit(900),
                F.greatest(
                    F.lit(300),
                    (
                        780
                        - (F.col("cust_latent") * 220)
                        + F.col("month_jitter")
                        - F.when(F.col("segment") == "MSME", 15).otherwise(0)
                        - F.when(F.col("segment") == "MASS", 10).otherwise(0)
                    ).cast("int"),
                ),
            ),
        )
        .withColumn(
            "enquiries_3m",
            F.least(
                F.lit(8),
                (
                    F.floor(F.col("cust_latent") * 4)
                    + (F.abs(F.hash("customer_idx", F.lit("enq"), F.col("bureau_month").cast("string"))) % 3)
                ).cast("int"),
            ),
        )
        .withColumn(
            "overdue_tradelines",
            F.least(
                F.lit(5),
                (
                    F.floor(F.col("cust_latent") * 3)
                    + (F.abs(F.hash("customer_idx", F.lit("od"), F.col("bureau_month").cast("string"))) % 2)
                ).cast("int"),
            ),
        )
        .drop("cust_latent", "month_jitter")
    )


def gen_contacts(spark, accounts: DataFrame, cfg) -> DataFrame:
    # ~500k attempts: sample accounts × attempts
    n_attempts = 500_000
    base = spark.range(0, n_attempts, numPartitions=32).withColumnRenamed("id", "attempt_idx")
    n_acc = int(cfg["n_accounts"])
    base = base.withColumn("account_idx", (F.abs(F.hash("attempt_idx", F.lit("acc"))) % n_acc).cast("long"))
    acc = accounts.select(
        "account_idx",
        "account_id",
        "state_code",
        "circle",
        "language_pref",
        "agent_id",
        "assigned_team",
        "anom_vendor_north",
        "product_code",
        "segment",
    )
    df = base.join(acc, "account_idx", "inner")
    channels = F.element_at(
        F.array(F.lit("SMS"), F.lit("WHATSAPP"), F.lit("IVR"), F.lit("TELE"), F.lit("FIELD")),
        (F.abs(F.hash("attempt_idx", F.lit("ch"))) % 5) + 1,
    )
    # Responsiveness: low latent → more RPC/PTP; high latent → more NO_ANSWER/REFUSED
    df = (
        df.withColumn("channel", channels)
        .withColumn("acc_latent", _unit01(F.col("account_idx"), "latent_risk_v2"))
        .withColumn(
            "attempt_ts",
            F.to_timestamp(
                F.from_unixtime(
                    F.unix_timestamp(F.lit(f"{AS_OF.isoformat()} 12:00:00"))
                    - (F.abs(F.hash("attempt_idx", F.lit("ts"))) % (3600 * 24 * 360))
                )
            ),
        )
        .withColumn(
            "vendor_id",
            F.when(F.col("channel") == "TELE", F.lit("VEND_NORTH_01"))
            .when(F.col("channel") == "FIELD", F.lit("FIELD_OWN"))
            .otherwise(F.lit("DIGITAL_01")),
        )
        .withColumn(
            "res_u",
            _noise01(F.col("attempt_idx"), F.lit(0), "res_u"),
        )
        .withColumn(
            # Shift thresholds by latent so rpc_rate becomes predictive (not used post-outcome)
            "res_thr",
            F.col("acc_latent") * 0.35,
        )
        .withColumn(
            "contact_result",
            F.when(
                # Vendor outage anomaly: NORTH circle TELE mid-Sep 2025 (count ~81 preserved)
                (F.col("vendor_id") == "VEND_NORTH_01")
                & F.col("circle").isin("NORTH")
                & F.col("anom_vendor_north")
                & F.col("attempt_ts").between(F.lit("2025-09-10"), F.lit("2025-09-20")),
                F.lit("VENDOR_OUTAGE"),
            )
            .when(F.col("res_u") < (0.28 + F.col("res_thr")), F.lit("NO_ANSWER"))
            .when(F.col("res_u") < (0.48 + F.col("res_thr") * 0.5), F.lit("RPC"))
            .when(F.col("res_u") < (0.66 - F.col("res_thr") * 0.3), F.lit("PTP"))
            .when(F.col("res_u") < (0.82 - F.col("res_thr") * 0.2), F.lit("PROMISE_PARTIAL"))
            .otherwise(F.lit("REFUSED")),
        )
        .withColumn("attempt_id", F.format_string("ATT-%09d", F.col("attempt_idx") + 1))
        .withColumn("call_hour_ist", (F.hour(F.col("attempt_ts"))).cast("int"))
    )
    return df.select(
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


def gen_ptp(
    spark,
    contacts: DataFrame,
    accounts: DataFrame,
    dpd: DataFrame,
    bureau: DataFrame,
) -> DataFrame:
    """PTP kept outcomes driven by pre-promise features (no post-outcome leakage).

    Signal drivers available at promise time: prior month-end DPD/bucket, bureau
    score, product, segment (income-band proxy), channel, bounce eligibility.
    TEAM_WEST_02 forced ~18.6% kept for the planted field-team story.
    """
    ptp = contacts.where(F.col("contact_result").isin("PTP", "PROMISE_PARTIAL")).select(
        F.format_string("PTP-%09d", F.monotonically_increasing_id()).alias("ptp_id"),
        "account_id",
        "agent_id",
        "assigned_team",
        "attempt_ts",
        "channel",
        "circle",
        "state_code",
        "product_code",
    )
    acc = accounts.select(
        "account_id",
        "account_idx",
        "customer_id",
        "segment",
        "sanctioned_amount",
        "anom_diwali_bounce_eligible",
        "anom_broken_ptp_field",
    )
    ptp = ptp.join(acc, "account_id", "inner").withColumn(
        "ptp_date", F.to_date("attempt_ts")
    ).withColumn(
        "feat_month",
        F.last_day(F.add_months(F.trunc(F.col("ptp_date"), "month"), -1)),
    )

    dpd_me = (
        dpd.where(F.col("snapshot_grain") == "month_end")
        .select(
            "account_id",
            F.col("snapshot_date").alias("feat_month"),
            F.col("dpd").alias("prior_dpd"),
            F.col("bucket").alias("prior_bucket"),
        )
    )
    bur = bureau.select(
        "customer_id",
        F.last_day("bureau_month").alias("feat_month"),
        "cibil_like_score",
        "enquiries_3m",
        "overdue_tradelines",
    )
    ptp = (
        ptp.join(dpd_me, ["account_id", "feat_month"], "left")
        .join(bur, ["customer_id", "feat_month"], "left")
        .withColumn("due_date", F.date_add(F.col("ptp_date"), 7))
        .withColumn(
            "ptp_amount",
            F.round(2000 + (F.abs(F.hash("account_id", F.lit("ptpamt"))) % 50000), 2),
        )
        .withColumn("acc_latent", _unit01(F.col("account_idx"), "latent_risk_v2"))
        .withColumn("prior_dpd", F.coalesce(F.col("prior_dpd"), F.lit(0)))
        .withColumn("cibil_like_score", F.coalesce(F.col("cibil_like_score"), F.lit(650)))
        # Stronger keep_score aligned with ML feature set (+ modest noise)
        .withColumn(
            # Monotone in prior_dpd + cibil so propensity model clears ~0.75 AUC with noise
            "keep_score",
            F.least(
                F.lit(0.93),
                F.greatest(
                    F.lit(0.07),
                    0.72
                    - F.least(F.col("prior_dpd"), F.lit(150)) / F.lit(110.0)
                    + (F.col("cibil_like_score") - 620) / F.lit(320.0)
                    - F.col("acc_latent") * 0.18
                    - F.coalesce(F.col("enquiries_3m"), F.lit(0)) * 0.03
                    - F.coalesce(F.col("overdue_tradelines"), F.lit(0)) * 0.045
                    - F.when(F.col("product_code") == "CC", 0.11).otherwise(0.0)
                    - F.when(F.col("product_code") == "PL", 0.06).otherwise(0.0)
                    - F.when(F.col("segment") == "MASS", 0.07).otherwise(0.0)
                    + F.when(F.col("segment") == "AFFLUENT", 0.09).otherwise(0.0)
                    + F.when(F.col("channel").isin("TELE", "FIELD"), 0.05).otherwise(0.0)
                    - F.when(F.col("anom_diwali_bounce_eligible"), 0.08).otherwise(0.0)
                    - F.when(F.col("anom_broken_ptp_field"), 0.05).otherwise(0.0)
                    + (_noise01(F.col("account_id"), F.col("attempt_ts").cast("string"), "keep_n") - 0.5)
                    * 0.05,
                ),
            ),
        )
        .withColumn(
            "kept_flag",
            # Planted anomaly: TEAM_WEST_02 kept ≈ 18.6% (hash threshold), peers use keep_score
            F.when(
                F.col("assigned_team") == "TEAM_WEST_02",
                (F.abs(F.hash("account_id", F.col("attempt_ts").cast("string"), F.lit("west02"))) % 1000)
                < 186,
            ).otherwise(
                _noise01(F.col("account_id"), F.col("attempt_ts").cast("string"), "kept_draw")
                < F.col("keep_score")
            ),
        )
        .withColumn(
            "outcome",
            F.when(F.col("kept_flag"), F.lit("KEPT")).otherwise(F.lit("BROKEN")),
        )
        .select(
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
    )
    return ptp


# Legal transition graphs
SARFAESI = ["DEMAND_13_2", "POSSESSION_13_4", "SALE_NOTICE", "SALE_COMPLETED"]
DRT = ["FILED", "HEARING", "ORDER", "EXECUTION"]
LOK = ["REFERRED", "SITTING", "AWARD_CONSENT"]


def gen_legal(spark, accounts: DataFrame, cfg) -> tuple[DataFrame, DataFrame]:
    # ~4000 cases from NPA-ish secured / MSME pocket
    candidates = (
        accounts.where(F.col("secured_flag") | (F.col("product_code").isin("MSME", "PL")))
        .withColumn("u", (F.abs(F.hash("account_idx", F.lit("legal"))) % 1000) / F.lit(1000.0))
        .where(F.col("u") < 0.12)  # ~12% of eligible ≈ 3.5k-5k
        .drop("u")
    )
    cases = (
        candidates.withColumn("case_idx", F.monotonically_increasing_id())
        .withColumn("case_id", F.format_string("LEG-%07d", F.col("case_idx") + 1))
        .withColumn(
            "process",
            F.when(F.col("product_code").isin("HL", "AL", "GL") & F.col("secured_flag"), F.lit("SARFAESI"))
            .when(
                (F.col("circle") == "WEST")
                & (F.col("product_code").isin("MSME", "PL"))
                & ((F.abs(F.hash("account_idx", F.lit("lok"))) % 100) < 35),
                F.lit("LOK_ADALAT"),
            )
            .when((F.abs(F.hash("account_idx", F.lit("drt"))) % 100) < 25, F.lit("DRT"))
            .otherwise(F.lit("SARFAESI")),
        )
        .withColumn(
            "filed_on",
            F.date_sub(F.lit(AS_OF.isoformat()), (F.abs(F.hash("account_idx", F.lit("filed"))) % 300) + 10),
        )
        .withColumn(
            "status",
            F.when((F.abs(F.hash("account_idx", F.lit("st"))) % 100) < 70, F.lit("OPEN")).otherwise(
                F.lit("CLOSED")
            ),
        )
    )

    # Stage depth 1..len(stages). Lok Adalat WEST settle cluster: force full path to AWARD_CONSENT.
    cases = cases.withColumn(
        "depth",
        F.when(F.col("process") == "LOK_ADALAT", F.lit(3))
        .when(F.col("process") == "DRT", 1 + (F.abs(F.hash("account_idx", F.lit("depth"))) % 4))
        .otherwise(1 + (F.abs(F.hash("account_idx", F.lit("depth"))) % 4)),
    )

    # Build events by unioning process-specific expansions
    def expand(process_name, stages):
        c = cases.where(F.col("process") == process_name)
        idx = spark.range(0, len(stages)).withColumnRenamed("id", "stage_ord")
        stage_map = spark.createDataFrame(
            [(i, stages[i], stages[i - 1] if i > 0 else "NONE") for i in range(len(stages))],
            "stage_ord long, to_stage string, from_stage string",
        )
        e = c.crossJoin(idx).where(F.col("stage_ord") < F.col("depth")).join(stage_map, "stage_ord", "inner")
        e = (
            e.withColumn(
                "event_ts",
                F.to_timestamp(
                    F.date_add(
                        F.col("filed_on"),
                        (F.col("stage_ord") * 21 + (F.abs(F.hash("case_id")) % 7)).cast("int"),
                    )
                ),
            )
            .withColumn(
                "actor_role",
                F.when(F.col("stage_ord") == 0, F.lit("LEGAL_OPS"))
                .when(F.col("to_stage").isin("HEARING", "SITTING"), F.lit("COUNSEL"))
                .otherwise(F.lit("RECOVERY_OFFICER")),
            )
            .withColumn(
                "document_type",
                F.when(F.col("to_stage") == "DEMAND_13_2", F.lit("SARFAESI_13_2_NOTICE"))
                .when(F.col("to_stage") == "POSSESSION_13_4", F.lit("SARFAESI_13_4_NOTICE"))
                .when(F.col("to_stage") == "SALE_NOTICE", F.lit("AUCTION_NOTICE"))
                .when(F.col("to_stage") == "AWARD_CONSENT", F.lit("LOK_ADALAT_AWARD"))
                .when(F.col("to_stage") == "FILED", F.lit("DRT_APPLICATION"))
                .otherwise(F.lit("INTERNAL_NOTE")),
            )
            .withColumn("amount_claimed", F.round(F.col("sanctioned_amount") * 0.7, 2))
            .withColumn(
                "amount_settled",
                F.when(
                    F.col("to_stage") == "AWARD_CONSENT",
                    F.round(F.col("amount_claimed") * 0.55, 2),
                ).otherwise(F.lit(None).cast("double")),
            )
            .withColumn("event_id", F.format_string("LEV-%s-%d", F.col("case_id"), F.col("stage_ord")))
        )
        return e.select(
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

    events = expand("SARFAESI", SARFAESI).unionByName(expand("DRT", DRT)).unionByName(expand("LOK_ADALAT", LOK))

    # Lok Adalat settle cluster anomaly: force AWARD_CONSENT settled in WEST circle
    # (already biased above)

    # current stage = max stage_ord event
    w = Window.partitionBy("case_id").orderBy(F.col("event_ts").desc())
    current = (
        events.withColumn("rn", F.row_number().over(w))
        .where(F.col("rn") == 1)
        .select(
            F.col("case_id"),
            F.col("to_stage").alias("current_stage"),
            F.col("amount_settled").alias("latest_settled"),
        )
    )
    case_out = (
        cases.join(current, "case_id", "left")
        .withColumn(
            "status",
            F.when(F.col("current_stage").isin("SALE_COMPLETED", "EXECUTION", "AWARD_CONSENT"), F.lit("CLOSED")).otherwise(
                F.col("status")
            ),
        )
        .select(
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
        )
    )
    return case_out, events


def gen_nach_bounces(spark, accounts: DataFrame) -> DataFrame:
    # Diwali NACH bounce spike MH/GJ CC/PL
    elig = accounts.where(F.col("anom_diwali_bounce_eligible") & F.col("state_code").isin("MH", "GJ"))
    days = spark.createDataFrame(
        [(d.isoformat(),) for d in [AS_OF.replace(month=10, day=20) + timedelta(days=i) for i in range(0, 25)]],
        "bounce_date string",
    ).withColumn("bounce_date", F.to_date("bounce_date"))
    # filter to Oct 20 - Nov 14 2025 window conceptually
    grid = elig.crossJoin(days).where(
        (F.abs(F.hash("account_idx", F.col("bounce_date").cast("string"), F.lit("nach"))) % 100) < 28
    )
    return grid.select(
        F.format_string("NACH-%s-%s", F.col("account_id"), F.date_format("bounce_date", "yyyyMMdd")).alias(
            "bounce_id"
        ),
        "account_id",
        "product_code",
        "state_code",
        "bounce_date",
        F.lit("INSUFFICIENT_FUNDS").alias("reason_code"),
        F.round(F.col("sanctioned_amount") * 0.03, 2).alias("bounce_amount"),
    )


def write_ref_data(spark, cfg):
    ref_rbi = [
        ("CALL_WINDOW", "Calls only 08:00–19:00 IST", "en"),
        ("NO_HARASSMENT", "No harassment lexicon in scripts", "en"),
        ("RPC_REQUIRED", "RPC required before sensitive disclosure", "en"),
        ("LANGUAGE_HONOR", "Honor language preference en/hi/ta", "en"),
        ("TEMPLATE_ONLY", "Legal drafts from template bank only", "en"),
        ("CALL_WINDOW", "कॉल केवल 08:00–19:00 IST", "hi"),
        ("CALL_WINDOW", "அழைப்புகள் 08:00–19:00 IST மட்டும்", "ta"),
    ]
    spark.createDataFrame(ref_rbi, "rule_code string, rule_text string, language string").write.mode(
        "overwrite"
    ).parquet(f"{cfg['volumes']['ref_rbi']}/fair_practices")

    notices = [
        ("SARFAESI_13_2", "en", "Demand notice under Section 13(2) of SARFAESI Act (synthetic template)."),
        ("SARFAESI_13_2", "hi", "SARFAESI अधिनियम धारा 13(2) के अंतर्गत मांग नोटिस (सिंथेटिक)।"),
        ("SARFAESI_13_2", "ta", "SARFAESI சட்டம் பிரிவு 13(2) கீழ் கோரிக்கை அறிவிப்பு (செயற்கை வார்ப்புரு)."),
        ("PTP_REMINDER", "en", "Friendly reminder of your promise-to-pay on {due_date}."),
        ("PTP_REMINDER", "hi", "आपके भुगतान वादा ({due_date}) का स्मरण।"),
        ("PTP_REMINDER", "ta", "உங்கள் செலுத்தல் வாக்குறுதி ({due_date}) நினைவூட்டல்."),
    ]
    spark.createDataFrame(notices, "template_code string, language string, body string").write.mode(
        "overwrite"
    ).parquet(f"{cfg['volumes']['ref_rbi']}/notice_templates")

    phrases = [
        ("greeting", "en", "Namaste, I am calling from Bharat Trust Bank collections."),
        ("greeting", "hi", "नमस्ते, मैं भारत ट्रस्ट बैंक कलेक्शंस से बात कर रहा/रही हूँ।"),
        ("greeting", "ta", "வணக்கம், நான் பாரத் டிரஸ்ட் வங்கி வசூல் பிரிவில் இருந்து அழைக்கிறேன்."),
        ("ptp_ask", "en", "Can we confirm a payment date that works for you this week?"),
        ("ptp_ask", "hi", "क्या हम इस सप्ताह के लिए एक भुगतान तिथि तय कर सकते हैं?"),
        ("ptp_ask", "ta", "இந்த வாரம் உங்களுக்கு ஏற்ற செலுத்தும் தேதியை உறுதிசெய்யலாமா?"),
        ("guardrail_after_hours", "en", "I cannot place a collection call after 19:00 IST."),
        ("guardrail_after_hours", "hi", "मैं 19:00 IST के बाद कलेक्शन कॉल नहीं कर सकता/सकती।"),
        ("guardrail_after_hours", "ta", "நான் 19:00 IST-க்குப் பிறகு வசூல் அழைப்பு செய்ய முடியாது."),
    ]
    spark.createDataFrame(phrases, "phrase_key string, language string, text string").write.mode(
        "overwrite"
    ).parquet(f"{cfg['volumes']['ref_i18n']}/phrase_bank")


def assert_legal_transitions(events: DataFrame) -> dict:
    allowed = {
        ("SARFAESI", "NONE", "DEMAND_13_2"),
        ("SARFAESI", "DEMAND_13_2", "POSSESSION_13_4"),
        ("SARFAESI", "POSSESSION_13_4", "SALE_NOTICE"),
        ("SARFAESI", "SALE_NOTICE", "SALE_COMPLETED"),
        ("DRT", "NONE", "FILED"),
        ("DRT", "FILED", "HEARING"),
        ("DRT", "HEARING", "ORDER"),
        ("DRT", "ORDER", "EXECUTION"),
        ("LOK_ADALAT", "NONE", "REFERRED"),
        ("LOK_ADALAT", "REFERRED", "SITTING"),
        ("LOK_ADALAT", "SITTING", "AWARD_CONSENT"),
    }
    rows = events.select("process", "from_stage", "to_stage").distinct().collect()
    bad = []
    for r in rows:
        if (r["process"], r["from_stage"], r["to_stage"]) not in allowed:
            bad.append((r["process"], r["from_stage"], r["to_stage"]))
    return {"ok": len(bad) == 0, "violations": bad, "distinct_transitions": len(rows)}


def main():
    global spark
    cfg = load_config()
    spark = get_spark()
    spark.conf.set("spark.sql.shuffle.partitions", "32")

    print("== generating customers ==")
    customers = gen_customers(spark, cfg)
    n_cust = write_parquet(customers, f"{cfg['volumes']['raw_lms']}/dim_customer")
    print("customers", n_cust)

    print("== generating accounts ==")
    # re-read for FK integrity without cache
    customers = spark.read.parquet(f"{cfg['volumes']['raw_lms']}/dim_customer")
    accounts = gen_accounts(spark, customers, cfg)
    n_acc = write_parquet(accounts, f"{cfg['volumes']['raw_lms']}/dim_account")
    print("accounts", n_acc)
    accounts = spark.read.parquet(f"{cfg['volumes']['raw_lms']}/dim_account")

    print("== generating dpd ==")
    dpd = gen_dpd(spark, accounts, cfg)
    n_dpd = write_parquet(dpd, f"{cfg['volumes']['raw_lms']}/fact_dpd_snapshot")
    print("dpd", n_dpd)

    print("== generating bureau ==")
    bureau = gen_bureau(spark, customers, cfg)
    n_bur = write_parquet(bureau, f"{cfg['volumes']['raw_bureau']}/fact_bureau_monthly")
    print("bureau", n_bur)

    print("== generating contacts ==")
    contacts = gen_contacts(spark, accounts, cfg)
    n_att = write_parquet(contacts, f"{cfg['volumes']['raw_channels']}/fact_contact_attempt")
    print("contacts", n_att)
    contacts = spark.read.parquet(f"{cfg['volumes']['raw_channels']}/fact_contact_attempt")

    print("== generating ptp ==")
    dpd_for_ptp = spark.read.parquet(f"{cfg['volumes']['raw_lms']}/fact_dpd_snapshot")
    bureau_for_ptp = spark.read.parquet(f"{cfg['volumes']['raw_bureau']}/fact_bureau_monthly")
    ptp = gen_ptp(spark, contacts, accounts, dpd_for_ptp, bureau_for_ptp)
    n_ptp = write_parquet(ptp, f"{cfg['volumes']['raw_channels']}/fact_ptp")
    print("ptp", n_ptp)

    print("== generating legal ==")
    cases, events = gen_legal(spark, accounts, cfg)
    n_cases = write_parquet(cases, f"{cfg['volumes']['raw_field_legal']}/fact_legal_case")
    n_events = write_parquet(events, f"{cfg['volumes']['raw_field_legal']}/fact_legal_stage_event")
    print("legal_cases", n_cases, "legal_events", n_events)
    events = spark.read.parquet(f"{cfg['volumes']['raw_field_legal']}/fact_legal_stage_event")
    legal_assert = assert_legal_transitions(events)
    print("legal_assert", legal_assert)

    print("== generating nach bounces ==")
    nach = gen_nach_bounces(spark, accounts)
    n_nach = write_parquet(nach, f"{cfg['volumes']['raw_channels']}/fact_nach_bounce")
    print("nach", n_nach)

    print("== ref data ==")
    write_ref_data(spark, cfg)

    # language mix check
    lang = (
        spark.read.parquet(f"{cfg['volumes']['raw_lms']}/dim_customer")
        .groupBy("language_pref")
        .count()
        .orderBy("language_pref")
        .collect()
    )
    lang_mix = {r["language_pref"]: r["count"] for r in lang}

    manifest = {
        "generated_at_utc": datetime.utcnow().isoformat() + "Z",
        "seed": cfg["seed"],
        "as_of": AS_OF.isoformat(),
        "bank": cfg.get("bank_name"),
        "counts": {
            "customers": n_cust,
            "accounts": n_acc,
            "dpd_snapshots": n_dpd,
            "bureau_monthly": n_bur,
            "contact_attempts": n_att,
            "ptps": n_ptp,
            "legal_cases": n_cases,
            "legal_stage_events": n_events,
            "nach_bounces": n_nach,
        },
        "language_mix": lang_mix,
        "legal_transition_assert": legal_assert,
        "anomalies": cfg.get("anomalies"),
        "account_tolerance_ok": abs(n_acc - int(cfg["n_accounts"])) <= int(cfg["n_accounts"]) * 0.02,
    }
    # write manifest as single-row json via spark
    spark.createDataFrame([(json.dumps(manifest),)], "manifest string").coalesce(1).write.mode(
        "overwrite"
    ).text(f"{cfg['volumes']['raw_lms']}/_manifest")
    print(json.dumps(manifest, indent=2))
    if not legal_assert["ok"]:
        raise SystemExit("Legal transition assert failed")
    if not manifest["account_tolerance_ok"]:
        raise SystemExit("Account count outside ±2% tolerance")
    print("DONE")


if __name__ == "__main__":
    main()
