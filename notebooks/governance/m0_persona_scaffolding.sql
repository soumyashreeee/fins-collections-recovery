-- M0 governance scaffolding for demo_collections_recovery
-- Groups created at workspace level:
--   grp_field_tele_agent
--   grp_collections_manager
--   grp_compliance_audit
--   grp_executive_analyst
--   grp_app_service
-- Full grants / column masks / row filters are Milestone 5.
-- This file documents intended scaffolding and creates placeholder mask UDFs.

USE CATALOG demo_collections_recovery;
CREATE SCHEMA IF NOT EXISTS governance_demo;

-- Placeholder mask helpers (applied to tables in M5)
CREATE OR REPLACE FUNCTION governance_demo.mask_aadhaar(aadhaar STRING)
RETURNS STRING
RETURN CASE
  WHEN is_account_group_member('grp_compliance_audit') THEN aadhaar
  ELSE concat('XXXX-XXXX-', right(aadhaar, 4))
END;

CREATE OR REPLACE FUNCTION governance_demo.mask_pan(pan STRING)
RETURNS STRING
RETURN CASE
  WHEN is_account_group_member('grp_compliance_audit') THEN pan
  ELSE concat('XXXXXX', right(pan, 4))
END;

CREATE OR REPLACE FUNCTION governance_demo.mask_phone(phone STRING)
RETURNS STRING
RETURN CASE
  WHEN is_account_group_member('grp_compliance_audit') THEN phone
  ELSE concat('XXXXXX', right(phone, 4))
END;

-- Dual-view demo stubs (populated after silver/app views exist in later milestones)
-- CREATE OR REPLACE VIEW governance_demo.v_customer_masked AS SELECT ...
-- CREATE OR REPLACE VIEW governance_demo.v_customer_unmasked AS SELECT ...
