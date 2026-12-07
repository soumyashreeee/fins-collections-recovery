#!/usr/bin/env bash
# Deploy M3 helpers + Metric Views to demo_collections_recovery.metrics
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="${HOME}/.local/bin:${PATH}"
export DATABRICKS_WAREHOUSE_ID="${DATABRICKS_WAREHOUSE_ID:-c51274e45c15c41f}"
SKILLS="${SKILLS:-databricks-core,databricks-metric-views,databricks-aibi-dashboards,databricks-dbsql}"

run_sql_file() {
  local f="$1"
  echo "=== Running $(basename "$f") ==="
  # Split on semicolons that end statements (naive but works for our files)
  python3 - <<'PY' "$f"
import sys, subprocess, os, json
path = sys.argv[1]
text = open(path).read()
# strip line comments carefully for statement split: keep inside $$ blocks
parts, buf, in_dollar = [], [], False
i = 0
while i < len(text):
    if text.startswith('$$', i):
        in_dollar = not in_dollar
        buf.append('$$')
        i += 2
        continue
    ch = text[i]
    if ch == ';' and not in_dollar:
        stmt = ''.join(buf).strip()
        if stmt and not all(l.strip().startswith('--') or not l.strip() for l in stmt.splitlines()):
            # drop pure-comment leading lines for emptiness check already done
            parts.append(stmt)
        buf = []
        i += 1
        continue
    buf.append(ch)
    i += 1
tail = ''.join(buf).strip()
if tail:
    parts.append(tail)

wh = os.environ['DATABRICKS_WAREHOUSE_ID']
skills = os.environ.get('SKILLS', 'databricks-core,databricks-metric-views,databricks-aibi-dashboards,databricks-dbsql')
for idx, stmt in enumerate(parts, 1):
    # skip if only comments
    code_lines = [l for l in stmt.splitlines() if l.strip() and not l.strip().startswith('--')]
    if not code_lines:
        continue
    print(f"-- statement {idx}/{len(parts)} ({code_lines[0][:80]}...)")
    cmd = [
        'databricks', 'experimental', 'aitools', 'tools', 'query',
        '--skills-invoked', skills, '--output', 'json', stmt
    ]
    env = os.environ.copy()
    env['DATABRICKS_WAREHOUSE_ID'] = wh
    p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    out = (p.stdout or '') + (p.stderr or '')
    print(out[:2000])
    if p.returncode != 0:
        # some versions return rows JSON even on DDL
        if '"error"' in out.lower() or 'Error' in out[:200]:
            raise SystemExit(f'FAILED: {path} stmt {idx}')
    # detect FAILED state in multi/json
    try:
        data = json.loads(p.stdout)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and item.get('state') == 'FAILED':
                    raise SystemExit(f"FAILED state: {item}")
        elif isinstance(data, dict) and data.get('state') == 'FAILED':
            raise SystemExit(f"FAILED state: {data}")
    except json.JSONDecodeError:
        pass
print('OK', path)
PY
}

for f in "$ROOT"/sql/00_helpers.sql \
         "$ROOT"/sql/01_mv_portfolio_kpis.sql \
         "$ROOT"/sql/02_mv_ptp_kpis.sql \
         "$ROOT"/sql/03_mv_contact_ops_kpis.sql \
         "$ROOT"/sql/04_mv_nach_bounce_kpis.sql \
         "$ROOT"/sql/05_mv_legal_funnel_kpis.sql \
         "$ROOT"/sql/06_mv_roll_flow_kpis.sql \
         "$ROOT"/sql/07_mv_cost_to_collect_kpis.sql; do
  run_sql_file "$f"
done

echo "All metric SQL deployed."
