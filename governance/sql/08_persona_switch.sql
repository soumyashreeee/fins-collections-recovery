-- M5 demo helper: flip FE single-user persona for UDF / dynamic-view wow path.
-- Real UC grants remain on persona service principals (not these statements).

-- Agent (masked PII + WEST/TN_CIRCLE only)
DELETE FROM demo_collections_recovery.governance_demo.demo_persona_map WHERE principal = current_user();
INSERT INTO demo_collections_recovery.governance_demo.demo_persona_map
VALUES (current_user(), 'agent', 'demo switch', current_timestamp());

-- Compliance (full PII via mask UDFs / governed table)
-- DELETE FROM demo_collections_recovery.governance_demo.demo_persona_map WHERE principal = current_user();
-- INSERT INTO demo_collections_recovery.governance_demo.demo_persona_map
-- VALUES (current_user(), 'compliance', 'demo switch', current_timestamp());

-- Executive (masked PII + initials name)
-- DELETE FROM demo_collections_recovery.governance_demo.demo_persona_map WHERE principal = current_user();
-- INSERT INTO demo_collections_recovery.governance_demo.demo_persona_map
-- VALUES (current_user(), 'executive', 'demo switch', current_timestamp());

-- Reset
-- DELETE FROM demo_collections_recovery.governance_demo.demo_persona_map WHERE principal = current_user();
-- INSERT INTO demo_collections_recovery.governance_demo.demo_persona_map
-- VALUES (current_user(), 'none', 'demo switch', current_timestamp());
