# Persona verification matrix (M5)

User: `soumyashree.patra@gmail.com`

## Limits
- **free_edition_single_user**: `True`
- **workspace_groups_not_uc_grant_principals**: `True`
- **grants_applied_to_persona_service_principals**: `True`
- **is_member_custom_workspace_groups_not_visible_in_serverless_sql**: `True`
- **demo_persona_map_used_for_udf_simulation**: `True`
- **owner_can_read_all_owned_views**: `True`
- **system_catalog_grants_denied_no_manage**: `True`

## Assertion issues: `none`

## Matrix (via demo_persona_map)
### none
- membership: `[['soumyashree.patra@gmail.com', 'false', 'false', 'false', 'false', 'false', 'none']]`
- mask_udfs: `[['XXXX-XXXX-9012', 'XXXXXX234F', 'XXXXXX3210', 'Priya Sharma']]`
- row_filter_circle: `[['WEST', 'true'], ['TN_CIRCLE', 'true'], ['NORTH', 'true'], ['SOUTH', 'true'], ['EAST', 'true']]`
- v_agent_queue_by_circle: `[['EAST', '4475'], ['NORTH', '13035'], ['SOUTH', '8748'], ['TN_CIRCLE', '9746'], ['WEST', '13996']]`
- v_case_360_sample: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'Aditya Kumar', 'WEST'], ['CUST-0032735', 'XXXX-XXXX-1544', 'XXXXXXFG1G', 'XXXXXX9391', 'Rohan Nair', 'SOUTH'], ['CUST-0033537', 'XXXX-XXXX-4152', 'XXXXXXNH6F', 'XXXXXX5079', 'Rahul Pillai', 'WEST']]`
- governed_table_select: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'WEST'], ['CUST-0032735', 'XXXX-XXXX-1544', 'XXXXXXFG1G', 'XXXXXX9391', 'SOUTH'], ['CUST-0033014', 'XXXX-XXXX-6635', 'XXXXXXYL5S', 'XXXXXX6584', 'TN_CIRCLE']]`

### agent
- membership: `[['soumyashree.patra@gmail.com', 'false', 'false', 'false', 'true', 'false', 'agent']]`
- mask_udfs: `[['XXXX-XXXX-9012', 'XXXXXX234F', 'XXXXXX3210', 'Priya Sharma']]`
- row_filter_circle: `[['WEST', 'true'], ['TN_CIRCLE', 'true'], ['NORTH', 'false'], ['SOUTH', 'false'], ['EAST', 'false']]`
- v_agent_queue_by_circle: `[['TN_CIRCLE', '4902'], ['WEST', '7064']]`
- v_case_360_sample: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'Aditya Kumar', 'WEST'], ['CUST-0033537', 'XXXX-XXXX-4152', 'XXXXXXNH6F', 'XXXXXX5079', 'Rahul Pillai', 'WEST'], ['CUST-0033881', 'XXXX-XXXX-9147', 'XXXXXXTD0Y', 'XXXXXX3149', 'Ayaan Narayanan', 'WEST']]`
- governed_table_select: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'WEST'], ['CUST-0033014', 'XXXX-XXXX-6635', 'XXXXXXYL5S', 'XXXXXX6584', 'TN_CIRCLE'], ['CUST-0033089', 'XXXX-XXXX-7149', 'XXXXXXSY8B', 'XXXXXX9865', 'TN_CIRCLE']]`

### manager
- membership: `[['soumyashree.patra@gmail.com', 'false', 'false', 'false', 'false', 'false', 'manager']]`
- mask_udfs: `[['XXXX-XXXX-9012', 'XXXXXX234F', 'XXXXXX3210', 'Priya Sharma']]`
- row_filter_circle: `[['WEST', 'true'], ['TN_CIRCLE', 'true'], ['NORTH', 'true'], ['SOUTH', 'true'], ['EAST', 'true']]`
- v_agent_queue_by_circle: `[['EAST', '4475'], ['NORTH', '13035'], ['SOUTH', '8748'], ['TN_CIRCLE', '9746'], ['WEST', '13996']]`
- v_case_360_sample: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'Aditya Kumar', 'WEST'], ['CUST-0032735', 'XXXX-XXXX-1544', 'XXXXXXFG1G', 'XXXXXX9391', 'Rohan Nair', 'SOUTH'], ['CUST-0033537', 'XXXX-XXXX-4152', 'XXXXXXNH6F', 'XXXXXX5079', 'Rahul Pillai', 'WEST']]`
- governed_table_select: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'WEST'], ['CUST-0032735', 'XXXX-XXXX-1544', 'XXXXXXFG1G', 'XXXXXX9391', 'SOUTH'], ['CUST-0033014', 'XXXX-XXXX-6635', 'XXXXXXYL5S', 'XXXXXX6584', 'TN_CIRCLE']]`

### compliance
- membership: `[['soumyashree.patra@gmail.com', 'false', 'false', 'true', 'false', 'false', 'compliance']]`
- mask_udfs: `[['123456789012', 'ABCDE1234F', '9876543210', 'Priya Sharma']]`
- row_filter_circle: `[['WEST', 'true'], ['TN_CIRCLE', 'true'], ['NORTH', 'true'], ['SOUTH', 'true'], ['EAST', 'true']]`
- v_agent_queue_by_circle: `[['EAST', '4475'], ['NORTH', '13035'], ['SOUTH', '8748'], ['TN_CIRCLE', '9746'], ['WEST', '13996']]`
- v_case_360_sample: `[['CUST-0032726', '001149825191', 'XGHCS5V', '8071088666', 'Aditya Kumar', 'WEST'], ['CUST-0032735', '001776111544', 'VULFG1G', '7153019391', 'Rohan Nair', 'SOUTH'], ['CUST-0033537', '000534464152', 'KEWNH6F', '6862685079', 'Rahul Pillai', 'WEST']]`
- governed_table_select: `[['CUST-0032726', '001149825191', 'XGHCS5V', '8071088666', 'WEST'], ['CUST-0032735', '001776111544', 'VULFG1G', '7153019391', 'SOUTH'], ['CUST-0033014', '000492206635', 'BDPYL5S', '6549176584', 'TN_CIRCLE']]`

### executive
- membership: `[['soumyashree.patra@gmail.com', 'false', 'false', 'false', 'false', 'true', 'executive']]`
- mask_udfs: `[['XXXX-XXXX-9012', 'XXXXXX234F', 'XXXXXX3210', 'P.']]`
- row_filter_circle: `[['WEST', 'true'], ['TN_CIRCLE', 'true'], ['NORTH', 'true'], ['SOUTH', 'true'], ['EAST', 'true']]`
- v_agent_queue_by_circle: `[['EAST', '4475'], ['NORTH', '13035'], ['SOUTH', '8748'], ['TN_CIRCLE', '9746'], ['WEST', '13996']]`
- v_case_360_sample: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'A.', 'WEST'], ['CUST-0032735', 'XXXX-XXXX-1544', 'XXXXXXFG1G', 'XXXXXX9391', 'R.', 'SOUTH'], ['CUST-0033537', 'XXXX-XXXX-4152', 'XXXXXXNH6F', 'XXXXXX5079', 'R.', 'WEST']]`
- governed_table_select: `[['CUST-0032726', 'XXXX-XXXX-5191', 'XXXXXXCS5V', 'XXXXXX8666', 'WEST'], ['CUST-0032735', 'XXXX-XXXX-1544', 'XXXXXXFG1G', 'XXXXXX9391', 'SOUTH'], ['CUST-0033014', 'XXXX-XXXX-6635', 'XXXXXXYL5S', 'XXXXXX6584', 'TN_CIRCLE']]`

## SP mapping
```json
{
  "SP_FIELD_TELE_AGENT": {
    "group": "grp_field_tele_agent",
    "sp_display_name": "sp_persona_field_tele_agent",
    "sp_id": "71472087830121",
    "application_id": "8d6a0454-cbe0-4a3e-ac3a-276ab185e103",
    "added_to_group": false
  },
  "SP_COLLECTIONS_MANAGER": {
    "group": "grp_collections_manager",
    "sp_display_name": "sp_persona_collections_manager",
    "sp_id": "72499327274851",
    "application_id": "0658c2c7-656f-44a6-b516-c4fec2402532",
    "added_to_group": false
  },
  "SP_COMPLIANCE_AUDIT": {
    "group": "grp_compliance_audit",
    "sp_display_name": "sp_persona_compliance_audit",
    "sp_id": "75832232567780",
    "application_id": "bd093b90-2146-4125-a074-712590e3b4a5",
    "added_to_group": false
  },
  "SP_EXECUTIVE_ANALYST": {
    "group": "grp_executive_analyst",
    "sp_display_name": "sp_persona_executive_analyst",
    "sp_id": "77901082366098",
    "application_id": "abf154bb-4b34-449b-8c2f-d165c865b4c6",
    "added_to_group": false
  },
  "SP_APP_SERVICE": {
    "group": "grp_app_service",
    "sp_display_name": "sp_persona_app_service",
    "sp_id": "70704011417538",
    "application_id": "7833fb8d-8916-4919-8a0d-ba387e72463b",
    "added_to_group": false
  }
}
```