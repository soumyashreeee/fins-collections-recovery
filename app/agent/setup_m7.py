"""Deploy M7 SQL objects: score view binding + phrase/notice Delta banks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from agent import db  # noqa: E402
from agent.phrase_bank import seed_volume_phrase_bank  # noqa: E402

SQL_DIR = Path(__file__).resolve().parent / "sql"


def main() -> None:
    view_sql = (SQL_DIR / "update_v_account_scores.sql").read_text()
    # Strip comments-only preamble issues — execute as one statement.
    db.execute(view_sql)
    seeded = seed_volume_phrase_bank()
    sample = db.query(
        """
        SELECT account_id, score_propensity, score_roll_rate, dialer_priority
        FROM demo_collections_recovery.app.v_account_scores
        WHERE score_propensity IS NOT NULL
        ORDER BY dialer_priority DESC NULLS LAST
        LIMIT 3
        """
    )
    out = {
        "v_account_scores": "updated",
        "phrase_seed": seeded,
        "score_sample": sample,
    }
    evidence = Path(__file__).resolve().parent / "evidence" / "setup_m7.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
