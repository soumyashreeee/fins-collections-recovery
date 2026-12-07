CREATE OR REPLACE VIEW demo_collections_recovery.metrics.portfolio_kpis
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: demo_collections_recovery.gold.fact_dpd_snapshot
filter: "snapshot_grain = 'month_end'"
comment: "Portfolio health - NPA/GNPA, outstanding, illustrative PCR and collection-efficiency proxy from month-end DPD."
dimensions:
  - name: Snapshot Date
    expr: snapshot_date
  - name: Snapshot Month
    expr: "DATE_TRUNC('MONTH', snapshot_date)"
  - name: Product
    expr: product_code
  - name: State
    expr: state_code
  - name: Circle
    expr: circle
  - name: Bucket
    expr: bucket
  - name: NPA Flag
    expr: npa_flag
measures:
  - name: Account Count
    expr: COUNT(DISTINCT account_id)
  - name: Snapshot Rows
    expr: COUNT(1)
  - name: Outstanding Principal
    expr: SUM(os_principal)
  - name: Outstanding Interest
    expr: SUM(os_interest)
  - name: NPA Accounts
    expr: "COUNT(DISTINCT account_id) FILTER (WHERE npa_flag = true)"
  - name: NPA Outstanding
    expr: "SUM(os_principal) FILTER (WHERE npa_flag = true)"
  - name: Delinquent Outstanding
    expr: "SUM(os_principal) FILTER (WHERE bucket <> 'CURRENT')"
  - name: Current Outstanding
    expr: "SUM(os_principal) FILTER (WHERE bucket = 'CURRENT')"
  - name: Illustrative Provisions
    expr: "SUM(CASE bucket WHEN 'NPA_SUBSTANDARD' THEN os_principal * 0.25 WHEN 'SMA-2' THEN os_principal * 0.10 WHEN 'SMA-1' THEN os_principal * 0.05 WHEN 'SMA-0' THEN os_principal * 0.02 ELSE 0 END)"
  - name: NPA Percent
    expr: "MEASURE(`NPA Accounts`) / NULLIF(MEASURE(`Account Count`), 0)"
  - name: GNPA Percent
    expr: "MEASURE(`NPA Outstanding`) / NULLIF(MEASURE(`Outstanding Principal`), 0)"
  - name: PCR Illustrative
    expr: "MEASURE(`Illustrative Provisions`) / NULLIF(MEASURE(`NPA Outstanding`), 0)"
  - name: Collection Efficiency Proxy
    expr: "MEASURE(`Current Outstanding`) / NULLIF(MEASURE(`Outstanding Principal`), 0)"
$$;
