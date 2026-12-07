-- M5: Column mask UDFs in demo_collections_recovery.governance_demo
-- Entitlement check order:
--   1) is_member / is_account_group_member (works when identity federation/account groups available)
--   2) governance_demo.demo_persona_map override (Free Edition single-user honest demo path)
-- Only compliance sees full Aadhaar / PAN / phone.

CREATE SCHEMA IF NOT EXISTS demo_collections_recovery.governance_demo
COMMENT 'Governance policies, dual-view demos, persona verification helpers';

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.is_compliance()
RETURNS BOOLEAN
COMMENT 'TRUE when caller is compliance via group membership or demo_persona_map'
RETURN
  is_member('grp_compliance_audit') OR is_account_group_member('grp_compliance_audit')
  OR EXISTS (
    SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
    WHERE m.principal = current_user() AND m.persona = 'compliance'
  );

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.is_agent_only()
RETURNS BOOLEAN
COMMENT 'TRUE when caller is field/tele agent without higher persona'
RETURN
  (
    is_member('grp_field_tele_agent') OR is_account_group_member('grp_field_tele_agent')
    OR EXISTS (
      SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
      WHERE m.principal = current_user() AND m.persona = 'agent'
    )
  )
  AND NOT demo_collections_recovery.governance_demo.is_compliance()
  AND NOT (
    is_member('grp_collections_manager') OR is_account_group_member('grp_collections_manager')
    OR EXISTS (
      SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
      WHERE m.principal = current_user() AND m.persona = 'manager'
    )
  )
  AND NOT (
    is_member('grp_executive_analyst') OR is_account_group_member('grp_executive_analyst')
    OR EXISTS (
      SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
      WHERE m.principal = current_user() AND m.persona = 'executive'
    )
  )
  AND NOT (
    is_member('grp_app_service') OR is_account_group_member('grp_app_service')
    OR EXISTS (
      SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
      WHERE m.principal = current_user() AND m.persona = 'app'
    )
  );

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.is_executive_only()
RETURNS BOOLEAN
COMMENT 'TRUE when caller is executive without ops/compliance persona'
RETURN
  (
    is_member('grp_executive_analyst') OR is_account_group_member('grp_executive_analyst')
    OR EXISTS (
      SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
      WHERE m.principal = current_user() AND m.persona = 'executive'
    )
  )
  AND NOT demo_collections_recovery.governance_demo.is_compliance()
  AND NOT (
    is_member('grp_field_tele_agent') OR is_account_group_member('grp_field_tele_agent')
    OR EXISTS (
      SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
      WHERE m.principal = current_user() AND m.persona = 'agent'
    )
  )
  AND NOT (
    is_member('grp_collections_manager') OR is_account_group_member('grp_collections_manager')
    OR EXISTS (
      SELECT 1 FROM demo_collections_recovery.governance_demo.demo_persona_map m
      WHERE m.principal = current_user() AND m.persona = 'manager'
    )
  );

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.mask_aadhaar(aadhaar STRING)
RETURNS STRING
COMMENT 'Mask Aadhaar unless caller is compliance'
RETURN CASE
  WHEN demo_collections_recovery.governance_demo.is_compliance() THEN aadhaar
  ELSE concat('XXXX-XXXX-', right(aadhaar, 4))
END;

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.mask_pan(pan STRING)
RETURNS STRING
COMMENT 'Mask PAN unless caller is compliance'
RETURN CASE
  WHEN demo_collections_recovery.governance_demo.is_compliance() THEN pan
  ELSE concat('XXXXXX', right(pan, 4))
END;

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.mask_phone(phone STRING)
RETURNS STRING
COMMENT 'Mask phone unless caller is compliance'
RETURN CASE
  WHEN demo_collections_recovery.governance_demo.is_compliance() THEN phone
  ELSE concat('XXXXXX', right(phone, 4))
END;

-- Initials-only name helper for executive aggregate export path
CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.mask_customer_name(customer_name STRING)
RETURNS STRING
COMMENT 'Full name for ops/compliance - initials for executive-only callers'
RETURN CASE
  WHEN demo_collections_recovery.governance_demo.is_compliance() THEN customer_name
  WHEN demo_collections_recovery.governance_demo.is_executive_only() THEN concat(left(customer_name, 1), '.')
  ELSE customer_name
END;
