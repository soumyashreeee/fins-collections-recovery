-- Lakebase serving schema for Collections Workbench (M8)
-- Synced from gold/app views via scheduled Job upsert (not online tables).

CREATE SCHEMA IF NOT EXISTS collections_serving;

CREATE TABLE IF NOT EXISTS collections_serving.lb_case_snapshot (
  account_id TEXT PRIMARY KEY,
  customer_id TEXT,
  customer_name TEXT,
  aadhaar_synth TEXT,
  pan_synth TEXT,
  phone_synth TEXT,
  product_code TEXT,
  sanctioned_amount DOUBLE PRECISION,
  assigned_team TEXT,
  agent_id TEXT,
  state_code TEXT,
  circle TEXT,
  language_pref TEXT,
  segment TEXT,
  dpd INTEGER,
  bucket TEXT,
  os_principal DOUBLE PRECISION,
  os_interest DOUBLE PRECISION,
  npa_flag BOOLEAN,
  case_id TEXT,
  legal_track TEXT,
  legal_stage TEXT,
  legal_status TEXT,
  score_propensity DOUBLE PRECISION,
  score_roll_rate DOUBLE PRECISION,
  score_early_warning DOUBLE PRECISION,
  dialer_priority DOUBLE PRECISION,
  nba_action TEXT,
  synced_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS collections_serving.lb_agent_queue (
  account_id TEXT PRIMARY KEY,
  customer_id TEXT,
  customer_name TEXT,
  phone_synth TEXT,
  product_code TEXT,
  assigned_team TEXT,
  agent_id TEXT,
  state_code TEXT,
  circle TEXT,
  language_pref TEXT,
  segment TEXT,
  dpd INTEGER,
  bucket TEXT,
  os_principal DOUBLE PRECISION,
  os_interest DOUBLE PRECISION,
  npa_flag BOOLEAN,
  score_propensity DOUBLE PRECISION,
  score_roll_rate DOUBLE PRECISION,
  score_early_warning DOUBLE PRECISION,
  dialer_priority DOUBLE PRECISION,
  nba_action TEXT,
  synced_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lb_agent_queue_priority
  ON collections_serving.lb_agent_queue (dialer_priority DESC NULLS LAST);

CREATE INDEX IF NOT EXISTS idx_lb_agent_queue_circle
  ON collections_serving.lb_agent_queue (circle);

CREATE TABLE IF NOT EXISTS collections_serving.lb_open_ptp (
  ptp_id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL,
  agent_id TEXT,
  assigned_team TEXT,
  ptp_date DATE,
  due_date DATE,
  ptp_amount DOUBLE PRECISION,
  kept_flag BOOLEAN,
  outcome TEXT,
  circle TEXT,
  state_code TEXT,
  synced_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lb_open_ptp_account
  ON collections_serving.lb_open_ptp (account_id);

CREATE TABLE IF NOT EXISTS collections_serving.lb_legal_timeline (
  event_id TEXT PRIMARY KEY,
  case_id TEXT,
  account_id TEXT,
  process TEXT,
  from_stage TEXT,
  to_stage TEXT,
  event_ts TIMESTAMPTZ,
  actor_role TEXT,
  document_type TEXT,
  amount_claimed DOUBLE PRECISION,
  amount_settled DOUBLE PRECISION,
  synced_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lb_legal_timeline_account
  ON collections_serving.lb_legal_timeline (account_id, event_ts);

CREATE TABLE IF NOT EXISTS collections_serving.lb_actions (
  action_id TEXT PRIMARY KEY,
  account_id TEXT,
  actor_user TEXT,
  actor_persona TEXT,
  action_type TEXT,
  action_payload TEXT,
  action_ts TIMESTAMPTZ DEFAULT NOW(),
  synced_to_delta BOOLEAN DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_lb_actions_account
  ON collections_serving.lb_actions (account_id, action_ts DESC);

CREATE TABLE IF NOT EXISTS collections_serving.lb_sync_meta (
  sync_key TEXT PRIMARY KEY,
  last_success_at TIMESTAMPTZ,
  row_counts JSONB,
  notes TEXT
);
