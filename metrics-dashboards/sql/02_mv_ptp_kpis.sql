CREATE OR REPLACE VIEW demo_collections_recovery.metrics.ptp_kpis
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: demo_collections_recovery.gold.fact_ptp
comment: "PTP kept/broken performance by team, circle, and state - surfaces TEAM_WEST_02 broken-PTP anomaly."
dimensions:
  - name: PTP Date
    expr: ptp_date
  - name: PTP Month
    expr: "DATE_TRUNC('MONTH', ptp_date)"
  - name: Due Date
    expr: due_date
  - name: Team
    expr: assigned_team
  - name: Agent
    expr: agent_id
  - name: Circle
    expr: circle
  - name: State
    expr: state_code
  - name: Outcome
    expr: outcome
  - name: Kept Flag
    expr: kept_flag
measures:
  - name: PTP Count
    expr: COUNT(1)
  - name: Kept Count
    expr: "COUNT(1) FILTER (WHERE kept_flag = true)"
  - name: Broken Count
    expr: "COUNT(1) FILTER (WHERE kept_flag = false)"
  - name: PTP Amount
    expr: SUM(ptp_amount)
  - name: Kept Amount
    expr: "SUM(ptp_amount) FILTER (WHERE kept_flag = true)"
  - name: Broken Amount
    expr: "SUM(ptp_amount) FILTER (WHERE kept_flag = false)"
  - name: PTP Kept Rate
    expr: "MEASURE(`Kept Count`) / NULLIF(MEASURE(`PTP Count`), 0)"
  - name: Resolution Rate
    expr: "MEASURE(`Kept Amount`) / NULLIF(MEASURE(`PTP Amount`), 0)"
  - name: Unique Accounts
    expr: COUNT(DISTINCT account_id)
$$;
