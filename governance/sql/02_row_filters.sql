-- M5: Row-filter UDFs for agent team/circle scoping.
-- Uses is_agent_only() (group membership OR demo_persona_map) so FE single-user demos work.

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_circle(circle STRING)
RETURNS BOOLEAN
COMMENT 'TRUE when caller may see this circle under persona row-filter policy'
RETURN
  NOT demo_collections_recovery.governance_demo.is_agent_only()
  OR circle IN ('WEST', 'TN_CIRCLE');

CREATE OR REPLACE FUNCTION demo_collections_recovery.governance_demo.row_filter_agent_team(assigned_team STRING)
RETURNS BOOLEAN
COMMENT 'TRUE when caller may see this assigned_team (WEST/TN teams for agents)'
RETURN
  NOT demo_collections_recovery.governance_demo.is_agent_only()
  OR assigned_team IN ('TEAM_WEST_01', 'TEAM_WEST_02', 'TEAM_TN_01');
