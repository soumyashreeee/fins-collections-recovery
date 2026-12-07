"""App configuration."""

from __future__ import annotations

import os

CATALOG = "demo_collections_recovery"
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "c51274e45c15c41f")
AS_OF_DATE = "2025-11-28"
LAKEBASE_ENDPOINT = os.environ.get(
    "LAKEBASE_ENDPOINT",
    "projects/demo-collections-lb/branches/production/endpoints/primary",
)
PGHOST = os.environ.get(
    "PGHOST",
    "ep-round-hall-d892xc17.database.us-east-2.cloud.databricks.com",
)
PGDATABASE = os.environ.get("PGDATABASE", "databricks_postgres")
PGPORT = int(os.environ.get("PGPORT", "5432"))
LB_PING_TIMEOUT_S = float(os.environ.get("LB_PING_TIMEOUT_S", "4.0"))
AGENT_ALLOWED_CIRCLES = ("WEST", "TN_CIRCLE")

PERSONAS = {
    "agent": {
        "id": "agent",
        "label": "Field / Tele Agent",
        "group": "grp_field_tele_agent",
        "pii": "masked",
        "scope": "WEST + TN_CIRCLE",
    },
    "manager": {
        "id": "manager",
        "label": "Collections Manager",
        "group": "grp_collections_manager",
        "pii": "masked",
        "scope": "All circles",
    },
    "compliance": {
        "id": "compliance",
        "label": "Compliance / Audit",
        "group": "grp_compliance_audit",
        "pii": "unmasked",
        "scope": "All rows + full PII",
    },
    "executive": {
        "id": "executive",
        "label": "Executive / Analyst",
        "group": "grp_executive_analyst",
        "pii": "masked+initials",
        "scope": "Portfolio KPIs + masked detail",
    },
}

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

LEGAL_STAGES = {
    "SARFAESI": ["DEMAND_13_2", "POSSESSION_13_4", "SALE_NOTICE", "SALE_COMPLETED"],
    "DRT": ["FILED", "HEARING", "ORDER", "EXECUTION"],
    "LOK_ADALAT": ["REFERRED", "SITTING", "AWARD_CONSENT"],
}
