-- M5: Lineage + audit demo queries (run against SQL warehouse).
-- Captured results land in governance/evidence via verify script.

-- Table lineage into gold.dim_customer (tile → bronze path for demo)
SELECT
  source_table_full_name,
  target_table_full_name,
  event_time,
  entity_type
FROM system.access.table_lineage
WHERE target_table_full_name LIKE 'demo_collections_recovery.%'
  AND event_date >= current_date() - 14
ORDER BY event_time DESC
LIMIT 50;

-- Column lineage for PII columns
SELECT
  source_table_full_name,
  source_column_name,
  target_table_full_name,
  target_column_name,
  event_time
FROM system.access.column_lineage
WHERE target_table_full_name LIKE 'demo_collections_recovery.%'
  AND (
    lower(target_column_name) LIKE '%aadhaar%'
    OR lower(target_column_name) LIKE '%pan%'
    OR lower(target_column_name) LIKE '%phone%'
  )
  AND event_date >= current_date() - 14
ORDER BY event_time DESC
LIMIT 50;

-- Recent governance / permission audit events
SELECT
  event_time,
  user_identity.email AS actor,
  action_name,
  request_params
FROM system.access.audit
WHERE event_date >= current_date() - 7
  AND (
    action_name ILIKE '%grant%'
    OR action_name ILIKE '%revoke%'
    OR action_name ILIKE '%mask%'
    OR action_name ILIKE '%rowFilter%'
    OR action_name ILIKE '%createTag%'
    OR action_name ILIKE '%updateTag%'
  )
ORDER BY event_time DESC
LIMIT 100;

-- Information_schema privilege snapshot for persona groups
SELECT
  privilege_type,
  table_catalog,
  table_schema,
  table_name,
  grantee
FROM demo_collections_recovery.information_schema.table_privileges
WHERE grantee LIKE 'grp_%'
ORDER BY grantee, table_schema, table_name, privilege_type;
