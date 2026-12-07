# Evals

M7 evaluation harness and dataset live under `../agent/`:

- `../agent/evaluate.py`
- `../agent/data/eval_set.json`
- `../agent/evidence/eval_results.json`

Run from the repo root (with `DATABRICKS_HOST` / `DATABRICKS_TOKEN`):

```bash
cd /tmp
PYTHONPATH=/path/to/collections-recovery-demo \
  MLFLOW_TRACKING_URI=databricks \
  python -c "from agent.evaluate import run_full; run_full()"
```
