CREATE OR REPLACE VIEW demo_collections_recovery.metrics.legal_funnel_kpis
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: demo_collections_recovery.gold.fact_legal_stage_event
comment: "Legal stage funnel - SARFAESI conversion and Lok Adalat WEST settle-cluster recovery."
dimensions:
  - name: Event Date
    expr: "CAST(DATE_TRUNC('DAY', event_ts) AS DATE)"
  - name: Event Month
    expr: "DATE_TRUNC('MONTH', event_ts)"
  - name: Process
    expr: process
  - name: From Stage
    expr: from_stage
  - name: To Stage
    expr: to_stage
  - name: Circle
    expr: circle
  - name: State
    expr: state_code
  - name: Product
    expr: product_code
  - name: Actor Role
    expr: actor_role
  - name: Document Type
    expr: document_type
measures:
  - name: Stage Events
    expr: COUNT(1)
  - name: Unique Cases
    expr: COUNT(DISTINCT case_id)
  - name: Amount Claimed
    expr: SUM(amount_claimed)
  - name: Amount Settled
    expr: "SUM(COALESCE(amount_settled, 0))"
  - name: Demand To Possession Events
    expr: "COUNT(1) FILTER (WHERE from_stage = 'DEMAND_13_2' AND to_stage = 'POSSESSION_13_4')"
  - name: Demand Exits
    expr: "COUNT(1) FILTER (WHERE from_stage = 'DEMAND_13_2')"
  - name: Lok Adalat Awards
    expr: "COUNT(1) FILTER (WHERE to_stage = 'AWARD_CONSENT')"
  - name: Lok Adalat Sittings
    expr: "COUNT(1) FILTER (WHERE to_stage = 'SITTING')"
  - name: Demand To Possession Rate
    expr: "MEASURE(`Demand To Possession Events`) / NULLIF(MEASURE(`Demand Exits`), 0)"
  - name: Lok Adalat Settle Rate
    expr: "MEASURE(`Lok Adalat Awards`) / NULLIF(MEASURE(`Lok Adalat Sittings`), 0)"
  - name: Recovery Rate
    expr: "MEASURE(`Amount Settled`) / NULLIF(MEASURE(`Amount Claimed`), 0)"
$$;
