#!/usr/bin/env python3
"""Build serialized_space JSON for Bharat Trust Bank Collections Genie Agent (M4)."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

OUT = Path(__file__).resolve().parent / "genie_agent.json"


def nid() -> str:
    return uuid.uuid4().hex


def col(
    name: str,
    *,
    description: list[str] | None = None,
    synonyms: list[str] | None = None,
    exclude: bool = False,
    entity: bool = False,
    format_assist: bool = False,
) -> dict:
    cfg: dict = {"column_name": name}
    if description:
        cfg["description"] = description
    if synonyms:
        cfg["synonyms"] = synonyms
    if exclude:
        cfg["exclude"] = True
    if entity:
        cfg["enable_entity_matching"] = True
    if format_assist:
        cfg["enable_format_assistance"] = True
    return cfg


def table(identifier: str, description: list[str], column_configs: list[dict]) -> dict:
    return {
        "identifier": identifier,
        "description": description,
        "column_configs": sorted(column_configs, key=lambda c: c["column_name"]),
    }


def metric_view(identifier: str, description: list[str]) -> dict:
    return {"identifier": identifier, "description": description}


SAMPLE_QUESTIONS = [
    # Bookmarked wow questions mapped to planted anomalies
    "Which circle has the highest GNPA percent as of the November 2025 month-end snapshot?",
    "What is the PTP kept rate for TEAM_WEST_02 compared with other field teams?",
    "How many VENDOR_OUTAGE contact attempts did VEND_NORTH_01 have?",
    "How many NACH bounces hit MH and GJ credit card and personal loan accounts during the Diwali window Oct–Nov 2025?",
    "For Maharashtra, what is the SMA-0 flow rate to worse buckets by product for October 2025 month-end transitions?",
    "How many Lok Adalat AWARD_CONSENT settlements are in WEST and what settled amount?",
    "Which KCC early-warning districts are tagged and how many accounts in each?",
    # Curated supporting questions
    "Break down SMA and NPA bucket account counts as of 2025-11-28 month-end.",
    "What is the SARFAESI demand notice (13/2) to possession (13/4) conversion rate?",
    "What is cost-to-collect for TEAM_WEST_02 versus peer teams?",
    "Show NPA percent and collection-efficiency proxy by circle for November 2025 month-end.",
    "How many legal cases are currently in DRT versus SARFAESI versus Lok Adalat?",
]

EXAMPLE_SQLS = [
    (
        "Which circle has the highest GNPA percent as of November 2025 month-end?",
        """SELECT `Circle`, MEASURE(`GNPA Percent`) AS gnpa_pct
FROM demo_collections_recovery.metrics.portfolio_kpis
WHERE `Snapshot Date` = DATE '2025-11-28'
GROUP BY ALL
ORDER BY gnpa_pct DESC""",
    ),
    (
        "What is the PTP kept rate by team?",
        """SELECT `Team`, MEASURE(`PTP Kept Rate`) AS kept_rate, MEASURE(`PTP Count`) AS ptp_count
FROM demo_collections_recovery.metrics.ptp_kpis
GROUP BY ALL
ORDER BY kept_rate ASC""",
    ),
    (
        "How many vendor outage attempts by vendor?",
        """SELECT `Vendor`, MEASURE(`Vendor Outage Count`) AS outage_count
FROM demo_collections_recovery.metrics.contact_ops_kpis
WHERE `Contact Result` = 'VENDOR_OUTAGE'
GROUP BY ALL
ORDER BY outage_count DESC""",
    ),
    (
        "NACH bounce count for Diwali MH/GJ CC+PL cohort?",
        """SELECT MEASURE(`Bounce Count`) AS bounce_count, MEASURE(`Bounce Amount`) AS bounce_amount
FROM demo_collections_recovery.metrics.nach_bounce_kpis
WHERE `Diwali Story Cohort` = 'MH_GJ_CC_PL'
  AND `Bounce Date` BETWEEN DATE '2025-10-01' AND DATE '2025-11-30'""",
    ),
    (
        "SMA-0 flow rate by product in Maharashtra for October 2025 transitions?",
        """SELECT `Product`, MEASURE(`Flow Rate SMA0`) AS sma0_flow_rate
FROM demo_collections_recovery.metrics.roll_flow_kpis
WHERE `From Month` = DATE '2025-10-28' AND `State` = 'MH'
GROUP BY ALL
ORDER BY sma0_flow_rate DESC""",
    ),
    (
        "Lok Adalat AWARD_CONSENT settlements by circle?",
        """SELECT `Circle`, MEASURE(`Lok Adalat Awards`) AS awards, MEASURE(`Amount Settled`) AS settled_amount
FROM demo_collections_recovery.metrics.legal_funnel_kpis
WHERE `To Stage` = 'AWARD_CONSENT'
GROUP BY ALL
ORDER BY awards DESC""",
    ),
    (
        "KCC early-warning district account counts?",
        """SELECT dim_account.kcc_ew_district, COUNT(*) AS account_count
FROM demo_collections_recovery.gold.dim_account AS dim_account
WHERE dim_account.kcc_ew_district IS NOT NULL
GROUP BY dim_account.kcc_ew_district
ORDER BY account_count DESC""",
    ),
    (
        "Month-end SMA/NPA bucket counts as of 2025-11-28?",
        """SELECT fact_dpd_snapshot.bucket, COUNT(DISTINCT fact_dpd_snapshot.account_id) AS accounts
FROM demo_collections_recovery.gold.fact_dpd_snapshot AS fact_dpd_snapshot
WHERE fact_dpd_snapshot.snapshot_grain = 'month_end'
  AND fact_dpd_snapshot.snapshot_date = DATE '2025-11-28'
GROUP BY fact_dpd_snapshot.bucket
ORDER BY accounts DESC""",
    ),
]

TEXT_INSTRUCTIONS = [
    "You are the Bharat Trust Bank (synthetic) Collections & Recovery Genie for Indian retail/MSME portfolios. Prefer Metric Views with MEASURE() for KPIs; use gold tables for account/legal detail and KCC early-warning districts.",
    "IRAC / asset quality vocabulary: CURRENT = standard; SMA-0 = 1–30 DPD special mention; SMA-1 = 31–60; SMA-2 = 61–90; NPA_SUBSTANDARD = >90 DPD (NPA). GNPA % = NPA outstanding / total outstanding principal. NPA % = NPA accounts / accounts. Collection-efficiency proxy = CURRENT outstanding / total outstanding. PCR is illustrative only.",
    "PTP = promise-to-pay. Kept Flag true = kept; false = broken. TEAM_WEST_02 is a planted broken-PTP anomaly (much lower kept rate than peers).",
    "Channels / ops: NACH = National Automated Clearing House mandate debit; bounce = failed auto-debit. Diwali story cohort = MH/GJ × CC/PL in Oct–Nov 2025 (dimension `Diwali Story Cohort` = MH_GJ_CC_PL). VENDOR_OUTAGE on VEND_NORTH_01 is a planted mid-Sep North vendor outage.",
    "Legal recovery: SARFAESI Act stages include DEMAND_13_2 (s.13(2) demand) and POSSESSION_13_4 (s.13(4) possession). DRT = Debt Recovery Tribunal. Lok Adalat = alternate dispute settlement; AWARD_CONSENT = consented award. WEST circle has a planted Lok Adalat settle cluster.",
    "Products: PL personal loan, CC credit card, HL home loan, AL auto, MSME, GL gold loan, KCC Kisan Credit Card / agri. KCC early-warning (EWS) districts are tagged on gold.dim_account.kcc_ew_district (AHMEDNAGAR, SOLAPUR).",
    "Circles: WEST, NORTH, EAST, SOUTH, TN_CIRCLE. States use ISO-like codes (MH Maharashtra, GJ Gujarat, etc.). Prefer month_end snapshot_grain for portfolio health; daily grain is for DPD>0 deep dives.",
    "Demo as-of date is 2025-11-28. Never return or ask for raw PII (customer_name, aadhaar_synth, pan_synth, phone_synth) — those columns are excluded from scope. Currency is INR. Data is fully synthetic for a non-commercial hackathon.",
]


def build() -> dict:
    tables = [
        table(
            "demo_collections_recovery.gold.dim_account",
            ["Current account dimension: product, team/agent, circle/state, KCC EWS district, planted anomaly flags."],
            [
                col("account_id", description=["Account primary key."]),
                col("customer_id", description=["FK to customer."]),
                col(
                    "product_code",
                    description=["Product code: PL, CC, HL, AL, MSME, GL, KCC."],
                    synonyms=["product", "loan type"],
                    entity=True,
                    format_assist=True,
                ),
                col("sanctioned_amount", description=["Sanctioned limit / loan amount INR."]),
                col("disbursed_on", description=["Disbursement date."]),
                col("secured_flag", description=["True if typically secured product."]),
                col(
                    "assigned_team",
                    description=["Field/tele collections team id, e.g. TEAM_WEST_02."],
                    synonyms=["team", "field team"],
                    entity=True,
                    format_assist=True,
                ),
                col("agent_id", description=["Assigned agent id."], synonyms=["agent"]),
                col(
                    "state_code",
                    description=["Indian state code, e.g. MH, GJ."],
                    synonyms=["state"],
                    entity=True,
                    format_assist=True,
                ),
                col(
                    "circle",
                    description=["Collections circle: WEST, NORTH, EAST, SOUTH, TN_CIRCLE."],
                    synonyms=["region", "zone"],
                    entity=True,
                    format_assist=True,
                ),
                col(
                    "language_pref",
                    description=["Preferred language en/hi/ta."],
                    synonyms=["language"],
                    entity=True,
                ),
                col("segment", description=["Customer segment."], entity=True),
                col(
                    "kcc_ew_district",
                    description=["KCC early-warning district tag (AHMEDNAGAR, SOLAPUR) when applicable."],
                    synonyms=["KCC EWS district", "early warning district", "KCC district"],
                    entity=True,
                    format_assist=True,
                ),
                col("anom_diwali_bounce_eligible", description=["Flag for Diwali NACH bounce story eligibility."]),
                col("anom_vendor_north", description=["Flag for North vendor-outage story accounts."]),
                col("anom_broken_ptp_field", description=["Flag for broken-PTP field team story accounts."]),
                col("__START_AT", exclude=True),
            ],
        ),
        table(
            "demo_collections_recovery.gold.dim_customer",
            [
                "Current customer dimension for geography/language/segment. Raw PII columns are excluded from Genie scope."
            ],
            [
                col("customer_id", description=["Customer primary key."]),
                col("customer_name", exclude=True),
                col("aadhaar_synth", exclude=True),
                col("pan_synth", exclude=True),
                col("phone_synth", exclude=True),
                col(
                    "language_pref",
                    description=["Preferred language en/hi/ta."],
                    synonyms=["language"],
                    entity=True,
                ),
                col("state_code", description=["State code."], synonyms=["state"], entity=True, format_assist=True),
                col("state_name", description=["State display name."]),
                col("circle", description=["Collections circle."], synonyms=["region"], entity=True, format_assist=True),
                col("segment", description=["Customer segment."], entity=True),
                col(
                    "kcc_ew_district",
                    description=["KCC early-warning district when tagged."],
                    synonyms=["KCC EWS district"],
                    entity=True,
                ),
                col("__START_AT", exclude=True),
            ],
        ),
        table(
            "demo_collections_recovery.gold.dim_product",
            ["Product reference: PL, CC, HL, AL, MSME, GL, KCC."],
            [
                col("product_code", description=["Product code."], entity=True, format_assist=True),
                col("product_name", description=["Product display name."]),
                col("secured_typical", description=["Typical secured flag for the product."]),
            ],
        ),
        table(
            "demo_collections_recovery.gold.fact_dpd_snapshot",
            [
                "DPD / bucket / outstanding snapshots. Use snapshot_grain='month_end' for portfolio; daily for delinquent deep dives."
            ],
            [
                col("account_id", description=["Account key."]),
                col("product_code", description=["Product."], entity=True, format_assist=True),
                col("state_code", description=["State."], entity=True, format_assist=True),
                col("circle", description=["Circle."], entity=True, format_assist=True),
                col("snapshot_date", description=["Snapshot as-of date."], synonyms=["as of date", "month end"]),
                col(
                    "snapshot_grain",
                    description=["month_end or daily."],
                    synonyms=["grain"],
                    entity=True,
                ),
                col("dpd", description=["Days past due."], synonyms=["days past due", "arrears days"]),
                col(
                    "bucket",
                    description=["IRAC bucket: CURRENT, SMA-0, SMA-1, SMA-2, NPA_SUBSTANDARD."],
                    synonyms=["SMA bucket", "asset class", "IRAC bucket"],
                    entity=True,
                    format_assist=True,
                ),
                col("os_principal", description=["Outstanding principal INR."], synonyms=["outstanding", "POS"]),
                col("os_interest", description=["Outstanding interest INR."]),
                col("npa_flag", description=["True when account is NPA."], synonyms=["NPA"]),
            ],
        ),
        table(
            "demo_collections_recovery.gold.fact_ptp",
            ["Promise-to-pay events with kept/broken outcome — surfaces TEAM_WEST_02 anomaly."],
            [
                col("ptp_id", description=["PTP id."]),
                col("account_id", description=["Account key."]),
                col("agent_id", description=["Agent."]),
                col(
                    "assigned_team",
                    description=["Team responsible for the PTP."],
                    synonyms=["team"],
                    entity=True,
                    format_assist=True,
                ),
                col("ptp_date", description=["Promise date."]),
                col("due_date", description=["Promise due date."]),
                col("ptp_amount", description=["Promised amount INR."], synonyms=["promise amount"]),
                col(
                    "kept_flag",
                    description=["True if PTP kept; false if broken."],
                    synonyms=["kept", "broken"],
                ),
                col("outcome", description=["Outcome label."], entity=True),
                col("circle", description=["Circle."], entity=True, format_assist=True),
                col("state_code", description=["State."], entity=True, format_assist=True),
            ],
        ),
        table(
            "demo_collections_recovery.gold.fact_nach_bounce",
            ["NACH bounce events — Diwali MH/GJ CC+PL spike."],
            [
                col("bounce_id", description=["Bounce id."]),
                col("account_id", description=["Account key."]),
                col("product_code", description=["Product."], entity=True, format_assist=True),
                col("state_code", description=["State."], entity=True, format_assist=True),
                col("bounce_date", description=["Bounce date."], synonyms=["NACH date"]),
                col("reason_code", description=["Bounce reason."], synonyms=["reason"], entity=True),
                col("bounce_amount", description=["Bounced amount INR."]),
            ],
        ),
        table(
            "demo_collections_recovery.gold.fact_contact_attempt",
            ["Contact attempts across channels/vendors — includes VEND_NORTH_01 outage rows."],
            [
                col("attempt_id", description=["Attempt id."]),
                col("account_id", description=["Account key."]),
                col("agent_id", description=["Agent."]),
                col("assigned_team", description=["Team."], entity=True, format_assist=True),
                col("channel", description=["Contact channel."], synonyms=["dialer channel"], entity=True),
                col("vendor_id", description=["Vendor id e.g. VEND_NORTH_01."], synonyms=["vendor"], entity=True, format_assist=True),
                col("attempt_ts", description=["Attempt timestamp."]),
                col("call_hour_ist", description=["Call hour in IST."]),
                col("language_pref", description=["Language."], entity=True),
                col("state_code", description=["State."], entity=True),
                col("circle", description=["Circle."], entity=True),
                col(
                    "contact_result",
                    description=["Result including VENDOR_OUTAGE, RPC, etc."],
                    synonyms=["result", "disposition"],
                    entity=True,
                    format_assist=True,
                ),
                col("product_code", description=["Product."], entity=True),
            ],
        ),
        table(
            "demo_collections_recovery.gold.fact_legal_case",
            ["Current legal case stage for SARFAESI / DRT / Lok Adalat."],
            [
                col("case_id", description=["Case id."]),
                col("account_id", description=["Account key."]),
                col(
                    "process",
                    description=["Legal process: SARFAESI, DRT, LOK_ADALAT."],
                    synonyms=["legal process", "forum"],
                    entity=True,
                    format_assist=True,
                ),
                col(
                    "current_stage",
                    description=["Current stage e.g. DEMAND_13_2, POSSESSION_13_4, AWARD_CONSENT, SITTING."],
                    synonyms=["stage", "legal stage"],
                    entity=True,
                    format_assist=True,
                ),
                col("filed_on", description=["Filing date."]),
                col("status", description=["Case status."], entity=True),
                col("secured_flag", description=["Secured collateral flag."]),
                col("product_code", description=["Product."], entity=True),
                col("state_code", description=["State."], entity=True),
                col("circle", description=["Circle."], entity=True, format_assist=True),
                col("sanctioned_amount", description=["Sanctioned amount INR."]),
                col("stage_effective_at", description=["When current stage became effective."]),
            ],
        ),
        table(
            "demo_collections_recovery.gold.fact_legal_stage_event",
            ["Legal stage transition events including Lok Adalat awards and SARFAESI conversions."],
            [
                col("event_id", description=["Event id."]),
                col("case_id", description=["Case id."]),
                col("account_id", description=["Account key."]),
                col("process", description=["SARFAESI / DRT / LOK_ADALAT."], entity=True, format_assist=True),
                col("from_stage", description=["Prior stage."], entity=True),
                col("to_stage", description=["New stage."], synonyms=["to stage", "award stage"], entity=True, format_assist=True),
                col("event_ts", description=["Event timestamp."]),
                col("actor_role", description=["Actor role."]),
                col("document_type", description=["Document type."]),
                col("amount_claimed", description=["Claimed amount INR."]),
                col("amount_settled", description=["Settled amount INR."], synonyms=["settlement amount"]),
                col("circle", description=["Circle."], entity=True, format_assist=True),
                col("state_code", description=["State."], entity=True),
                col("product_code", description=["Product."], entity=True),
            ],
        ),
        table(
            "demo_collections_recovery.gold.helper_roll_transitions",
            ["Consecutive month-end bucket transitions for roll/flow/cure analysis."],
            [
                col("account_id", description=["Account key."]),
                col("product_code", description=["Product."], entity=True, format_assist=True),
                col("state_code", description=["State."], entity=True, format_assist=True),
                col("circle", description=["Circle."], entity=True),
                col("from_month", description=["From month-end snapshot date."]),
                col("to_month", description=["To month-end snapshot date."]),
                col("from_bucket", description=["Prior IRAC bucket."], entity=True),
                col("to_bucket", description=["Next IRAC bucket."], entity=True),
                col("from_rank", exclude=True),
                col("to_rank", exclude=True),
                col("from_os_principal", description=["Prior outstanding principal."]),
                col("to_os_principal", description=["Next outstanding principal."]),
                col("from_npa", description=["Prior NPA flag."]),
                col("to_npa", description=["Next NPA flag."]),
                col("rolled_flag", description=["1 if rolled to worse bucket."]),
                col("cured_flag", description=["1 if cured to better bucket."]),
                col("stayed_flag", description=["1 if stayed."]),
                col("sma0_rolled_flag", description=["1 if SMA-0 rolled worse."]),
                col("was_sma0_flag", description=["1 if from bucket was SMA-0."]),
                col("sma1_rolled_flag", description=["1 if SMA-1 rolled worse."]),
                col("was_sma1_flag", description=["1 if from bucket was SMA-1."]),
            ],
        ),
    ]

    metric_views = [
        metric_view(
            "demo_collections_recovery.metrics.portfolio_kpis",
            ["Portfolio health KPIs from month-end DPD: GNPA%, NPA%, outstanding, collection-efficiency proxy, illustrative PCR."],
        ),
        metric_view(
            "demo_collections_recovery.metrics.ptp_kpis",
            ["PTP kept/broken rates and amounts by team/circle — TEAM_WEST_02 anomaly."],
        ),
        metric_view(
            "demo_collections_recovery.metrics.contact_ops_kpis",
            ["Contact ops: RPC rate, vendor outage counts, agent productivity, channel spend."],
        ),
        metric_view(
            "demo_collections_recovery.metrics.nach_bounce_kpis",
            ["NACH bounce counts/amounts including Diwali MH_GJ_CC_PL cohort dimension."],
        ),
        metric_view(
            "demo_collections_recovery.metrics.legal_funnel_kpis",
            ["Legal funnel: SARFAESI demand→possession, Lok Adalat settle rate, recovery rate."],
        ),
        metric_view(
            "demo_collections_recovery.metrics.roll_flow_kpis",
            ["Roll / cure / SMA-0 & SMA-1 flow rates from consecutive month-end transitions."],
        ),
        metric_view(
            "demo_collections_recovery.metrics.cost_to_collect_kpis",
            ["Cost to collect: contact spend relative to kept-PTP recovery by team."],
        ),
    ]

    # Preserve sample-question UI order: pre-sort IDs then zip to questions in desired sequence
    q_ids = sorted(nid() for _ in SAMPLE_QUESTIONS)
    sample_questions = [{"id": i, "question": [q]} for i, q in zip(q_ids, SAMPLE_QUESTIONS)]

    example_question_sqls = sorted(
        [{"id": nid(), "question": [q], "sql": [s.strip()]} for q, s in EXAMPLE_SQLS],
        key=lambda x: x["id"],
    )

    join_specs = sorted(
        [
            {
                "id": nid(),
                "left": {
                    "identifier": "demo_collections_recovery.gold.dim_account",
                    "alias": "dim_account",
                },
                "right": {
                    "identifier": "demo_collections_recovery.gold.fact_dpd_snapshot",
                    "alias": "fact_dpd_snapshot",
                },
                "sql": [
                    "`dim_account`.`account_id` = `fact_dpd_snapshot`.`account_id`",
                    "--rt=FROM_RELATIONSHIP_TYPE_ONE_TO_MANY--",
                ],
            },
            {
                "id": nid(),
                "left": {
                    "identifier": "demo_collections_recovery.gold.dim_account",
                    "alias": "dim_account",
                },
                "right": {
                    "identifier": "demo_collections_recovery.gold.fact_ptp",
                    "alias": "fact_ptp",
                },
                "sql": [
                    "`dim_account`.`account_id` = `fact_ptp`.`account_id`",
                    "--rt=FROM_RELATIONSHIP_TYPE_ONE_TO_MANY--",
                ],
            },
            {
                "id": nid(),
                "left": {
                    "identifier": "demo_collections_recovery.gold.dim_customer",
                    "alias": "dim_customer",
                },
                "right": {
                    "identifier": "demo_collections_recovery.gold.dim_account",
                    "alias": "dim_account",
                },
                "sql": [
                    "`dim_customer`.`customer_id` = `dim_account`.`customer_id`",
                    "--rt=FROM_RELATIONSHIP_TYPE_ONE_TO_MANY--",
                ],
            },
            {
                "id": nid(),
                "left": {
                    "identifier": "demo_collections_recovery.gold.fact_legal_case",
                    "alias": "fact_legal_case",
                },
                "right": {
                    "identifier": "demo_collections_recovery.gold.fact_legal_stage_event",
                    "alias": "fact_legal_stage_event",
                },
                "sql": [
                    "`fact_legal_case`.`case_id` = `fact_legal_stage_event`.`case_id`",
                    "--rt=FROM_RELATIONSHIP_TYPE_ONE_TO_MANY--",
                ],
            },
        ],
        key=lambda x: x["id"],
    )

    payload = {
        "version": 2,
        "config": {"sample_questions": sample_questions},
        "data_sources": {
            "tables": sorted(tables, key=lambda t: t["identifier"]),
            "metric_views": sorted(metric_views, key=lambda m: m["identifier"]),
        },
        "instructions": {
            "example_question_sqls": example_question_sqls,
            "text_instructions": [{"id": nid(), "content": TEXT_INSTRUCTIONS}],
            "join_specs": join_specs,
        },
    }
    return payload


def main() -> None:
    payload = build()
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")
    print(
        f"tables={len(payload['data_sources']['tables'])} "
        f"metric_views={len(payload['data_sources']['metric_views'])} "
        f"sample_questions={len(payload['config']['sample_questions'])} "
        f"example_sqls={len(payload['instructions']['example_question_sqls'])}"
    )


if __name__ == "__main__":
    main()
