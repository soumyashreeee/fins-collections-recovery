#!/usr/bin/env bash
# Create/publish M3 AI/BI dashboards (idempotent create only — for updates use lakeview update).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="${HOME}/.local/bin:${PATH}"
export DATABRICKS_WAREHOUSE_ID="${DATABRICKS_WAREHOUSE_ID:-c51274e45c15c41f}"
SKILLS="${SKILLS:-databricks-core,databricks-metric-views,databricks-aibi-dashboards,databricks-dbsql}"
PARENT="${DASHBOARD_PARENT_PATH:-/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/dashboards}"
CAT="${DATASET_CATALOG:-demo_collections_recovery}"
SCHEMA="${DATASET_SCHEMA:-gold}"
WH="${DATABRICKS_WAREHOUSE_ID}"

databricks workspace mkdirs "$PARENT" --skills-invoked "$SKILLS"

deploy() {
  local display="$1"
  local file="$2"
  echo "=== $display ==="
  local out id
  out=$(databricks lakeview create \
    --skills-invoked "$SKILLS" \
    --display-name "$display" \
    --warehouse-id "$WH" \
    --dataset-catalog "$CAT" \
    --dataset-schema "$SCHEMA" \
    --serialized-dashboard "$(cat "$file")" \
    --json "{\"parent_path\": \"$PARENT\"}" \
    -o json)
  id=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["dashboard_id"])' <<<"$out")
  echo "dashboard_id=$id"
  databricks lakeview publish "$id" --skills-invoked "$SKILLS" --warehouse-id "$WH" --embed-credentials
  databricks workspace-entity-tag-assignments create-tag-assignment dashboards "$id" aidevkit_project --tag-value ai-dev-kit --skills-invoked "$SKILLS" || true
  echo "published [REDACTED_DATABRICKS_HOST]/sql/dashboardsv3/${id}/published"
}

deploy "BTB CRO Collections Pulse" "$ROOT/dashboards/cro_executive.json"
deploy "BTB Collections Ops Floor" "$ROOT/dashboards/collections_ops.json"
deploy "BTB Legal Recovery Funnel" "$ROOT/dashboards/legal_funnel.json"
deploy "BTB Model Monitoring (M6 placeholder)" "$ROOT/dashboards/model_monitoring.json"
