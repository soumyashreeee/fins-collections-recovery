-- M7: Bind app.v_account_scores to gold.score_account (stable M6 column names).
-- Keeps circle row-filter behavior from M5 for agent personas.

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
  -- Aliases retained for any early stubs that expected plan-era names
  s.score_propensity AS score_pay_probability,
  s.score_roll_rate AS score_ptp_break_risk,
  s.score_early_warning AS score_legal_recovery
FROM demo_collections_recovery.gold.dim_account a
LEFT JOIN demo_collections_recovery.gold.score_account s
  ON a.account_id = s.account_id
WHERE demo_collections_recovery.governance_demo.row_filter_agent_circle(a.circle);
