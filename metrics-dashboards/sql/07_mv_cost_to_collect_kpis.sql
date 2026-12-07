CREATE OR REPLACE VIEW demo_collections_recovery.metrics.cost_to_collect_kpis
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: "(SELECT c.attempt_month AS metric_month, c.assigned_team, c.circle, c.state_code, c.channel, c.unit_cost_inr, c.attempt_id, CAST(NULL AS DOUBLE) AS recovered_amount, 'CONTACT' AS row_type FROM demo_collections_recovery.gold.helper_contact_cost c UNION ALL SELECT CAST(DATE_TRUNC('MONTH', p.ptp_date) AS DATE) AS metric_month, p.assigned_team, p.circle, p.state_code, CAST(NULL AS STRING) AS channel, 0.0 AS unit_cost_inr, p.ptp_id AS attempt_id, CASE WHEN p.kept_flag THEN CAST(p.ptp_amount AS DOUBLE) ELSE 0.0 END AS recovered_amount, 'PTP' AS row_type FROM demo_collections_recovery.gold.fact_ptp p)"
comment: "Cost to collect = contact channel spend / kept-PTP recovery; highlights expensive broken-PTP teams."
dimensions:
  - name: Metric Month
    expr: metric_month
  - name: Team
    expr: assigned_team
  - name: Circle
    expr: circle
  - name: State
    expr: state_code
  - name: Channel
    expr: channel
  - name: Row Type
    expr: row_type
measures:
  - name: Contact Spend INR
    expr: SUM(unit_cost_inr)
  - name: Recovered Amount
    expr: "SUM(COALESCE(recovered_amount, 0))"
  - name: Contact Rows
    expr: "COUNT(1) FILTER (WHERE row_type = 'CONTACT')"
  - name: PTP Rows
    expr: "COUNT(1) FILTER (WHERE row_type = 'PTP')"
  - name: Cost To Collect
    expr: "MEASURE(`Contact Spend INR`) / NULLIF(MEASURE(`Recovered Amount`), 0)"
$$;
