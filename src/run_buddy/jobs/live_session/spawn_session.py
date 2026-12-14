from __future__ import annotations

import os
import subprocess
import sys
import time
from typing import Any

from run_buddy.jobs.live_session.run import session_status
from run_buddy.shared.config import Settings


def spawn_session(
    settings: Settings,
    *,
    goal: str,
    livetrack_url: str | None = None,
    minutes: float | None = None,
    mode: str = "steady",
    cadence: int | None = None,
    pace: str | None = None,
    plan_id: int | None = None,
    poll_seconds: int | None = None,
    adjust_seconds: int | None = None,
) -> dict[str, Any]:
    status = session_status(settings)
    if status.get("active"):
        status["already_running"] = True
        return status

    cmd = [sys.executable, "-m", "run_buddy", "start", "--foreground", "--goal", goal]
    if livetrack_url:
        cmd.extend(["--livetrack", livetrack_url])
    if minutes is not None:
        cmd.extend(["--minutes", str(minutes)])
    if mode:
        cmd.extend(["--mode", mode])
    if cadence is not None:
        cmd.extend(["--cadence", str(cadence)])
    if pace:
        cmd.extend(["--pace", pace])
    if plan_id is not None:
        cmd.extend(["--plan-id", str(plan_id)])
    if poll_seconds is not None:
        cmd.extend(["--poll-seconds", str(poll_seconds)])
    if adjust_seconds is not None:
        cmd.extend(["--adjust-seconds", str(adjust_seconds)])

    log_path = settings.data_dir / "session.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log:
        proc = subprocess.Popen(
            cmd,
            cwd=os.getcwd(),
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
    for _ in range(50):
        status = session_status(settings)
        if status.get("active") or status.get("session_id"):
            break
        time.sleep(0.1)
    status = session_status(settings)
    status["spawned_pid"] = proc.pid
    status["log_path"] = str(log_path)
    status["already_running"] = False
    return status
