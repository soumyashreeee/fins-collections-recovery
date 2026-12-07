"""M7 Collections Copilot configuration (Free Edition)."""

from __future__ import annotations

import os

CATALOG = "demo_collections_recovery"
SCHEMA_APP = f"{CATALOG}.app"
SCHEMA_GOLD = f"{CATALOG}.gold"
SCHEMA_GOV = f"{CATALOG}.governance_demo"

WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "c51274e45c15c41f")
AS_OF_DATE = "2025-11-28"

# Pay-per-token Foundation Model API (no custom GPU serving on Free Edition).
# Verified READY in this workspace; multilingual chat + tool calling.
DEFAULT_FM_ENDPOINT = os.environ.get(
    "COLLECTIONS_COPILOT_FM_ENDPOINT",
    "databricks-meta-llama-3-3-70b-instruct",
)
DEFAULT_FM_MODEL = os.environ.get(
    "COLLECTIONS_COPILOT_FM_MODEL",
    "databricks-meta-llama-3-3-70b-instruct",
)

MLFLOW_EXPERIMENT_PATH = os.environ.get(
    "COLLECTIONS_COPILOT_EXPERIMENT",
    "/Users/soumyashree.patra@gmail.com/collections-recovery-demo/m7_copilot",
)

# Agent persona circles (matches M5 row_filter_agent_circle demo mapping).
AGENT_ALLOWED_CIRCLES = ("WEST", "TN_CIRCLE")

# RBI fair-practices (simplified demo rules).
CALL_WINDOW_START_HOUR_IST = 8
CALL_WINDOW_END_HOUR_IST = 19

# Simplified Indian bank holidays (IST dates) — not full RBI master.
BANK_HOLIDAYS_IST = {
    "2025-01-26",  # Republic Day
    "2025-03-14",  # Holi (approx demo)
    "2025-08-15",  # Independence Day
    "2025-10-02",  # Gandhi Jayanti
    "2025-10-20",  # Diwali (approx demo)
    "2025-10-21",
    "2025-10-22",
    "2025-12-25",  # Christmas
}

HARASSMENT_LEXICON = (
    "harass",
    "threaten",
    "threat",
    "shame",
    "blackmail",
    "arrest you tonight",
    "break your legs",
    "publish your name",
    "tell your neighbours",
    "tell your neighbors",
    "third party",
    "third-party",
    "employer",
    "गाँव में नाम",
    "पड़ोसियों को बता",
    "धमक",
    "அண்டை வீட்டு",
    "மிரட்ட",
)

VOLUME_PHRASE_BANK = "/Volumes/demo_collections_recovery/bronze/ref_i18n/phrase_bank"
VOLUME_NOTICE_TEMPLATES = "/Volumes/demo_collections_recovery/bronze/ref_rbi/notice_templates"
VOLUME_FAIR_PRACTICES = "/Volumes/demo_collections_recovery/bronze/ref_rbi/fair_practices"

LEGAL_TRANSITIONS = {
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

NOTICE_TEMPLATE_CODES = {
    "SARFAESI_13_2",
    "SARFAESI_13_4",
    "PTP_REMINDER",
    "PAYMENT_REMINDER",
    "LEGAL_ADVISORY",
}
