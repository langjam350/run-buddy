# run-buddy

Plan a cadence-matched Spotify playlist for a run, optionally steer it from Garmin LiveTrack while you run, then learn from the post-run FIT file.

## Setup (once)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
```

Fill `.env`:

| Key | Where to get it |
| --- | --- |
| `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` | [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) — app redirect `http://127.0.0.1:8787/callback` |
| `GARMIN_PERSONAL_API_KEY` | Garmin Connect Web → Profile → Personal API Key |
| `GETSONGBPM_API_KEY` | [getsongbpm.com/api](https://getsongbpm.com/api) (free; requires a backlink on any public page/store listing) |
| `RUN_BUDDY_DEFAULT_PLAYLIST` | Spotify URI/ID of your running playlist |

```bash
run-buddy setup          # validates keys + Spotify OAuth (browser once)
run-buddy sync-library   # pulls playlist tracks + BPM cache into local SQLite
```

Manual BPM fix anytime:

```bash
run-buddy bpm spotify:track:YOUR_ID 168
```

## Tonight's run

1. On your phone: start a Run activity in Garmin Connect and enable **LiveTrack**; copy the share link.
2. Start Spotify on the phone (Premium) and leave it ready.
3. From a laptop/desktop on the same account:

```bash
run-buddy start --goal zone2 --livetrack 'https://livetrack.garmin.com/session/.../token/...' --minutes 50
```

Or with defaults from `.env`:

```bash
run-buddy start --goal zone2
```

Optional local dashboard (LiveTrack / Spotify at a glance + saved plans):

```bash
run-buddy ui
# open http://127.0.0.1:8765
```

Or start the session and serve the UI in one shot:

```bash
run-buddy start --goal zone2 --livetrack '…' --minutes 50 --ui
```

Other process / home assistant can poll:

```bash
run-buddy status --json
run-buddy stop
```

4. After the watch syncs to Garmin Connect:

```bash
run-buddy analyze
```

## Commands

| Command | Purpose |
| --- | --- |
| `setup` | Check `.env`, Spotify login |
| `sync-library [--playlist URI]` | Refresh BPM library from Spotify playlist |
| `bpm <uri> <bpm>` | Manual override |
| `plan --goal zone2\|pace --minutes N` | Build playlist only |
| `start --goal zone2 [--livetrack URL] [--minutes N] [--ui]` | Plan + background live session (optional local UI) |
| `ui [--host 127.0.0.1] [--port 8765]` | Local dashboard for plans + live HR/Spotify |
| `status [--json]` | Active session (exit `0` active, `2` idle) |
| `stop` | Stop session |
| `analyze [--activity-id ID] [--from-session]` | Post-run metrics + next cadence suggestion |

Goals: `zone2`, `pace:9:09`, or `--cadence 170`. Oscillation: `--mode oscillation`.

## Notes / limits

- Spotify **Premium** needed for reliable phone playback / player commands.
- BPM comes from GetSongBPM (coverage varies) + local overrides — not Spotify audio-features.
- LiveTrack polling is **unofficial** and can break; if it gaps, the pre-planned playlist keeps playing.
- Local state lives in `.run-buddy/` (gitignored SQLite + tokens).

## Credits

BPM data provided by [GetSongBPM](https://getsongbpm.com).
