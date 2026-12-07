-- M5: Data quality + governance tags (additive metadata; safe for concurrent ML/dashboards).

-- Catalog / schema governance tags
ALTER CATALOG demo_collections_recovery SET TAGS ('project' = 'collections-recovery-demo', 'domain' = 'bfsi_collections');
ALTER SCHEMA demo_collections_recovery.bronze SET TAGS ('layer' = 'bronze', 'quality' = 'raw');
ALTER SCHEMA demo_collections_recovery.silver SET TAGS ('layer' = 'silver', 'quality' = 'cleansed');
ALTER SCHEMA demo_collections_recovery.gold SET TAGS ('layer' = 'gold', 'quality' = 'curated');
ALTER SCHEMA demo_collections_recovery.features SET TAGS ('layer' = 'features', 'quality' = 'ml_ready');
ALTER SCHEMA demo_collections_recovery.ml SET TAGS ('layer' = 'ml', 'quality' = 'model_artifacts');
ALTER SCHEMA demo_collections_recovery.metrics SET TAGS ('layer' = 'metrics', 'quality' = 'kpi');
ALTER SCHEMA demo_collections_recovery.app SET TAGS ('layer' = 'app', 'quality' = 'secured_views');
ALTER SCHEMA demo_collections_recovery.governance_demo SET TAGS ('layer' = 'governance', 'quality' = 'policy');

-- PII column tags on silver / gold customer dims (MV-safe metadata)
ALTER TABLE demo_collections_recovery.silver.dim_customer
  ALTER COLUMN aadhaar_synth SET TAGS ('pii_type' = 'aadhaar', 'sensitivity' = 'restricted', 'mask' = 'mask_aadhaar');
ALTER TABLE demo_collections_recovery.silver.dim_customer
  ALTER COLUMN pan_synth SET TAGS ('pii_type' = 'pan', 'sensitivity' = 'restricted', 'mask' = 'mask_pan');
ALTER TABLE demo_collections_recovery.silver.dim_customer
  ALTER COLUMN phone_synth SET TAGS ('pii_type' = 'phone', 'sensitivity' = 'confidential', 'mask' = 'mask_phone');

ALTER TABLE demo_collections_recovery.gold.dim_customer
  ALTER COLUMN aadhaar_synth SET TAGS ('pii_type' = 'aadhaar', 'sensitivity' = 'restricted', 'mask' = 'mask_aadhaar');
ALTER TABLE demo_collections_recovery.gold.dim_customer
  ALTER COLUMN pan_synth SET TAGS ('pii_type' = 'pan', 'sensitivity' = 'restricted', 'mask' = 'mask_pan');
ALTER TABLE demo_collections_recovery.gold.dim_customer
  ALTER COLUMN phone_synth SET TAGS ('pii_type' = 'phone', 'sensitivity' = 'confidential', 'mask' = 'mask_phone');

ALTER TABLE demo_collections_recovery.bronze.customers
  ALTER COLUMN aadhaar_synth SET TAGS ('pii_type' = 'aadhaar', 'sensitivity' = 'restricted');
ALTER TABLE demo_collections_recovery.bronze.customers
  ALTER COLUMN pan_synth SET TAGS ('pii_type' = 'pan', 'sensitivity' = 'restricted');
ALTER TABLE demo_collections_recovery.bronze.customers
  ALTER COLUMN phone_synth SET TAGS ('pii_type' = 'phone', 'sensitivity' = 'confidential');

-- Governed demo table tags + DQ markers
ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  SET TAGS ('governance' = 'masked_row_filtered', 'demo' = 'persona_contrast');
ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  ALTER COLUMN aadhaar_synth SET TAGS ('pii_type' = 'aadhaar', 'sensitivity' = 'restricted');
ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  ALTER COLUMN pan_synth SET TAGS ('pii_type' = 'pan', 'sensitivity' = 'restricted');
ALTER TABLE demo_collections_recovery.governance_demo.dim_customer_pii
  ALTER COLUMN phone_synth SET TAGS ('pii_type' = 'phone', 'sensitivity' = 'confidential');

-- Data quality tags on key facts
ALTER TABLE demo_collections_recovery.gold.fact_dpd_snapshot
  SET TAGS ('dq_expectations' = 'dpd_nonneg_bucket_enum', 'grain' = 'account_snapshot');
ALTER TABLE demo_collections_recovery.gold.fact_ptp
  SET TAGS ('dq_expectations' = 'ptp_outcome_enum', 'anomaly' = 'team_west_02_broken');
ALTER TABLE demo_collections_recovery.gold.fact_nach_bounce
  SET TAGS ('dq_expectations' = 'bounce_keys', 'anomaly' = 'diwali_mh_gj');
ALTER TABLE demo_collections_recovery.gold.fact_legal_case
  SET TAGS ('dq_expectations' = 'legal_transition_graph', 'anomaly' = 'lok_adalat_west');
