CREATE OR REPLACE VIEW demo_collections_recovery.metrics.nach_bounce_kpis
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: demo_collections_recovery.gold.fact_nach_bounce
comment: "NACH bounce metrics - Diwali MH/GJ CC+PL spike story beat."
dimensions:
  - name: Bounce Date
    expr: bounce_date
  - name: Bounce Week
    expr: "DATE_TRUNC('WEEK', bounce_date)"
  - name: Bounce Month
    expr: "DATE_TRUNC('MONTH', bounce_date)"
  - name: Product
    expr: product_code
  - name: State
    expr: state_code
  - name: Reason
    expr: reason_code
  - name: Diwali Story Cohort
    expr: "CASE WHEN state_code IN ('MH','GJ') AND product_code IN ('CC','PL') THEN 'MH_GJ_CC_PL' ELSE 'OTHER' END"
measures:
  - name: Bounce Count
    expr: COUNT(1)
  - name: Bounce Amount
    expr: SUM(bounce_amount)
  - name: Unique Accounts
    expr: COUNT(DISTINCT account_id)
  - name: Avg Bounce Amount
    expr: "MEASURE(`Bounce Amount`) / NULLIF(MEASURE(`Bounce Count`), 0)"
$$;
