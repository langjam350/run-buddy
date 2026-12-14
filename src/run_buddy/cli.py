from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Any

from run_buddy.jobs.analyze_run.run import run_analyze
from run_buddy.jobs.live_session.run import run_live_session, session_status, stop_session
from run_buddy.jobs.plan_run.run import run_plan
from run_buddy.jobs.setup.run import run_setup
from run_buddy.jobs.sync_library.run import run_sync_library
from run_buddy.shared.config import load_settings
from run_buddy.shared.db import Database


def _print(data: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, indent=2, default=str))
    elif isinstance(data, dict):
        for key, value in data.items():
            print(f"{key}: {value}")
    else:
        print(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="run-buddy")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    setup = sub.add_parser("setup", help="Validate .env and authorize Spotify")
    setup.add_argument("--force-login", action="store_true")

    sync = sub.add_parser("sync-library", help="Import playlist tracks and look up BPM")
    sync.add_argument("--playlist", default=None)

    bpm = sub.add_parser("bpm", help="Manual BPM override")
    bpm.add_argument("uri")
    bpm.add_argument("value", type=float)

    plan = sub.add_parser("plan", help="Build a run playlist from the library")
    plan.add_argument("--goal", default=None)
    plan.add_argument("--cadence", type=int, default=None)
    plan.add_argument("--pace", default=None)
    plan.add_argument("--mode", choices=["steady", "oscillation"], default="steady")
    plan.add_argument("--minutes", type=float, default=45.0)
    plan.add_argument("--low", type=float, default=None)
    plan.add_argument("--high", type=float, default=None)
    plan.add_argument("--interval", type=int, default=None)
    plan.add_argument("--cycles", type=int, default=None)
    plan.add_argument("--no-push", action="store_true")

    start = sub.add_parser("start", help="Start a non-interactive run session")
    start.add_argument("--goal", default=None)
    start.add_argument("--cadence", type=int, default=None)
    start.add_argument("--pace", default=None)
    start.add_argument("--mode", choices=["steady", "oscillation"], default="steady")
    start.add_argument("--livetrack", default=None)
    start.add_argument("--minutes", type=float, default=None)
    start.add_argument("--plan-id", type=int, default=None)
    start.add_argument("--poll-seconds", type=int, default=None)
    start.add_argument("--adjust-seconds", type=int, default=None)
    start.add_argument(
        "--foreground",
        action="store_true",
        help="Run the poller in this process instead of backgrounding",
    )

    sub.add_parser("status", help="Show active session status")
    sub.add_parser("stop", help="Stop the active session")

    analyze = sub.add_parser("analyze", help="Analyze latest Garmin activity vs plan")
    analyze.add_argument("--activity-id", default=None)
    analyze.add_argument("--plan-id", type=int, default=None)
    analyze.add_argument("--session-id", type=int, default=None)
    analyze.add_argument("--from-session", action="store_true")

    args = parser.parse_args(argv)
    settings = load_settings()
    as_json = bool(args.json)

    try:
        if args.command == "setup":
            _print(run_setup(settings, force_login=args.force_login), as_json)
            return 0

        if args.command == "sync-library":
            playlist = args.playlist or settings.default_playlist
            _print(run_sync_library(settings, playlist), as_json)
            return 0

        if args.command == "bpm":
            db = Database(settings.db_path)
            db.set_bpm_override(args.uri, args.value)
            _print({"uri": args.uri, "bpm": args.value}, as_json)
            return 0

        if args.command == "plan":
            _print(
                run_plan(
                    settings,
                    goal=args.goal or settings.default_goal,
                    cadence=args.cadence,
                    pace=args.pace,
                    mode=args.mode,
                    minutes=args.minutes,
                    low=args.low,
                    high=args.high,
                    interval_seconds=args.interval,
                    cycles=args.cycles,
                    push_playlist=not args.no_push,
                ),
                as_json,
            )
            return 0

        if args.command == "start":
            goal = args.goal or settings.default_goal
            livetrack = args.livetrack or os.getenv("RUN_BUDDY_LIVETRACK_URL")
            if args.foreground:
                result = run_live_session(
                    settings,
                    goal=goal,
                    livetrack_url=livetrack,
                    minutes=args.minutes,
                    mode=args.mode,
                    cadence=args.cadence,
                    pace=args.pace,
                    poll_seconds=args.poll_seconds,
                    adjust_seconds=args.adjust_seconds,
                    plan_id=args.plan_id,
                )
                _print(result, as_json)
                return 0

            status = session_status(settings)
            if status.get("active"):
                _print(status, as_json)
                return 3

            cmd = [sys.executable, "-m", "run_buddy", "start", "--foreground", "--goal", goal]
            if livetrack:
                cmd.extend(["--livetrack", livetrack])
            if args.minutes is not None:
                cmd.extend(["--minutes", str(args.minutes)])
            if args.mode:
                cmd.extend(["--mode", args.mode])
            if args.cadence is not None:
                cmd.extend(["--cadence", str(args.cadence)])
            if args.pace:
                cmd.extend(["--pace", args.pace])
            if args.plan_id is not None:
                cmd.extend(["--plan-id", str(args.plan_id)])
            if args.poll_seconds is not None:
                cmd.extend(["--poll-seconds", str(args.poll_seconds)])
            if args.adjust_seconds is not None:
                cmd.extend(["--adjust-seconds", str(args.adjust_seconds)])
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
                import time

                time.sleep(0.1)
            status = session_status(settings)
            status["spawned_pid"] = proc.pid
            status["log_path"] = str(log_path)
            _print(status, as_json)
            return 0 if status.get("session_id") else 1

        if args.command == "status":
            status = session_status(settings)
            _print(status, as_json)
            return 0 if status.get("active") else 2

        if args.command == "stop":
            result = stop_session(settings)
            _print(result, as_json)
            return 0 if result.get("stopped") else 2

        if args.command == "analyze":
            _print(
                run_analyze(
                    settings,
                    activity_id=args.activity_id,
                    plan_id=args.plan_id,
                    session_id=args.session_id,
                    use_session_samples=args.from_session,
                ),
                as_json,
            )
            return 0

        parser.error(f"Unknown command {args.command}")
        return 1
    except SystemExit as exc:
        if isinstance(exc.code, str):
            print(exc.code, file=sys.stderr)
            return 1
        raise
    except Exception as exc:
        if as_json:
            print(json.dumps({"ok": False, "error": str(exc)}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
