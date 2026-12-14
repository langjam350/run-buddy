# Exploration plan: plan-before / learn-after cadence × music

Owner: James Lang (Las Vegas; GitHub `langjam350`)  
Repo type: research / spike — not a shipped product  
Last updated: 2026-12-13

## Product sketch

**Plan before the run, learn after it syncs.**

1. **Before:** from a curated URI→BPM library, build a Spotify playlist matched to either a steady target cadence or an **oscillation** (square-wave) schedule. Track order and durations approximate the step intervals.
2. **During:** James runs with that playlist on Spotify Premium. No custom watch/phone companion app.
3. **After:** when the activity syncs to Garmin Connect, pull HR + cadence time series, align them to the playlist schedule, estimate HR lag / settling / steady-state HR per cadence level, and use those results to tune the **next** playlist.

Optional later: poll **Garmin LiveTrack** (~minute-scale updates) to nudge the Spotify queue mid-run. Unofficial and brittle — not the main path.

Connect IQ / companion-app live streaming was dropped: James does not want a separate watch or phone app, and delayed post-sync data is acceptable.

---

## Recommended architecture

```
┌─────────────────────────────┐
│  Curated library            │
│  data/tracks.json           │
│  URI → bpm (+ duration_ms)  │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐     ┌──────────────────────────┐
│  Playlist planner           │────▶│  Spotify Premium         │
│  steady OR oscillation      │     │  private playlist        │
│  schedule JSON + track list │     │  (play as-is on the run) │
└──────────────┬──────────────┘     └──────────────────────────┘
               │ saved run plan
               ▼
        (run happens; watch records activity)
               │
               ▼ sync to Garmin Connect
┌─────────────────────────────┐
│  Post-run ingest            │
│  Personal API → FIT ZIP     │
│  parse records → samples    │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│  Align plan ↔ activity      │
│  oscillation / steady CSV   │
│  lag · settle · steady HR   │
│  → tune next plan’s targets │
└─────────────────────────────┘
```

**Non-goals:** Connect IQ data field, companion SDK, public web app, multi-user product.

---

## Q1 — Garmin data (post-run; delayed is OK)

### Official: Garmin Connect **Personal API** *(recommended)*

| Fact | Evidence |
| --- | --- |
| Self-serve key for **your own** Connect data (hobby / personal apps; not multi-user commercial) | [Personal API FAQ](https://developer.garmin.com/gc-developer-program/personal/personal-faq/) |
| Includes **Activity JSON & .FIT** and Health JSON; **pull only** | [Program overview — Personal](https://developer.garmin.com/gc-developer-program/) |
| Create key in Garmin Connect Web → Profile → Personal API Key; key shown once; expiry 30d–1y | FAQ + [support FAQ](https://support.garmin.com/en-US/?faq=HfTwLfw1Gn2A7WS1GdAMH8) |
| Exchange key for 24h bearer: `POST …/personal-api-key/token` with `Authorization: ApiKey …` | FAQ |
| Search activities; download original file: `GET /download-service/files/activity/{activityId}` → ZIP with `.fit` | [Official Python client](https://github.com/garmin/connect-personal-api-python); [Swagger](https://developer.garmin.com/gc-developer-program/personal/swagger-docs) |
| FIT `record` messages carry per-sample `heart_rate`, `cadence`, timestamps | [Decoding FIT activity files](https://developer.garmin.com/fit/articles/cookbook/decoding_activity_files.html) |

**Recommendation:** use the **Personal API** to list the latest run and download the FIT ZIP, then parse records locally. Official path, no password scraping, fits a personal project.

Risks: key expiry; pull-only (wait for watch→Connect sync); FIT cadence semantics (running cadence often needs ×2 vs “per foot” fields — verify on James’s files); undocumented `/activity/{id}/details?maxChartSize=N` downsampled streams exist in community notes but prefer FIT as source of truth.

### Unofficial: `garminconnect` / former `garth`

Community Python wrappers that log into Connect with email/password and download activities ([cyberjunky/python-garminconnect](https://github.com/cyberjunky/python-garminconnect)). Useful historically; **garth is deprecated** inside that stack as of 0.3.x. Risks: ToS / account lock, MFA friction, silent breakage. **Do not prefer** now that Personal API exists.

### Manual export

Export FIT/TCX from Garmin Connect web/app → parse with `python-fitparse` / FIT SDK / this repo’s normalized JSON. Zero API setup; tedious. Good emergency fallback and for checking parser fixtures.

### Ingest recommendation (summary)

| Priority | Method | Why |
| --- | --- | --- |
| 1 | **Personal API → FIT ZIP → parse records** | Official, personal-scoped, full time series |
| 2 | Manual FIT export → same parser | No credentials beyond Connect login in browser |
| 3 | Unofficial `garminconnect` | Only if Personal API is unavailable |

---

## Q2 — Spotify (playlist build; no audio-features)

Unchanged decision: **curated library supplies BPM**. Spotify is used to **create/replace a private playlist** and play it. Audio Features / Audio Analysis remain unavailable to new apps ([27 Nov 2024 blog](https://developer.spotify.com/blog/2024-11-27-changes-to-the-web-api)).

| Need | Approach |
| --- | --- |
| Build pre-run playlist | Web API playlist create + replace items (`playlist-modify-private`, etc.) |
| Premium | Needed for uninterrupted mobile playback; playlist *creation* works in free tier but the run experience assumes Premium |
| Mid-run queue edits | Not required on the main path; optional LiveTrack phase may use add/skip later |
| No remove-from-queue | Irrelevant if the playlist *is* the plan |

---

## Q3 — Growing the curated library

Runtime is library-first. Ingestion aids only: manual verify, GetSongBPM (backlink + 3k/h), ReccoBeats (free, fair-use), AcousticBrainz dumps, local librosa/Essentia. See schema `bpm_source`.

---

## Q4 — Cadence targets, BPM mapping, plan modes

### Steady mode

Pick a target cadence (Zone 2 seed ~168–172 spm, or HM-pace seed via `paceToSuggestedCadence`). Fill a playlist with library tracks whose effective BPM (1:1 / half-time / double-time) stays within tolerance. Optionally leave gaps filled by nearest matches.

### Oscillation mode (square wave)

Reuse `src/oscillation/protocol.ts`: warm-up → N×(low↔high) → cool-down. For each timed segment, select one or more tracks whose **total duration ≈ interval length** (use `duration_ms` on library entries; pad/trim with silence-free nearest tracks or accept ±15% timing error and record it in the plan JSON).

Music follows the **planned** cadence steps; HR feedback is offline (post-run), not during playback.

### Post-run analysis (reuse)

`analyzeOscillationLog` already estimates lag, settling time, and steady-state HR per phase. After alignment, feed the joined CSV into that analyzer; use ΔHR and τ to decide next run’s low/high/interval lengths or steady target.

---

## Optional phase — Garmin LiveTrack

| Topic | Finding |
| --- | --- |
| What it is | Shareable live session from the Garmin Connect phone app while an activity is recording |
| Access | Share URL shaped like `https://livetrack.garmin.com/session/{sessionId}/token/{token}` |
| Unofficial API | Community clients POST GraphQL to `https://livetrack.garmin.com/apollo/graphql` (`sessionById`, `trackPointsBySessionId`) |
| Fields seen in community payloads | `heartRateBeatsPerMin`, `cadenceCyclesPerMin`, `speedMetersPerSec`, distance, elevation, lat/lon, timestamps |
| Update rate | Underlying points may appear every few seconds in some clients; **James’s working assumption is ~1 minute** useful lag for steering — treat cadence/HR as coarse |
| Steering idea | Poll latest point → if HR trending high/low vs zone, skip / add next library track on Spotify (~1 min delayed control) |
| Risks | **Unofficial, undocumented, can break anytime**; ToS gray area; share-link handling; not for the primary experiment loop |

Mark every LiveTrack spike clearly experimental. Main science loop does **not** depend on it.

---

## Curated library

Schema: `data/library.schema.json`. Required: `spotify_uri`, `title`, `artist`, `bpm`.  
Recommended for planning: `duration_ms`, `half_time_ok`, `double_time_ok`, `tags`, `verified`.

---

## Risks / unknowns

| Risk | Mitigation |
| --- | --- |
| Sync delay before FIT available | Accept; Personal API is pull-after-sync |
| Running cadence ×2 ambiguity in FIT | Spike compares avg cadence in FIT vs Connect UI |
| Song durations ≠ interval lengths | Prefer tracks with `duration_ms`; allow multi-track segments; log timing error |
| Spotify playlist order ≠ wall clock if James pauses | Plan JSON stores intended timeline; alignment can use song progress or elapsed activity time |
| Personal API key expiry | Calendar reminder; `.env` placeholder only |
| LiveTrack breakage | Keep optional; never block post-run path |

---

## Phased spikes

### Spike A — Curated library + selector *(done)*

Schema, example data, 1:1 / half / double pick. `npm run spike:library`.

### Spike B — Oscillation protocol sim + analysis *(done)*

Square-wave protocol, CSV, lag/settle/steady-state. `npm run spike:oscillation`.

### Spike C — Pre-run playlist planner *(this revision)*

- **Goal:** From steady or oscillation config + library, emit a **run plan JSON** (segments, target cadence, ordered URIs, intended durations).  
- **Done when:** `npm run spike:plan` writes a plan; tests cover steady + oscillation filling.

### Spike D — Activity ingest + align + analyze *(this revision)*

- **Goal:** Normalize HR/cadence samples (synthetic JSON now; FIT via Personal API later), align to a plan, reuse oscillation analysis.  
- **Done when:** Fixture run produces lag/settle metrics; tests pass without live Garmin credentials.

### Spike E — Spotify playlist apply

- **Goal:** Create/replace a private playlist from a plan JSON.  
- **Done when:** With Premium + app keys, plan URIs appear in order on Spotify.

### Spike F — Personal API FIT download (credentials)

- **Goal:** Exchange Personal API key → download latest run FIT ZIP → parse records into the normalized sample format.  
- **Done when:** One real activity from James’s account converts to samples JSON offline.

### Spike G — Field loop (plan → run → learn)

- **Goal:** Steady or oscillation playlist on a real run; post-sync analysis tunes the next plan.  
- **Done when:** Written before/after notes show target changes driven by measured τ / ΔHR.

### Spike H — Optional LiveTrack poller *(later)*

- **Goal:** Parse share URL; poll unofficial GraphQL; log HR/cadence/pace; optionally skip Spotify.  
- **Done when:** Documented breakage notes + ≥10 minutes of logged points on one run. Clearly labeled unofficial.

---

## Immediate next actions for James

1. Create a Garmin Connect **Personal API** key; store only in local `.env` (`GARMIN_PERSONAL_API_KEY`).  
2. Copy `data/tracks.example.json` → `data/tracks.json`; add real URIs, BPM, and `duration_ms`.  
3. Run `npm test`, `npm run spike:plan`, `npm run spike:fit-align`.  
4. After a planned run, Spike F download + align.

---

## Citation index

- Garmin Connect Personal API FAQ, program overview, Swagger, official Python client, FIT cookbook — developer.garmin.com / github.com/garmin  
- Spotify Web API restriction blog (2024-11-27); playlist/player docs — developer.spotify.com  
- Community LiveTrack GraphQL usage (Home Assistant / open-source clients) — unofficial  
- GetSongBPM / ReccoBeats / AcousticBrainz — as library growth aids only  
