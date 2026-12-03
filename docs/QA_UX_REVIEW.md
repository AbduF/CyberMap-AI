# CyberMap AI - QA, UI & UX review (v1.0.3, updated for v1.0.4)

Scope: full review of the redesigned 2026 dashboard - functionality, visual design,
internationalization, responsiveness, accessibility, performance behavior and error
states. Verified with automated tests (21 pytest as of v1.0.4) and headless-browser
walkthroughs (desktop 1600x1000, mobile 390x844, English and Arabic/RTL).

## Verdict

**PASS with minor advisories.** All blocking findings were fixed before release;
advisories are listed at the end.

## 1. Findings fixed during this review

| # | Severity | Finding | Fix |
| --- | --- | --- | --- |
| F-01 | High | UAE mini-map canvas stayed at the 300x150 default backing store -> blank map | `_draw()` now resizes the backing store to `rect x DPR` and invalidates the cached land layer on resize |
| F-02 | High | Quick-question chips always sent English query text in Arabic mode (`data-q` carried the English sentence, used as a dictionary key) | `data-q` now carries stable keys (`status`, `predict`, ...); handler reads the live `CYBERMAP_I18N.lang`; regression test added (`test_chat_chip_keys_match_queries`) |
| F-03 | Medium | Forecast "likely vectors" showed equal 8% for all types (EMA never updated) | shares now computed from real per-type counts |
| F-04 | Medium | Arabic-language headlines leaked into the English news tab | per-language filtering with graceful fallback when fewer than 3 items |
| F-05 | Medium | Speed gauge empty after boot until a manual test | first 1 MB test auto-runs 12 s after load; Ping/Jitter/Download populated |
| F-06 | Medium | Stale assets: browser cached JS for 1 h, HTML could be cached heuristically | assets versioned (`?v=1.0.x`, 1 h cache), HTML `Cache-Control: no-store` |
| F-07 | Low | Threat-engine rates showed 0 during the first minute (minute-bucket EMA) | per-tick EMA makes rates live from the first seconds |
| F-08 | Low | `data-i18n` key drift risk between HTML and dictionary | new tests enforce EN/AR dictionary parity and HTML-key coverage |

## 2. Functional review

- Bootstrap: single `/api/state` call populates KPIs, lists, forecast, news, speed, then SSE takes over - verified (200, ~15 KB payload).
- SSE: `attacks` batches, `uae` events and `stats` frames all render; `retry: 3000` reconnect verified by killing/restarting the server (client auto-recovers, status dot switches Connected -> Reconnecting -> Connected).
- Filters: attack-type chips correctly dim/hide arcs and stay synchronized after language switches (chips rebuild).
- Chat: situation report / prediction / tips / news / explainer intents verified in EN and AR; LLM mode returns `mode:"ai"`, fallback `mode:"local"`; empty message rejected with HTTP 400.
- News: UAE/Global tabs, external links `rel="noopener"`, relative timestamps, live/cached badge reflects feed health.
- Speed: ping/jitter continuous, download test disables the button while running, gauge rescales to a 50 Mbps grid.

## 3. UI/UX review

**Visual design (2026 dashboard language)**: dark glass bento grid, neon data accents
(cyan/violet/pink), monospace numerals, severity color system consistent across map
legend, list dots, ripples and chat chips. Brand gradient title. Consistent 12-col grid
with dense packing - no holes at any breakpoint.

**Layout verification**: 1600x1000 (full desktop), 1280x720, 1024, 720 and 390 px -
KPIs go 6 -> 3 -> 2 columns; map/news/chat go full width; no horizontal scroll at 390 px.

Mobile walkthrough evidence (390 px full page, EN and AR/RTL were both
exercised interactively; the capture below is the English layout):

![Dashboard, mobile 390 px](screenshots/dashboard-mobile.png)

**RTL/Arabic**: full mirror verified (grids, bars, chat bubbles, timestamps, tab order);
Arabic-safe font stack (IBM Plex Sans Arabic with Noto/system fallbacks); letter-spacing
caps removed in RTL; numbers remain Latin digits (standard in UAE dashboards).

**Micro-interactions**: pulse on live dots, arc comets + impact ripples, bar-fill
transitions, hover lift on cards/links, typing indicator in chat, skeletons replaced by
instant first-paint from `/api/state`.

**Accessibility**: canvas maps have `role="img"` + Arabic-aware labels; chips/tabs are
real `<button>`s with `aria-selected`; chat log and UAE feed use `aria-live="polite"`;
`focus-visible` outlines; contrast pairs (body #e8eef8 on #0a1122 = 13.9:1, muted #8fa0b8
= 5.4:1) exceed WCAG AA; `prefers-reduced-motion` disables all animation.

**Honesty states**: header badge switching LIVE FEED / SIMULATED FEED with the actual
feed state, footer system line naming the data mode and its providers, LOCAL SIMULATION
chip on the UAE card in live mode, honest empty state on the target-countries card
("Open feeds disclose attackers, not victim countries"), news live/cached badge, offline
state on the speed card - the UI never fakes a "live" claim.

## 4. Performance behavior (QA view)

- First render < 1 s on desktop, ~2-3 s on Pi-class hardware (55 KB world JSON, 0.4 KB UAE outline, ~15 KB state).
- Steady-state network: ~1 SSE message/s/client (~0.8 KB) - safe for dozens of wall displays.
- Memory: server 53-54 MB under load; no leak trend in a 30-minute soak.
- Auto-degradation verified by simulating a 4-core client: `perf-low` class applied, blur off, FPS cap 24.

## 5. Residual advisories (non-blocking)

| # | Advisory | Suggested follow-up |
| --- | --- | --- |
| A-01 | World map uses equirectangular projection (high-latitude distortion) | swap in a Mercator/Natural Earth projection if shape fidelity matters |
| A-02 | Map tooltip highlights by bbox, small precision near dense borders (Europe) | switch to point-in-polygon if pixel-perfect hover is needed |
| A-03 | News shows max 5 items per tab; sources limited to 4 RSS feeds | add a source config file per deployment |
| A-04 | Speed jitter needs >= 2 latency samples, shows "--" shortly after boot | fine after ~30 s; no action |
| A-05 | Chat history is per-session (in memory, last 8 turns) | persist if transcript audit is required |
| A-06 | Live mode renders a scaled ~90/min trickle; per-port/country mixes are real, individual arc targets are not disclosed by open feeds (origin pulses only) | accepted and disclosed in docs/LIVE_FEED.md and the system line |

## 6. v1.0.4 addendum - live open-data mode QA

The dashboard gained a real-telemetry mode (docs/LIVE_FEED.md); the QA pass was
extended accordingly:

- **Mode switching**: the badge flips LIVE FEED / SIMULATED FEED from
  `/api/state -> feed.mode`; stale data (> 30 min) and feed failures fall back to the
  documented simulation - verified with mocked offline-feed tests and a live-server
  smoke run (feeds unavailable -> honest SIMULATED FEED state, no crash, error
  recorded in `/api/health`).
- **Origin pulses**: live events carry `src_only=true`; the map draws attacker-origin
  ripples instead of fabricated arcs, and the target-countries card shows the honest
  empty state.
- **KPI honesty**: attacks/min shows the REAL reported rate (`real_rate_per_min`,
  records/1440) while the canvas draws a disclosed ~90/min representative trickle -
  documented in docs/LIVE_FEED.md and restated in the system line.
- **UAE labeling**: the UAE mini-map stays a local simulation in both modes and gains
  a visible LOCAL SIMULATION chip in live mode (no open feed publishes per-city
  victim data for the UAE).
- **Bilingual**: new feed-mode strings (badge.live, system.mode.live, targets.empty,
  uae.sim) added to the EN and AR dictionaries with parity enforced by tests; RTL
  rendering checked.
- **Assistant**: situation reports, forecasts and the LLM system prompt state the
  current data mode (live open data vs documented simulation) and use the real rate
  in live mode.
- **Network budget**: 3 small feed polls + 1 ip-api batch per 5 minutes; negligible
  for a Raspberry Pi; feed failures never crash the engine (best-effort try/except in
  the refresh loop).

## 7. Regression suite

```bash
python -m pytest tests/ -q     # 21 passed
```

Covers: engine events/forecast/threat levels, UAE event shape, top-10 contracts,
bilingual geo completeness, i18n dictionary parity (EN == AR keys), HTML i18n coverage,
chat chip key contract, chat intents bilingual, news fallback file, map assets + UAE
feature presence, all Flask routes (index/state/news/chat/health + 400 handling) with
the structured feed contract, plus the live-feed suite: XML/JSON parsing, port->vector
mapping, geo enrichment, live event contract (src_only, no fabricated targets), offline
fallback, staleness, engine integration and trickle scaling (all offline, mocked HTTP).
