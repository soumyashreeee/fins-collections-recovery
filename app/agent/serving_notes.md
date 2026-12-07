# Collections Copilot serving notes (Free Edition)

## What is available

Verified pay-per-token Foundation Model API endpoints on this workspace include:

- `databricks-meta-llama-3-3-70b-instruct` (default for the copilot — chat + tool calling)
- `databricks-llama-4-maverick`
- `databricks-meta-llama-3-1-8b-instruct`
- `databricks-gpt-oss-20b` / `databricks-gpt-oss-120b`
- `databricks-gemma-3-12b`, Qwen chat models
- Embeddings: `databricks-gte-large-en`, `databricks-bge-large-en`, …

The copilot calls these via the OpenAI-compatible Serving API (`/serving-endpoints`).

## What is not used

- **No custom GPU Model Serving endpoint** for the agent itself (Free Edition constraint / plan non-goal).
- The agent is a **callable Python module** (`agent.run_collections_copilot` / `run_copilot`) intended for:
  1. **AppKit app process** (M8) — import and call in-process
  2. **Job / notebook** hosting — batch evals, rehearsal scripts
  3. Optional later: wrap as a Databricks App HTTP route (still FM-backed, no GPU)

## How AppKit should call it

```python
from agent import run_collections_copilot

result = run_collections_copilot(
    "Draft a Tamil call script and recommend NBA",
    account_id="ACC-0017954",
    persona="manager",  # or agent | compliance | executive | app
    language="ta",
    proposed_call_ts=None,  # set e.g. "2025-11-28T22:30:00" to demo guardrail block
)
print(result["reply"], result.get("trace_id"))
```

Environment: `DATABRICKS_HOST`, `DATABRICKS_TOKEN`, optional `COLLECTIONS_COPILOT_FM_ENDPOINT`, `DATABRICKS_WAREHOUSE_ID`.

## Lakebase / action_log

`gold.action_log` schema (unchanged, Lakebase async append target):

`action_id, account_id, actor_user, actor_persona, action_type, action_payload, action_ts`

Guardrail refusals write `action_type='guardrail_block'`.
