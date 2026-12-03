# Changelog

All notable changes to CyberMap AI are documented here. Versions follow semver;
the release/tag flow is described in docs/GITHUB_UPLOAD_STEPS.md (bash) and
docs/GITHUB_UPLOAD_POWERSHELL.md (Windows PowerShell).

## Unreleased - Windows PowerShell tooling

### Added

- `docs/GITHUB_UPLOAD_POWERSHELL.md`: the complete publish / update / deploy
  flow rewritten for Windows PowerShell - git identity, GitHub CLI via winget,
  PAT / SSH authentication, ExecutionPolicy for `Activate.ps1`, virtualenv,
  everyday push flow with a staged-secrets safety net, release tags, Pi deploy
  from Windows and a PowerShell-specific troubleshooting table
- `run_windows.ps1`: one-command Windows launcher (creates `.venv`, installs
  dependencies, starts the dashboard on `http://localhost:8000`; `-Port` and
  `-SkipInstall` switches included)

### Changed

- README quick start now ships both bash and Windows PowerShell variants
- docs/GITHUB_UPLOAD_STEPS.md cross-links the PowerShell guide for Windows users

## v1.0.4 - 2026 (live open-data feed)

The dashboard can now run on REAL attacker intelligence. A new live feed
adapter (core/live_feed.py) turns free, key-less open telemetry into
engine-shaped events, and the UI reports the actual data mode honestly.

### Added

- Live mode (default): DShield/ISC top targeted ports + top attacker IPs,
  abuse.ch Feodo Tracker C2 list, attacker IP geolocation via ip-api.com
  (in-memory cache, 7-day TTL). Real per-port volumes drive the attack-type
  mix; geolocated attacker reports drive the source-country ranking; the
  attacks/min KPI shows the real reported rate while the canvas draws a
  disclosed scaled trickle
- Origin pulses: live events carry `src_only=true` (open feeds disclose
  attackers, not victims), the map draws attacker-origin ripples instead of
  fabricated arcs, and the targets card shows an honest empty state
- Honest mode switching: `LIVE FEED` / `SIMULATED FEED` header badge and the
  system line follow the actual feed state (fresh < 30 min); automatic
  fallback when feeds are unreachable or stale, retry every 5 minutes
- UAE panel: stays a local simulation in both modes and is now explicitly
  labeled "LOCAL SIMULATION" whenever the global feed is live
- AI assistant: situation reports, forecasts and the LLM system prompt now
  reflect the live/simulated mode and real rates
- 9 new offline-safe tests (XML/JSON parsing, geo enrichment, event contract,
  fallback, engine integration, trickle scaling) - suite is now 21 tests
- New env vars: `CYBERMAP_LIVE_FEED`, `CYBERMAP_LIVE_FEED_INTERVAL`,
  `CYBERMAP_LIVE_GEO`; new docs/LIVE_FEED.md (sources, verified schemas,
  honesty rules, scaling, custom adapters)

### Changed

- Version 1.0.4; asset cache-busting bumped to `?v=1.0.4`
- `/api/state` and `/api/health` report `feed` as a structured object
  `{mode, live, providers, real_rate_per_min, ...}` (previously the fixed
  string "simulated")
- i18n dictionaries gained feed-mode keys (EN/AR parity enforced by tests)

## v1.0.3 - 2026 (first public release)

Global cyber threat radar dashboard: Flask backend + zero-dependency JavaScript
canvas frontend, EN/AR bilingual with full RTL, tuned for 24/7 operation on a
Raspberry Pi 3 B+.

### Highlights

- Canvas world map with animated attack arcs, severity ripples, country tooltips
  and per-type filter chips
- Dedicated UAE mini-map with live "latest hits" feed (city, type, source)
- Top attack types (live donut + 12 vectors), top-10 source and target countries
- Threat forecast: 60-minute regression (expected volume, trend, confidence, likely vectors)
- AI security assistant: any OpenAI-compatible API, bilingual Local Analyst fallback
- Live cybersecurity news (UAE / Global RSS tabs) with bundled offline snapshot
- Internet speed card: continuous ping/jitter monitor + on-demand 1 MB download test
- SSE live stream instead of WebSockets, adaptive FPS, `perf-low` mode for 1 GB RAM devices
- 12 pytest smoke/contract tests, CI workflow running pytest on every push
- **Windows 11 portable build**: embedded Python 3.12 runtime + double-click
  launcher, zero install (`packaging/windows/` + `CyberMapAI-Windows-portable.zip`);
  one-click PyInstaller kit for a single `CyberMapAI.exe` included
- Full build verification published in docs/QA_SECURITY_REVIEW.md (verdict: PASS)

### Fixes folded into v1.0.3 (QA/UX review)

- F-01 (High): UAE mini-map blank - canvas backing store now resizes with DPR
  (extended in build QA: the cached land layer is rebuilt after any resize)
- F-02 (High): quick-question chips sent English text in Arabic mode - stable
  `data-q` keys + live language read, regression test added
- F-03 (Medium): forecast "likely vectors" showed equal shares - computed from
  real per-type counts
- F-04 (Medium): Arabic headlines leaked into the English news tab -
  per-language filtering with graceful fallback
- F-05 (Medium): speed gauge empty after boot - first 1 MB test auto-runs 12 s after load
- F-06 (Medium): stale assets - versioned `?v=1.0.x`, HTML `Cache-Control: no-store`,
  static assets get an explicit 1 h cache TTL on Flask 2.3+
- F-07 (Low): threat-engine rates showed 0 in the first minute - per-tick EMA
- F-08 (Low): i18n key drift risk - EN/AR parity and HTML coverage tests

Additional findings caught by the build-verification QA pass (QA-01..QA-06,
including the language-toggle binding and the typing-indicator CSS override):
docs/QA_SECURITY_REVIEW.md.

### Known advisories (non-blocking)

- A-01 equirectangular projection distortion at high latitudes
- A-02 bbox-based map tooltip precision near dense borders
- A-03 news sources limited to 4 RSS feeds
- A-04 jitter shows "--" for ~30 s after boot (needs 2 latency samples)
- A-05 chat history is per-session (in memory, last 8 turns)

Details: docs/QA_UX_REVIEW.md.
