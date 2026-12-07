-- M3 helpers: pre-aggregations to keep 2X-Small warehouse queries light.
-- Catalog: demo_collections_recovery

CREATE OR REPLACE TABLE demo_collections_recovery.gold.helper_roll_transitions AS
WITH me AS (
  SELECT
    account_id,
    product_code,
    state_code,
    circle,
    snapshot_date,
    bucket,
    dpd,
    os_principal,
    npa_flag,
    CASE bucket
      WHEN 'CURRENT' THEN 0
      WHEN 'SMA-0' THEN 1
      WHEN 'SMA-1' THEN 2
      WHEN 'SMA-2' THEN 3
      WHEN 'NPA_SUBSTANDARD' THEN 4
      ELSE 9
    END AS bucket_rank
  FROM demo_collections_recovery.gold.fact_dpd_snapshot
  WHERE snapshot_grain = 'month_end'
)
SELECT
  a.account_id,
  a.product_code,
  a.state_code,
  a.circle,
  a.snapshot_date AS from_month,
  b.snapshot_date AS to_month,
  a.bucket AS from_bucket,
  b.bucket AS to_bucket,
  a.bucket_rank AS from_rank,
  b.bucket_rank AS to_rank,
  a.os_principal AS from_os_principal,
  b.os_principal AS to_os_principal,
  a.npa_flag AS from_npa,
  b.npa_flag AS to_npa,
  CASE WHEN b.bucket_rank > a.bucket_rank THEN 1 ELSE 0 END AS rolled_flag,
  CASE WHEN b.bucket_rank < a.bucket_rank THEN 1 ELSE 0 END AS cured_flag,
  CASE WHEN b.bucket_rank = a.bucket_rank THEN 1 ELSE 0 END AS stayed_flag,
  CASE
    WHEN a.bucket = 'SMA-0' AND b.bucket_rank > a.bucket_rank THEN 1
    ELSE 0
  END AS sma0_rolled_flag,
  CASE WHEN a.bucket = 'SMA-0' THEN 1 ELSE 0 END AS was_sma0_flag,
  CASE
    WHEN a.bucket = 'SMA-1' AND b.bucket_rank > a.bucket_rank THEN 1
    ELSE 0
  END AS sma1_rolled_flag,
  CASE WHEN a.bucket = 'SMA-1' THEN 1 ELSE 0 END AS was_sma1_flag
FROM me a
INNER JOIN me b
  ON a.account_id = b.account_id
 AND b.snapshot_date = add_months(a.snapshot_date, 1);

CREATE OR REPLACE TABLE demo_collections_recovery.gold.helper_contact_cost AS
SELECT
  attempt_id,
  account_id,
  agent_id,
  assigned_team,
  channel,
  vendor_id,
  attempt_ts,
  CAST(DATE_TRUNC('DAY', attempt_ts) AS DATE) AS attempt_date,
  CAST(DATE_TRUNC('MONTH', attempt_ts) AS DATE) AS attempt_month,
  call_hour_ist,
  language_pref,
  state_code,
  circle,
  contact_result,
  product_code,
  CASE channel
    WHEN 'TELE' THEN 25.0
    WHEN 'FIELD' THEN 150.0
    WHEN 'SMS' THEN 2.0
    WHEN 'IVR' THEN 5.0
    WHEN 'WHATSAPP' THEN 3.0
    ELSE 10.0
  END AS unit_cost_inr,
  CASE
    WHEN contact_result IN ('RPC', 'PTP', 'PROMISE_PARTIAL', 'REFUSED') THEN 1
    ELSE 0
  END AS rpc_flag,
  CASE WHEN contact_result = 'VENDOR_OUTAGE' THEN 1 ELSE 0 END AS vendor_outage_flag,
  CASE
    WHEN contact_result IN ('RPC', 'PTP', 'PROMISE_PARTIAL') THEN 1
    ELSE 0
  END AS meaningful_contact_flag
FROM demo_collections_recovery.gold.fact_contact_attempt;
