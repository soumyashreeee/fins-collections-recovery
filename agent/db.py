"""SQL warehouse helpers for the collections copilot."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from databricks import sql

from .config import WAREHOUSE_ID


def _host() -> str:
    host = os.environ.get("DATABRICKS_HOST", "").replace("https://", "").rstrip("/")
    if not host:
        raise RuntimeError("DATABRICKS_HOST is required")
    return host


def _token() -> str:
    token = os.environ.get("DATABRICKS_TOKEN")
    if not token:
        raise RuntimeError("DATABRICKS_TOKEN is required")
    return token


@lru_cache(maxsize=1)
def _connection_params() -> dict[str, str]:
    return {
        "server_hostname": _host(),
        "http_path": f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
        "access_token": _token(),
    }


def query(sql_text: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    """Run a SQL statement and return list of dict rows."""
    with sql.connect(**_connection_params()) as conn:
        with conn.cursor() as cur:
            if params:
                cur.execute(sql_text, params)
            else:
                cur.execute(sql_text)
            if cur.description is None:
                return []
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def execute(sql_text: str, params: tuple[Any, ...] | None = None) -> None:
    """Run a SQL statement with no result set (DDL/DML)."""
    with sql.connect(**_connection_params()) as conn:
        with conn.cursor() as cur:
            if params:
                cur.execute(sql_text, params)
            else:
                cur.execute(sql_text)
