-- M5: Exact UC grants per §5.5 (ADDITIVE ONLY).
-- Free Edition limit: WorkspaceGroup names are NOT UC principals (PRINCIPAL_DOES_NOT_EXIST).
-- Grant targets are service principals bound 1:1 to persona groups (placeholders replaced at deploy):
--   {{SP_FIELD_TELE_AGENT}} {{SP_COLLECTIONS_MANAGER}} {{SP_COMPLIANCE_AUDIT}}
--   {{SP_EXECUTIVE_ANALYST}} {{SP_APP_SERVICE}}
-- Owner / dashboard / Genie / ML identities are never revoked.

-- ---------- Catalog ----------
GRANT USE CATALOG ON CATALOG demo_collections_recovery TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT USE CATALOG ON CATALOG demo_collections_recovery TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT USE CATALOG ON CATALOG demo_collections_recovery TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT USE CATALOG ON CATALOG demo_collections_recovery TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT USE CATALOG ON CATALOG demo_collections_recovery TO `{{SP_APP_SERVICE}}`;

-- ---------- bronze.* : Compliance R only ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.bronze TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.bronze TO `{{SP_COMPLIANCE_AUDIT}}`;

-- ---------- silver.* : Compliance R only ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.silver TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.silver TO `{{SP_COMPLIANCE_AUDIT}}`;

-- ---------- gold.* : Manager / Compliance / Executive / App ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.gold TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.gold TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.gold TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.gold TO `{{SP_APP_SERVICE}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.gold TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.gold TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.gold TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.gold TO `{{SP_APP_SERVICE}}`;

-- Agent: action_log only (NX on other gold via no schema SELECT)
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.gold TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT SELECT ON TABLE demo_collections_recovery.gold.action_log TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT MODIFY ON TABLE demo_collections_recovery.gold.action_log TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT MODIFY ON TABLE demo_collections_recovery.gold.action_log TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT MODIFY ON TABLE demo_collections_recovery.gold.action_log TO `{{SP_APP_SERVICE}}`;

-- ---------- metrics.* ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.metrics TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.metrics TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.metrics TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.metrics TO `{{SP_APP_SERVICE}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.metrics TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.metrics TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.metrics TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.metrics TO `{{SP_APP_SERVICE}}`;

-- ---------- features.* : Compliance (+ app read) — SELECT only, no MODIFY ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.features TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.features TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.features TO `{{SP_APP_SERVICE}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.features TO `{{SP_APP_SERVICE}}`;

-- ---------- ml.* ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.ml TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.ml TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.ml TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.ml TO `{{SP_APP_SERVICE}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.ml TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.ml TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.ml TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.ml TO `{{SP_APP_SERVICE}}`;

-- ---------- governance_demo ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_APP_SERVICE}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON SCHEMA demo_collections_recovery.governance_demo TO `{{SP_APP_SERVICE}}`;

GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_compliance TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_compliance TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_compliance TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_compliance TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_compliance TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_agent_only TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_agent_only TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_agent_only TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_agent_only TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_agent_only TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_executive_only TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_executive_only TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_executive_only TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_executive_only TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.is_executive_only TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_aadhaar TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_aadhaar TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_aadhaar TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_aadhaar TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_aadhaar TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_pan TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_pan TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_pan TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_pan TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_pan TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_phone TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_phone TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_phone TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_phone TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_phone TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_customer_name TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_customer_name TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_customer_name TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_customer_name TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.mask_customer_name TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_circle TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_circle TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_circle TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_circle TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_circle TO `{{SP_APP_SERVICE}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_team TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_team TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_team TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_team TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT EXECUTE ON FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_team TO `{{SP_APP_SERVICE}}`;

-- ---------- app views (table-level; v_customer_pii = compliance only) ----------
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.app TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.app TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.app TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.app TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT USE SCHEMA ON SCHEMA demo_collections_recovery.app TO `{{SP_APP_SERVICE}}`;

GRANT SELECT ON VIEW demo_collections_recovery.app.v_customer TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_customer TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_customer TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_customer TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_customer TO `{{SP_APP_SERVICE}}`;

GRANT SELECT ON VIEW demo_collections_recovery.app.v_agent_queue TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_agent_queue TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_agent_queue TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_agent_queue TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_agent_queue TO `{{SP_APP_SERVICE}}`;

GRANT SELECT ON VIEW demo_collections_recovery.app.v_case_360 TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_case_360 TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_case_360 TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_case_360 TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_case_360 TO `{{SP_APP_SERVICE}}`;

GRANT SELECT ON VIEW demo_collections_recovery.app.v_account_scores TO `{{SP_FIELD_TELE_AGENT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_account_scores TO `{{SP_COLLECTIONS_MANAGER}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_account_scores TO `{{SP_COMPLIANCE_AUDIT}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_account_scores TO `{{SP_EXECUTIVE_ANALYST}}`;
GRANT SELECT ON VIEW demo_collections_recovery.app.v_account_scores TO `{{SP_APP_SERVICE}}`;

GRANT SELECT ON VIEW demo_collections_recovery.app.v_customer_pii TO `{{SP_COMPLIANCE_AUDIT}}`;

-- ---------- system.access for compliance ----------
-- Best-effort on Free Edition: workspace user often lacks MANAGE on catalog `system`.
-- Lineage/audit demo queries still run as the catalog owner. Left as comments intentionally.
-- GRANT USE CATALOG ON CATALOG system TO `{{SP_COMPLIANCE_AUDIT}}`;
-- GRANT USE SCHEMA ON SCHEMA system.access TO `{{SP_COMPLIANCE_AUDIT}}`;
-- GRANT SELECT ON SCHEMA system.access TO `{{SP_COMPLIANCE_AUDIT}}`;
