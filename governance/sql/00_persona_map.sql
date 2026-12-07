-- M5 Free Edition helper: single-user persona simulation map.
-- Observed limit: is_member('grp_*') stays false for custom WorkspaceGroups in Serverless SQL
-- even when SCIM membership is present (admins/users work). Account-group form also false.
-- This map lets the owner flip personas for dynamic-view / UDF demos without revoking access.
-- Real UC grants still target persona service principals (see 05_grants.sql).

CREATE TABLE IF NOT EXISTS demo_collections_recovery.governance_demo.demo_persona_map (
  principal STRING NOT NULL,
  persona STRING NOT NULL,
  note STRING,
  updated_at TIMESTAMP
) USING DELTA
COMMENT 'Demo-only persona override for FE single-user (agent|manager|compliance|executive|app|none)';

-- Seed empty default for current user (no persona override)
DELETE FROM demo_collections_recovery.governance_demo.demo_persona_map
WHERE principal = current_user();

INSERT INTO demo_collections_recovery.governance_demo.demo_persona_map
VALUES (current_user(), 'none', 'default - no persona override', current_timestamp());
