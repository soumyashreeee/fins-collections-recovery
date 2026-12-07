CREATE OR REPLACE VIEW demo_collections_recovery.metrics.contact_ops_kpis
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: demo_collections_recovery.gold.helper_contact_cost
comment: "Collections ops contact metrics - RPC rate, vendor outage, agent productivity, channel mix."
dimensions:
  - name: Attempt Date
    expr: attempt_date
  - name: Attempt Month
    expr: attempt_month
  - name: Channel
    expr: channel
  - name: Vendor
    expr: vendor_id
  - name: Team
    expr: assigned_team
  - name: Agent
    expr: agent_id
  - name: Circle
    expr: circle
  - name: State
    expr: state_code
  - name: Language
    expr: language_pref
  - name: Contact Result
    expr: contact_result
  - name: Product
    expr: product_code
measures:
  - name: Attempt Count
    expr: COUNT(1)
  - name: Unique Accounts Contacted
    expr: COUNT(DISTINCT account_id)
  - name: Unique Agents
    expr: COUNT(DISTINCT agent_id)
  - name: RPC Count
    expr: SUM(rpc_flag)
  - name: Meaningful Contact Count
    expr: SUM(meaningful_contact_flag)
  - name: Vendor Outage Count
    expr: SUM(vendor_outage_flag)
  - name: Contact Cost INR
    expr: SUM(unit_cost_inr)
  - name: RPC Rate
    expr: "MEASURE(`RPC Count`) / NULLIF(MEASURE(`Attempt Count`), 0)"
  - name: Contact Rate
    expr: "MEASURE(`Meaningful Contact Count`) / NULLIF(MEASURE(`Attempt Count`), 0)"
  - name: Agent Productivity
    expr: "MEASURE(`Attempt Count`) / NULLIF(MEASURE(`Unique Agents`), 0)"
  - name: Vendor Outage Rate
    expr: "MEASURE(`Vendor Outage Count`) / NULLIF(MEASURE(`Attempt Count`), 0)"
$$;
