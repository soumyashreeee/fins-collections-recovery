#!/usr/bin/env bash
# Create or update the BTB Collections Genie Agent from genie_agent.json
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
WH="${WAREHOUSE_ID:-c51274e45c15c41f}"
PARENT="${GENIE_PARENT_PATH:-/Workspace/Users/soumyashree.patra@gmail.com/collections-recovery-demo/genie}"
META="$ROOT/space_meta.json"

python3 "$ROOT/build_genie_agent.py"
SERIALIZED="$(jq -c . "$ROOT/genie_agent.json")"

if [[ -f "$META" ]] && jq -e '.space_id' "$META" >/dev/null 2>&1; then
  SPACE_ID="$(jq -r .space_id "$META")"
  echo "Updating existing space $SPACE_ID"
  databricks genie update-space "$SPACE_ID" --serialized-space "$SERIALIZED" -o json | jq '{space_id,title,update_time}'
else
  echo "Creating new space under $PARENT"
  databricks workspace mkdirs "$PARENT" || true
  RESP="$(databricks genie create-space "$WH" "$SERIALIZED" \
    --title "BTB Collections & Recovery Genie" \
    --description "Bharat Trust Bank (synthetic) India collections Genie over gold + Metric Views." \
    --parent-path "$PARENT" -o json)"
  echo "$RESP" | jq '{space_id,title,warehouse_id}'
  SPACE_ID="$(echo "$RESP" | jq -r .space_id)"
  cat > "$META" <<EOF
{
  "space_id": "$SPACE_ID",
  "title": "BTB Collections & Recovery Genie",
  "warehouse_id": "$WH",
  "parent_path": "$PARENT",
  "url": "[REDACTED_DATABRICKS_HOST]/genie/rooms/$SPACE_ID"
}
EOF
fi

echo "Done. Meta: $META"
