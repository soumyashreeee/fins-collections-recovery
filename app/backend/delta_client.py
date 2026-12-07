"""Delta / SQL warehouse fallback client."""

from __future__ import annotations

import os
from typing import Any

from databricks import sql
from databricks.sdk.core import Config

from .config import WAREHOUSE_ID


def _connect():
    # Prefer app SP / SDK config inside Databricks Apps; fall back to PAT env.
    if os.environ.get("DATABRICKS_CLIENT_ID") or not os.environ.get("DATABRICKS_TOKEN"):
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


def query(sql_text: str) -> list[dict[str, Any]]:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(sql_text)
            if cur.description is None:
                return []
            cols = [d[0] for d in cur.description]
            out = []
            for row in cur.fetchall():
                d = dict(zip(cols, row))
                for k, v in list(d.items()):
                    if hasattr(v, "isoformat"):
                        d[k] = v.isoformat()
                out.append(d)
            return out


def execute(sql_text: str) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(sql_text)
