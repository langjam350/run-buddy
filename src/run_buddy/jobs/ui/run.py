from __future__ import annotations

from run_buddy.jobs.ui.serve.app import create_app
from run_buddy.shared.config import Settings


def run_ui(settings: Settings, *, host: str = "127.0.0.1", port: int = 8765) -> None:
    import uvicorn

    app = create_app(settings)
    print(f"run-buddy UI: http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="warning")
