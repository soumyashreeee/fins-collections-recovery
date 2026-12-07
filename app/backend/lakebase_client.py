"""Lakebase Postgres client with OAuth token refresh + warm ping."""

from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager
from typing import Any, Iterator

import psycopg2
import psycopg2.extras
from databricks.sdk import WorkspaceClient

from .config import LAKEBASE_ENDPOINT, PGDATABASE, PGHOST, PGPORT, LB_PING_TIMEOUT_S

_lock = threading.Lock()
_token: str | None = None
_token_exp: float = 0.0
_last_ok: float | None = None
_last_err: str | None = None


def _username() -> str:
    if os.environ.get("PGUSER"):
        return os.environ["PGUSER"]
    # App SP uses client id; local/dev uses current user email.
    try:
        return WorkspaceClient().current_user.me().user_name
    except Exception:  # noqa: BLE001
        return "soumyashree.patra@gmail.com"


def _refresh_token(force: bool = False) -> str:
    global _token, _token_exp
    with _lock:
        if not force and _token and time.time() < _token_exp - 120:
            return _token
        w = WorkspaceClient()
        cred = w.postgres.generate_database_credential(endpoint=LAKEBASE_ENDPOINT)
        _token = cred.token
        # Default ~1h
        _token_exp = time.time() + 3500
        return _token


def connect(timeout: float | None = None):
    token = _refresh_token()
    return psycopg2.connect(
        host=PGHOST,
        dbname=PGDATABASE,
        user=_username(),
        password=token,
        port=PGPORT,
        sslmode="require",
        connect_timeout=int(timeout or LB_PING_TIMEOUT_S),
    )


@contextmanager
def cursor(dict_rows: bool = True) -> Iterator[Any]:
    conn = connect()
    try:
        factory = psycopg2.extras.RealDictCursor if dict_rows else None
        cur = conn.cursor(cursor_factory=factory)
        try:
            yield cur
            conn.commit()
        finally:
            cur.close()
    finally:
        conn.close()


def ping(timeout: float | None = None) -> dict[str, Any]:
    global _last_ok, _last_err
    started = time.time()
    try:
        conn = connect(timeout=timeout)
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        conn.close()
        elapsed = time.time() - started
        _last_ok = time.time()
        _last_err = None
        return {"ok": True, "elapsed_s": round(elapsed, 3), "serving": "lakebase"}
    except Exception as exc:  # noqa: BLE001
        _last_err = str(exc)
        return {
            "ok": False,
            "elapsed_s": round(time.time() - started, 3),
            "error": str(exc)[:240],
            "serving": "unavailable",
        }


def status() -> dict[str, Any]:
    return {
        "last_ok_epoch": _last_ok,
        "last_error": _last_err,
        "endpoint": LAKEBASE_ENDPOINT,
        "host": PGHOST,
    }


def query(sql_text: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    with cursor() as cur:
        cur.execute(sql_text, params)
        rows = cur.fetchall() or []
        return [dict(r) for r in rows]


def execute(sql_text: str, params: tuple[Any, ...] | None = None) -> None:
    with cursor(dict_rows=False) as cur:
        cur.execute(sql_text, params)
