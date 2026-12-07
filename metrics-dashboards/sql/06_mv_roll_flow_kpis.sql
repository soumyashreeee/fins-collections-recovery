CREATE OR REPLACE VIEW demo_collections_recovery.metrics.roll_flow_kpis
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: demo_collections_recovery.gold.helper_roll_transitions
comment: "Bucket roll / flow / cure rates from consecutive month-end DPD snapshots."
dimensions:
  - name: From Month
    expr: from_month
  - name: To Month
    expr: to_month
  - name: From Bucket
    expr: from_bucket
  - name: To Bucket
    expr: to_bucket
  - name: Product
    expr: product_code
  - name: State
    expr: state_code
  - name: Circle
    expr: circle
measures:
  - name: Transition Accounts
    expr: COUNT(1)
  - name: Rolled Accounts
    expr: SUM(rolled_flag)
  - name: Cured Accounts
    expr: SUM(cured_flag)
  - name: Stayed Accounts
    expr: SUM(stayed_flag)
  - name: SMA0 Base
    expr: SUM(was_sma0_flag)
  - name: SMA0 Rolled
    expr: SUM(sma0_rolled_flag)
  - name: SMA1 Base
    expr: SUM(was_sma1_flag)
  - name: SMA1 Rolled
    expr: SUM(sma1_rolled_flag)
  - name: From Outstanding
    expr: SUM(from_os_principal)
  - name: Roll Rate
    expr: "MEASURE(`Rolled Accounts`) / NULLIF(MEASURE(`Transition Accounts`), 0)"
  - name: Cure Rate
    expr: "MEASURE(`Cured Accounts`) / NULLIF(MEASURE(`Transition Accounts`), 0)"
  - name: Flow Rate SMA0
    expr: "MEASURE(`SMA0 Rolled`) / NULLIF(MEASURE(`SMA0 Base`), 0)"
  - name: Flow Rate SMA1
    expr: "MEASURE(`SMA1 Rolled`) / NULLIF(MEASURE(`SMA1 Base`), 0)"
$$;
