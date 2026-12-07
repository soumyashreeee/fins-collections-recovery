-- M5: App-facing secured views (dynamic masking + row filters).
-- These views enforce persona logic even for the catalog owner (unlike UC MASK policies, which owners bypass).

CREATE SCHEMA IF NOT EXISTS demo_collections_recovery.app
COMMENT 'Secured views for App / personas';

-- Action log stub for grant matrix (M writes from agent/manager/app)
CREATE TABLE IF NOT EXISTS demo_collections_recovery.gold.action_log (
  action_id STRING,
  account_id STRING,
  actor_user STRING,
  actor_persona STRING,
  action_type STRING,
  action_payload STRING,
  action_ts TIMESTAMP
) USING DELTA
COMMENT 'App / agent action audit log (Lakebase async append target)';

-- Masked customer dim for ops personas
CREATE OR REPLACE VIEW demo_collections_recovery.app.v_customer AS
SELECT
  c.customer_id,
  demo_collections_recovery.governance_demo.mask_customer_name(c.customer_name) AS customer_name,
  demo_collections_recovery.governance_demo.mask_aadhaar(c.aadhaar_synth) AS aadhaar_synth,
  demo_collections_recovery.governance_demo.mask_pan(c.pan_synth) AS pan_synth,
  demo_collections_recovery.governance_demo.mask_phone(c.phone_synth) AS phone_synth,
  c.language_pref,
  c.state_code,
  c.state_name,
  c.circle,
  c.segment,
  c.kcc_ew_district
FROM demo_collections_recovery.gold.dim_customer c
WHERE demo_collections_recovery.governance_demo.row_filter_agent_circle(c.circle);

-- Compliance-only unmasked PII view (grants restricted to grp_compliance_audit)
CREATE OR REPLACE VIEW demo_collections_recovery.app.v_customer_pii AS
SELECT
  c.customer_id,
  c.customer_name,
  c.aadhaar_synth,
  c.pan_synth,
  c.phone_synth,
  c.language_pref,
  c.state_code,
  c.state_name,
  c.circle,
  c.segment,
  c.kcc_ew_district
FROM demo_collections_recovery.gold.dim_customer c;

-- Agent queue with team/circle row filter + masked customer PII
CREATE OR REPLACE VIEW demo_collections_recovery.app.v_agent_queue AS
SELECT
  a.account_id,
  a.customer_id,
  demo_collections_recovery.governance_demo.mask_customer_name(c.customer_name) AS customer_name,
  demo_collections_recovery.governance_demo.mask_phone(c.phone_synth) AS phone_synth,
  a.product_code,
  a.assigned_team,
  a.agent_id,
  a.state_code,
  a.circle,
  a.language_pref,
  a.segment,
  d.dpd,
  d.bucket,
  d.os_principal,
  d.os_interest,
  d.npa_flag,
  d.snapshot_date
FROM demo_collections_recovery.gold.dim_account a
INNER JOIN demo_collections_recovery.gold.dim_customer c
  ON a.customer_id = c.customer_id
LEFT JOIN demo_collections_recovery.gold.fact_dpd_snapshot d
  ON a.account_id = d.account_id
 AND d.snapshot_grain = 'month_end'
 AND d.snapshot_date = DATE '2025-11-28'
WHERE demo_collections_recovery.governance_demo.row_filter_agent_circle(a.circle)
  AND demo_collections_recovery.governance_demo.row_filter_agent_team(a.assigned_team);

-- Case 360: account + customer + latest legal stage (PII masked via UDFs)
CREATE OR REPLACE VIEW demo_collections_recovery.app.v_case_360 AS
SELECT
  a.account_id,
  a.customer_id,
  demo_collections_recovery.governance_demo.mask_customer_name(c.customer_name) AS customer_name,
  demo_collections_recovery.governance_demo.mask_aadhaar(c.aadhaar_synth) AS aadhaar_synth,
  demo_collections_recovery.governance_demo.mask_pan(c.pan_synth) AS pan_synth,
  demo_collections_recovery.governance_demo.mask_phone(c.phone_synth) AS phone_synth,
  a.product_code,
  a.sanctioned_amount,
  a.assigned_team,
  a.agent_id,
  a.state_code,
  a.circle,
  a.language_pref,
  a.segment,
  d.dpd,
  d.bucket,
  d.os_principal,
  d.os_interest,
  d.npa_flag,
  lc.case_id,
  lc.process AS legal_track,
  lc.current_stage AS legal_stage,
  lc.status AS legal_status
FROM demo_collections_recovery.gold.dim_account a
INNER JOIN demo_collections_recovery.gold.dim_customer c
  ON a.customer_id = c.customer_id
LEFT JOIN demo_collections_recovery.gold.fact_dpd_snapshot d
  ON a.account_id = d.account_id
 AND d.snapshot_grain = 'month_end'
 AND d.snapshot_date = DATE '2025-11-28'
LEFT JOIN demo_collections_recovery.gold.fact_legal_case lc
  ON a.account_id = lc.account_id
WHERE demo_collections_recovery.governance_demo.row_filter_agent_circle(a.circle);

-- Scores via app (agents); bound to gold.score_account (M6+) with legacy aliases retained
CREATE OR REPLACE VIEW demo_collections_recovery.app.v_account_scores AS
SELECT
  a.account_id,
  a.customer_id,
  a.product_code,
  a.assigned_team,
  a.circle,
  s.score_propensity,
  s.score_roll_rate,
  s.score_early_warning,
  s.dialer_priority,
  s.current_bucket,
  s.current_dpd,
  s.feature_as_of,
  s.scored_at,
  concat_ws(
    ',',
    s.model_propensity_uri,
    s.model_roll_rate_uri,
    s.model_early_warning_uri
  ) AS model_version,
  s.score_propensity AS score_pay_probability,
  s.score_roll_rate AS score_ptp_break_risk,
  s.score_early_warning AS score_legal_recovery
FROM demo_collections_recovery.gold.dim_account a
LEFT JOIN demo_collections_recovery.gold.score_account s
  ON a.account_id = s.account_id
WHERE demo_collections_recovery.governance_demo.row_filter_agent_circle(a.circle);
