-- M5: Dedicated governed table with real UC column masks + row filter.
-- gold/silver dims are MATERIALIZED VIEWs (SDP) — we do NOT attach masks there
-- (avoids disrupting concurrent dashboards / Genie / ML refresh). Policy is proven here
-- plus via dynamic app views.
-- NOTE: table owners bypass UC MASK/ROW FILTER; Free Edition single-user demos use
-- dynamic views + UDF evaluation + temporary group membership (see verify script).

CREATE OR REPLACE TABLE demo_collections_recovery.governance_demo.dim_customer_pii
USING DELTA
COMMENT 'Governed customer PII copy for mask/row-filter demo (M5)'
AS
SELECT
  customer_id,
  customer_name,
  aadhaar_synth,
  pan_synth,
  phone_synth,
  language_pref,
  state_code,
  state_name,
  circle,
  segment,
  kcc_ew_district
FROM demo_collections_recovery.gold.dim_customer;

-- Attach column masks (compliance unmasked via UDF)
ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  ALTER COLUMN aadhaar_synth SET MASK demo_collections_recovery.governance_demo.mask_aadhaar;

ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  ALTER COLUMN pan_synth SET MASK demo_collections_recovery.governance_demo.mask_pan;

ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  ALTER COLUMN phone_synth SET MASK demo_collections_recovery.governance_demo.mask_phone;

-- Attach circle row filter
ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  SET ROW FILTER demo_collections_recovery.governance_demo.row_filter_agent_circle ON (circle);

-- Dual-view wow: side-by-side masked vs raw (raw only useful when compliance membership true OR owner bypass on base table)
CREATE OR REPLACE VIEW demo_collections_recovery.governance_demo.v_customer_masked AS
SELECT
  customer_id,
  demo_collections_recovery.governance_demo.mask_customer_name(customer_name) AS customer_name,
  demo_collections_recovery.governance_demo.mask_aadhaar(aadhaar_synth) AS aadhaar_synth,
  demo_collections_recovery.governance_demo.mask_pan(pan_synth) AS pan_synth,
  demo_collections_recovery.governance_demo.mask_phone(phone_synth) AS phone_synth,
  circle,
  state_code,
  language_pref
FROM demo_collections_recovery.gold.dim_customer
WHERE demo_collections_recovery.governance_demo.row_filter_agent_circle(circle);

CREATE OR REPLACE VIEW demo_collections_recovery.governance_demo.v_customer_unmasked AS
SELECT
  customer_id,
  customer_name,
  aadhaar_synth,
  pan_synth,
  phone_synth,
  circle,
  state_code,
  language_pref
FROM demo_collections_recovery.gold.dim_customer;

-- Persona contrast helper: evaluates mask UDFs (owner-safe demo path)
CREATE OR REPLACE VIEW demo_collections_recovery.governance_demo.v_persona_contrast AS
SELECT
  'as_caller' AS lens,
  is_member('grp_compliance_audit') AS is_compliance,
  is_member('grp_field_tele_agent') AS is_agent,
  is_member('grp_collections_manager') AS is_manager,
  is_member('grp_executive_analyst') AS is_executive,
  c.customer_id,
  c.aadhaar_synth AS aadhaar_raw,
  demo_collections_recovery.governance_demo.mask_aadhaar(c.aadhaar_synth) AS aadhaar_masked_fn,
  c.pan_synth AS pan_raw,
  demo_collections_recovery.governance_demo.mask_pan(c.pan_synth) AS pan_masked_fn,
  c.phone_synth AS phone_raw,
  demo_collections_recovery.governance_demo.mask_phone(c.phone_synth) AS phone_masked_fn,
  c.circle
FROM demo_collections_recovery.gold.dim_customer c
LIMIT 20;
