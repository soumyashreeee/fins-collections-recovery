"""Collections Copilot agent (M7) — EN/HI/TA tool-calling assistant."""

from .copilot import run_collections_copilot, run_copilot
from .tools import (
    advance_legal_stage,
    check_call_window_tool,
    draft_call_script,
    draft_notice,
    get_account_snapshot,
    list_open_ptps,
    log_action,
    recommend_nba,
)

__all__ = [
    "run_collections_copilot",
    "run_copilot",
    "get_account_snapshot",
    "list_open_ptps",
    "recommend_nba",
    "draft_call_script",
    "draft_notice",
    "advance_legal_stage",
    "log_action",
    "check_call_window_tool",
]
