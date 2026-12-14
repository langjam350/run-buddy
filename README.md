# run-buddy

Exploration / spike repo for **James Lang** (Las Vegas; GitHub [`langjam350`](https://github.com/langjam350)).

**Idea:** plan a BPM-matched Spotify playlist for a target cadence (steady or oscillation), run with it, then after Garmin Connect sync analyze HR/cadence vs the plan and tune the next playlist.

This is **not** a product. No hosted web app. No Connect IQ / companion app. Credentials stay local.

## Locked decisions

1. **BPM from a curated in-repo library** (`data/tracks.json`). Spotify only builds/plays playlists — not audio-features (restricted for new apps since Nov 2024).
2. **Plan before / learn after.** Delayed Garmin data is fine. Preferred ingest: **Garmin Connect Personal API → FIT → parse**.
3. **Oscillation test mode** remains: square-wave cadence segments timed into the playlist; post-run analysis estimates HR lag, settling, and steady-state HR per cadence.

## Architecture (short)

```
library → playlist planner → Spotify playlist
                ↓
         (run + watch records)
                ↓
    Personal API FIT → align to plan → analyze → next plan
```

Optional later: unofficial **LiveTrack** polling (~1 min lag) to nudge Spotify mid-run.

Details and citations: [`docs/exploration-plan.md`](docs/exploration-plan.md).

## Layout

| Path | Purpose |
| --- | --- |
| [`docs/exploration-plan.md`](docs/exploration-plan.md) | Research, architecture, spikes |
| [`data/`](data/) | Library schema + example tracks |
| [`src/library/`](src/library/) | Load + select by target BPM |
| [`src/control/`](src/control/) | Cadence targets / BPM mapping helpers |
| [`src/plan/`](src/plan/) | Pre-run playlist / schedule builder |
| [`src/oscillation/`](src/oscillation/) | Square-wave protocol + analysis |
| [`src/garmin/`](src/garmin/) | Normalized activity samples + FIT JSON ingest + plan alignment |
| [`src/spotify/`](src/spotify/) | OAuth + playback/playlist helpers |
| [`fixtures/`](fixtures/) | Synthetic activity samples |
| [`spikes/`](spikes/) | Runnable demos |
| [`tests/`](tests/) | Unit tests |

## Quick start

```bash
cp .env.example .env
cp data/tracks.example.json data/tracks.json
npm install
npm test
npm run spike:library
npm run spike:oscillation
npm run spike:plan
npm run spike:fit-align
# npm run spike:spotify   # needs Spotify app credentials
```

## Spike status

| Spike | Status |
| --- | --- |
| A Library selector | Done |
| B Oscillation sim/analysis | Done |
| C Playlist planner | Done (offline) |
| D FIT/sample align + analyze | Done with synthetic fixture |
| E Apply plan to Spotify playlist | Script stubs; needs keys |
| F Personal API FIT download | Documented; needs James’s API key |
| G Field plan→run→learn loop | Next after E/F |
| H LiveTrack (optional, unofficial) | Later |
