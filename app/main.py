"""Bharat Trust Bank — Collections Workbench + Copilot (M8 Databricks App)."""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from backend import data_service  # noqa: E402
from backend.config import PERSONAS  # noqa: E402

app = FastAPI(title="Collections Workbench", version="0.8.0")
STATIC = APP_DIR / "static"
app.mount("/assets", StaticFiles(directory=STATIC), name="assets")


class PersonaBody(BaseModel):
    persona: str


class CopilotBody(BaseModel):
    message: str
    account_id: str | None = None
    persona: str = "manager"
    language: str | None = None
    proposed_call_ts: str | None = None


class PtpBody(BaseModel):
    account_id: str
    amount: float
    due_date: str
    persona: str = "manager"
    actor_user: str = "app_user"


class LegalBody(BaseModel):
    account_id: str
    to_stage: str
    persona: str = "manager"
    actor_user: str = "app_user"


class ActionBody(BaseModel):
    account_id: str
    action_type: str
    payload: dict[str, Any] | str = Field(default_factory=dict)
    persona: str = "manager"
    actor_user: str = "app_user"


@app.on_event("startup")
def _startup() -> None:
    def _warm() -> None:
        try:
            data_service.warm_up()
        except Exception:  # noqa: BLE001
            pass

    threading.Thread(target=_warm, daemon=True).start()


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return data_service.health()


@app.post("/api/warm")
def api_warm() -> dict[str, Any]:
    return data_service.warm_up()


@app.get("/api/personas")
def api_personas() -> dict[str, Any]:
    return {"personas": list(PERSONAS.values())}


@app.post("/api/persona")
def api_set_persona(body: PersonaBody) -> dict[str, Any]:
    try:
        return data_service.set_persona(body.persona)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/worklist")
def api_worklist(
    persona: str = "manager",
    limit: int = 50,
    circle: str | None = None,
) -> dict[str, Any]:
    return data_service.worklist(persona=persona, limit=limit, circle=circle)


@app.get("/api/account/{account_id}")
def api_account(account_id: str, persona: str = "manager") -> dict[str, Any]:
    return data_service.account_detail(account_id, persona=persona)


@app.get("/api/kpis")
def api_kpis(persona: str = "manager") -> dict[str, Any]:
    return data_service.manager_kpis(persona=persona)


@app.post("/api/ptp")
def api_ptp(body: PtpBody) -> dict[str, Any]:
    return data_service.create_ptp(
        body.account_id,
        body.amount,
        body.due_date,
        persona=body.persona,
        actor_user=body.actor_user,
    )


@app.post("/api/legal/advance")
def api_legal(body: LegalBody) -> dict[str, Any]:
    return data_service.advance_legal(
        body.account_id,
        body.to_stage,
        persona=body.persona,
        actor_user=body.actor_user,
    )


@app.post("/api/actions")
def api_actions(body: ActionBody) -> dict[str, Any]:
    return data_service.log_action(
        body.account_id,
        body.action_type,
        body.payload,
        persona=body.persona,
        actor_user=body.actor_user,
    )


@app.post("/api/copilot")
def api_copilot(body: CopilotBody) -> dict[str, Any]:
    try:
        from agent import run_collections_copilot
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, f"M7 agent import failed: {exc}") from exc
    try:
        result = run_collections_copilot(
            body.message,
            account_id=body.account_id,
            persona=body.persona,
            language=body.language,
            proposed_call_ts=body.proposed_call_ts,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, f"copilot_error: {exc}") from exc
    # Mirror notable tool actions into Lakebase action log when present
    try:
        if body.account_id and result.get("guardrail_block"):
            data_service.log_action(
                body.account_id,
                "guardrail_block",
                {"reply": result.get("reply"), "tools": result.get("tools")},
                persona=body.persona,
                actor_user="copilot",
            )
        elif body.account_id:
            data_service.log_action(
                body.account_id,
                "copilot_turn",
                {
                    "message": body.message,
                    "language": body.language,
                    "trace_id": result.get("trace_id"),
                },
                persona=body.persona,
                actor_user="copilot",
            )
    except Exception:  # noqa: BLE001
        pass
    return result


@app.get("/api/whoami")
def api_whoami(request: Request) -> dict[str, Any]:
    return {
        "email": request.headers.get("x-forwarded-email"),
        "user": request.headers.get("x-forwarded-user"),
        "host": request.headers.get("host"),
    }


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/{path:path}")
def spa_fallback(path: str):
    # API 404s
    if path.startswith("api/"):
        return JSONResponse({"error": "not_found"}, status_code=404)
    candidate = STATIC / path
    if candidate.exists() and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(STATIC / "index.html")


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("DATABRICKS_APP_PORT", os.environ.get("PORT", "8000")))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
