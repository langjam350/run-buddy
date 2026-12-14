from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from run_buddy.jobs.ui.actions.start_plan import start_plan
from run_buddy.jobs.ui.actions.stop_session import stop_active_session
from run_buddy.jobs.ui.assemble_state.dashboard import assemble_dashboard
from run_buddy.jobs.ui.assemble_state.plan_detail import plan_detail
from run_buddy.jobs.ui.assemble_state.plans_list import plans_list
from run_buddy.shared.config import Settings, load_settings
from run_buddy.shared.db import Database


class StartBody(BaseModel):
    livetrack_url: str | None = None
    minutes: float | None = Field(default=None, ge=1, le=600)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(title="run-buddy ui", docs_url=None, redoc_url=None)
    static_dir = Path(__file__).resolve().parent.parent / "static"
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    app.state.settings = settings

    @app.get("/", response_class=HTMLResponse)
    def home() -> HTMLResponse:
        return HTMLResponse((static_dir / "index.html").read_text(encoding="utf-8"))

    @app.get("/plans", response_class=HTMLResponse)
    def plans_page() -> HTMLResponse:
        return HTMLResponse((static_dir / "plans.html").read_text(encoding="utf-8"))

    @app.get("/plans/{plan_id}", response_class=HTMLResponse)
    def plan_page(plan_id: int) -> HTMLResponse:
        _ = plan_id
        return HTMLResponse((static_dir / "plan.html").read_text(encoding="utf-8"))

    @app.get("/api/dashboard")
    def api_dashboard(request: Request) -> JSONResponse:
        cfg: Settings = request.app.state.settings
        try:
            return JSONResponse(assemble_dashboard(cfg))
        except Exception as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=200)

    @app.get("/api/plans")
    def api_plans(request: Request) -> JSONResponse:
        cfg: Settings = request.app.state.settings
        db = Database(cfg.db_path)
        return JSONResponse({"plans": plans_list(db)})

    @app.get("/api/plans/{plan_id}")
    def api_plan_detail(plan_id: int, request: Request) -> JSONResponse:
        cfg: Settings = request.app.state.settings
        db = Database(cfg.db_path)
        detail = plan_detail(db, plan_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="Plan not found")
        return JSONResponse(detail)

    @app.post("/api/plans/{plan_id}/run")
    def api_run_plan(plan_id: int, body: StartBody, request: Request) -> JSONResponse:
        cfg: Settings = request.app.state.settings
        try:
            result = start_plan(
                cfg,
                plan_id=plan_id,
                livetrack_url=body.livetrack_url,
                minutes=body.minutes,
            )
            status = 200 if result.get("session_id") or result.get("already_running") else 500
            return JSONResponse(result, status_code=status)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)

    @app.post("/api/session/stop")
    def api_stop(request: Request) -> JSONResponse:
        cfg: Settings = request.app.state.settings
        return JSONResponse(stop_active_session(cfg))

    return app
