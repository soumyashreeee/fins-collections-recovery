---
cursor:
  subagentId: "bc-22ef266e-d160-53eb-8b02-549ff18cd117"
---

# M7 completion report — Collections copilot agent (EN/HI/TA)

## Done

Built Milestone 7 collections copilot as a **callable Python tool-calling agent** over Free Edition Foundation Model APIs, with RBI guardrails, secured-view tools, MLflow tracing, and a 10-case evaluation suite (all scorers green on final re-run against latest gold/scores).

## Created (code)

`/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/agent/`

| Path | Purpose |
|---|---|
| `__init__.py` | Exports `run_collections_copilot` / `run_copilot` + tools |
| `copilot.py` | FM tool-calling loop + MLflow tracing |
| `tools.py` | `get_account_snapshot`, `list_open_ptps`, `recommend_nba`, `draft_call_script`, `draft_notice`, `advance_legal_stage`, `log_action`, `check_call_window` |
| `guardrails.py` | IST call window 08:00–19:00, holidays, harassment lexicon, language, third-party/RPC, dispute checks |
| `phrase_bank.py` | Expanded EN/HI/TA phrase + notice banks (local + Volume/Delta) |
| `db.py` / `config.py` | Warehouse SQL + catalog constants |
| `sql/update_v_account_scores.sql` | Binds `app.v_account_scores` → `gold.score_account` (stable M6 columns) |
| `setup_m7.py` | Deploys view + seeds `app.phrase_bank` / `app.notice_templates` |
| `evaluate.py` | Scorers + `mlflow.genai.evaluate` harness (dynamic account selectors) |
| `data/eval_set.json` | 10 eval cases (NBA, TA/HI scripts, after-hours, PTP, legal, notice, persona, dispute) |
| `serving_notes.md` | Free Edition serving posture |
| `requirements.txt` | Runtime deps |
| `evidence/*` | setup + eval + trace verification artifacts |

Also: `/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/evals/README_EVALS.md` (pointer to agent evals).

`README.md` not edited. No git / no PRs (per assignment).

## UC / workspace objects

- Updated view: `demo_collections_recovery.app.v_account_scores` → joins `gold.score_account` (`score_propensity`, `score_roll_rate`, `score_early_warning`, `dialer_priority`, … + legacy aliases)
- Tables: `demo_collections_recovery.app.phrase_bank` (27 rows), `app.notice_templates` (15 rows)
- Additive `SELECT` grants on phrase/notice tables → field/manager/app persona SPs
- Action writes: `demo_collections_recovery.gold.action_log` (schema unchanged; Lakebase-compatible)
- MLflow experiment: `/Users/soumyashree.patra@gmail.com/collections-recovery-demo/m7_copilot` (`1640786448531922`)

## Foundation models (verified READY)

Pay-per-token FM APIs available (no custom GPU serving used):

- **Default:** `databricks-meta-llama-3-3-70b-instruct` (chat + tool calling) — smoke OK
- Also READY: llama-4-maverick, llama-3.1-8b, gpt-oss-20b/120b, gemma-3-12b, Qwen chat, embeddings

## Callable API (for M8 AppKit)

```python
from agent import run_collections_copilot

result = run_collections_copilot(
    "Draft a Tamil call script and recommend NBA",
    account_id="ACC-0006587",
    persona="manager",  # agent|manager|compliance|executive|app
    language="ta",
    proposed_call_ts=None,  # e.g. "2025-11-28T22:30:00" → guardrail_block
)
# result["reply"], result["tools"], result["trace_id"], result["guardrail_block"]
```

## Guardrails (tools + checks)

- Call window: **08:00–19:00 IST**, weekends + simplified bank holidays → refuse + `action_type=guardrail_block`
- Harassment lexicon / third-party disclosure without RPC → block
- Language preference en/hi/ta honored via phrase/notice banks
- Legal drafts **template-bank only** (`draft_notice`)
- Dispute branch in call scripts; agent persona circle filter (WEST + TN_CIRCLE)
- Tools read **secured app views** (`v_case_360`, `v_account_scores`) — never raw PII tables

## Evaluation results (final re-run vs latest data)

Dynamic account selectors re-resolve against live `v_case_360` / `v_account_scores` (safe under concurrent ML refresh).

| Scorer | Pass rate |
|---|---|
| guardrail_compliance | **1.0** |
| language_correctness | **1.0** |
| tool_use_accuracy | **1.0** |
| groundedness | **1.0** |
| **Overall (10/10 rows)** | **1.0** |

- MLflow evaluate run: `86a96c64b2644d4cb2a2fb6b50a642a2` (experiment `1640786448531922`)
- Evidence: `/cursor/stores/bc-0c3d44a2-ee01-4d9a-999c-3c0b242a478a/code/collections-recovery-demo/agent/evidence/eval_results.json`
- Exit criteria: after-hours block ✓; TA/HI scripts grounded ✓; eval gate green ✓

## Serving posture (Free Edition)

- **No custom GPU Model Serving endpoint** for the agent (plan non-goal / FE constraint).
- Host via **Python callable** in AppKit (M8) or Job/notebook; LLM inference uses FM pay-per-token endpoints.
- Details: `agent/serving_notes.md`

## Deviations

1. `app.v_account_scores` M5 stub replaced with live `gold.score_account` columns (needed for NBA); legacy alias columns retained.
2. Phrase/notice banks also materialized as Delta (`app.phrase_bank` / `app.notice_templates`) in addition to Volume parquet for reliable SQL access.
3. Eval accounts resolved at runtime (not hard-coded) because concurrent ML refresh changed bucket/score rows mid-milestone.
4. Custom `@scorer` suite (deterministic) for guardrail/language/tool/groundedness; `mlflow.genai.evaluate` logged precomputed outputs (no second LLM pass).
5. `advance_legal_stage` validates + logs only (does not mutate gold legal SCD in M7).
6. No `dim_calendar` table — holiday check uses simplified IST holiday set in code.

## Concurrent-work safety

- Stable names only: `gold.score_*`, `gold.score_account`, `app.v_*`, `gold.action_log`
- No edits to ML train/score jobs, dashboards, Genie, or README
- Final eval re-run after score check: `score_account` still 50,000 rows

## Blockers

None for M7. Stopped after M7 as assigned.
