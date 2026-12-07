"""SQL warehouse helpers for the collections copilot."""

from __future__ import annotations

import os
from typing import Any

from databricks import sql

from .config import WAREHOUSE_ID


def _connect():
    """Prefer Databricks Apps SP / SDK Config; fall back to PAT env."""
    if os.environ.get("DATABRICKS_CLIENT_ID") or not os.environ.get("DATABRICKS_TOKEN"):
        from databricks.sdk.core import Config

        cfg = Config()
        host = cfg.host.replace("https://", "").rstrip("/")
        return sql.connect(
            server_hostname=host,
            http_path=f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
            credentials_provider=lambda: cfg.authenticate,
        )
    host = os.environ["DATABRICKS_HOST"].replace("https://", "").rstrip("/")
    return sql.connect(
        server_hostname=host,
        http_path=f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
        access_token=os.environ["DATABRICKS_TOKEN"],
    )


def query(sql_text: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    """Run a SQL statement and return list of dict rows."""
    with _connect() as conn:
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
    with _connect() as conn:
        with conn.cursor() as cur:
            if params:
                cur.execute(sql_text, params)
            else:
                cur.execute(sql_text)
