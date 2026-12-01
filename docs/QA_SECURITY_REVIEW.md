# CyberMap AI v1.0.3 - QA & Security review (build verification)

Scope: full verification of the v1.0.3 application build - automated tests,
live-server smoke checks, headless-browser walkthroughs (desktop 1600x1000,
mobile 390x844, English and Arabic/RTL), performance measurement and a
security review of the code and the Windows portable bundle.

## Verdict

**PASS.** 12/12 automated tests green, all routes verified live on a running
server, EN/AR RTL walkthroughs clean, no horizontal overflow at 390 px, and no
open security findings for the intended (trusted LAN / local) deployment.

## 1. Automated regression suite

```bash
python -m pytest tests/ -q     # 12 passed
```

Covers: engine event shape + live per-tick EMA rates, forecast contract
(volume/trend/confidence/real vector shares), threat-level mapping, UAE event
shape, top-10 contracts, bilingual geo completeness, EN/AR dictionary parity,
HTML i18n coverage, chat chip key contract, chat intents bilingual, news
fallback file, and all Flask routes (index/state/news/chat/health + 400
handling + cache headers + SSE retry hint).

## 2. Live functional verification (running server)

- Bootstrap: single `/api/state` call populates KPIs, donut, top-10 lists,
  forecast, news, speed and the map, then SSE takes over - verified (200,
  ~15 KB payload, all sections populated).
- SSE: `attacks` batches, `uae` events and `stats` frames all render;
  `retry: 3000` reconnect verified by killing and restarting the server -
  the status dot switched Connected -> Reconnecting -> Connected and the
  rate resumed updating without a page reload.
- Filters: 12 attack-type chips + All; selecting a chip dims/hides arcs of
  other vectors; chips rebuild on language switch.
- Chat: chip clicks send stable intent keys (F-02) with the sentence taken
  from the live dictionary; verified in EN and AR; LLM absent -> replies
  arrive with `mode:"local"` and the badge shows the localized
  "local analyst"; empty message rejected with HTTP 400.
- News: real RSS fetched live (wam.ae / Sharjah24 / The Hacker News visible
  during QA); per-language filtering keeps Arabic headlines out of the
  English tab (F-04); LIVE/CACHED badge reflects feed health.
- Speed: Cloudflare latency probes populated Ping/Jitter from boot; the
  first 1 MB download test auto-ran 12 s after load (F-05) and populated
  the gauge; button disables while testing.
- Honesty states: SIMULATED FEED badge, system footer naming the data mode,
  news LIVE/CACHED badge, speed Offline state - all present.

## 3. UI/UX verification

- Desktop 1600x1000 (EN + AR full-page captures), mobile 390x844 full-page:
  KPIs 6 -> 3 -> 2 columns; map/news/chat/speed/UAE go full width; no
  horizontal scroll at 390 px (`scrollWidth == 390` measured).
- RTL: full mirror verified (grid order, bars, chat bubbles, timestamps,
  chip rows); Latin digits retained for numerals (UAE dashboard standard).
- Accessibility: canvases carry `role="img"` + localized `aria-label`;
  news list and UAE feed are `aria-live="polite"`; tabs/chips are real
  buttons with `aria-selected` / `aria-pressed`; focus-visible outlines;
  contrast pairs (body #e8eef8 on #0a1122 = 13.9:1, muted #8fa0b8 = 5.4:1)
  exceed WCAG AA.
- Auto-degradation: on a 4-core client the dashboard applied `perf-low`
  (backdrop blur off, 24 fps cap) by itself - verified in the sandbox.

### Findings found and fixed during this review

| # | Severity | Finding | Fix |
| --- | --- | --- | --- |
| QA-01 | High | Language toggle button had no click handler wired (EN->AR switch dead) | `main.js` binds `langBtn` -> `CYBERMAP_I18N.setLang`; verified EN/AR both ways |
| QA-02 | High | Full-page resize cleared the cached map land layer without rebuilding (blank map after any resize) | `resize()` now rebuilds the land layer immediately when data is loaded (F-01 completed) |
| QA-03 | Medium | Arcs/ripples stored pixel positions, stranding them after resize | arcs store lon/lat and re-project every frame |
| QA-04 | Medium | `.typing { display:flex }` overrode the `hidden` attribute - typing indicator visible at load | `.typing[hidden] { display:none }` |
| QA-05 | Medium | Map card stretched empty below the fixed-height canvas in tall grid rows | map card is a flex column; canvas flexes (`min-height: 430px`) |
| QA-06 | Low | Flask 2.3+ serves static files `no-cache`, contradicting the versioned-asset strategy | `SEND_FILE_MAX_AGE_DEFAULT = 3600` + `?v=1.0.x` URLs (F-06) |

## 4. Performance (measured on this build)

Sandbox (CI-class vCPU), `python3 scripts/benchmark.py --base http://127.0.0.1:8000`:

| Metric | Value |
| --- | --- |
| `/` latency | p50 1.8 ms, p95 3.3 ms, p99 6.3 ms |
| `/api/state` latency | p50 2.3 ms, p95 3.8 ms, p99 4.7 ms |
| `/` throughput | ~658 req/s, 0 errors (10 workers) |
| `/api/state` throughput | ~502 req/s, 0 errors |
| SSE | ~2-3 frames/s per client (attacks + uae + stats at 1.5 s tick), small JSON frames |
| Server RSS | **51.3 MB** under load |

Consistent with the published baselines in docs/PERFORMANCE.md. First paint
is instant from `/api/state`; steady-state network stays ~1 message/s/client
class - safe for dozens of wall displays.

## 5. Security review

### 5.1 Secrets
- No secrets in the repository; `.env` is gitignored, only `.env.example`
  ships; the LLM key is read from the environment at runtime. Verified by
  scanning the tree - no keys/tokens present.

### 5.2 Transport & headers (verified on live responses)
- `Content-Security-Policy`: `default-src 'self'`; styles/fonts limited to
  Google Fonts; no inline script/style in the shell (CSP-clean); no frames
  (`frame-ancestors 'none'`).
- `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer`.
- HTML is `Cache-Control: no-store`; versioned static assets cache 1 h.

### 5.3 Injection & XSS
- No SQL, no shell execution, no `eval`/`Function` in frontend code.
- All dynamic rendering uses `textContent`/`createElement`; server data
  never goes through `innerHTML`.
- RSS titles are HTML-stripped server-side before caching.
- Templates render via Jinja2 autoescaping.
- News links: `target="_blank" rel="noopener"`.

### 5.4 Abuse resistance
- `/api/chat`: JSON-only body, 500-char cap, 20 msg/min sliding-window limit
  per client (HTTP 429), empty input -> 400.
- SSE: cadence clamped server-side (0.5-5 s), subscriber queues bounded
  (slow clients drop frames, never block the engine), 15 s keepalives.
- Engine state is bounded (2000-event ring buffer, 200-hit UAE buffer) - no
  unbounded memory growth.

### 5.5 Supply chain
- Runtime deps: Flask, requests, feedparser (+ gunicorn for prod) - all
  mainstream, actively maintained, pure-Python wheels; no transitive
  native code in the portable bundle. Frontend is dependency-free by design
  (fonts are the only external origin, loaded from Google with `preconnect`).

### 5.6 Windows portable bundle
- Embedded official python.org 3.12 runtime; no installation, no admin
  rights, no registry; all writes stay inside the bundle folder.
- Launcher (`Start-CyberMap.bat`) runs the bundled interpreter with
  `CYBERMAP_OPEN_BROWSER=1`; the server binds 0.0.0.0 for LAN wall displays.
- Deployment guidance: treat as a trusted-LAN dashboard; for exposure beyond
  the LAN, front it with an authenticating reverse proxy. Do not ship a
  real `.env` with the bundle.

## 6. Residual advisories (non-blocking)

| # | Advisory | Suggested follow-up |
| --- | --- | --- |
| A-01 | World map uses equirectangular projection (high-latitude distortion) | swap in Mercator/Natural Earth if shape fidelity matters |
| A-02 | Map tooltip highlights by bbox, small precision near dense borders | point-in-polygon if pixel-perfect hover is needed |
| A-03 | News sources fixed at 4 RSS feeds | add a per-deployment source config file |
| A-04 | Chat history is per-session (in memory, last messages) | persist if transcript audit is required |
| A-05 | `perf-low` heuristic uses `hardwareConcurrency` only | optionally add FPS sampling for finer degradation |
