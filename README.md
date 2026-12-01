# CyberMap AI

![CI](https://github.com/AbduF/CyberMap-AI/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)
![Raspberry Pi 3 B+](https://img.shields.io/badge/Raspberry%20Pi-3%20B%2B-C51A4A.svg)

A colorful, interactive **global cyber-attack radar dashboard** built in Python (Flask) with a zero-dependency JavaScript frontend. Designed for security operations walls, demos and classrooms - and tuned to run 24/7 on a **Raspberry Pi 3 B+**. It is Proudly Made in UAE align with UAE National Day Celebration 55 . 

![Dashboard (English)](dashboard-en.png)

**Arabic interface (RTL)**

![Dashboard (Arabic)](dashboard-ar.png)

## Features

| Feature | Details |
| --- | --- |
| Global attack map | Canvas world map with animated attack arcs, severity ripples, country tooltips, per-type filter chips |
| Top attack types | Live donut + ranked list of 12 attack vectors (DDoS, phishing, ransomware, zero-day...) |
| Top 10 source countries | Ranked bars with ISO codes, updates in real time |
| Top 10 target countries | Same, symmetric targets view |
| UAE live attack map | Dedicated UAE mini-map: emirate markers pulse as attacks land, live "latest hits" feed (city, type, source) |
| Internet speed | Continuous ping/jitter monitor + on-demand 1 MB download test with gauge |
| Cybersecurity news | Top live headlines (UAE / Global tabs) from RSS; bundled offline snapshot when the network is down |
| AI security assistant | Chat that answers with a situation report, next-hour **prediction**, security tips and attack explainers - uses any OpenAI-compatible API when a key is set, otherwise falls back to the built-in bilingual Local Analyst |
| Threat forecast | 60-minute regression forecast: expected volume, trend, confidence, likely vectors |
| Bilingual UI | English / Arabic (MSA) with full RTL layout, persisted preference |
| Pi-friendly | No JS frameworks, no map libraries, SSE instead of WebSockets, adaptive FPS, `perf-low` mode for 1 GB RAM devices |

## Quick start (any PC or laptop)

```bash
git clone https://github.com/AbduF/CyberMap-AI.git
cd CyberMap-AI
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```

Open <http://localhost:8000>. That's it - no API keys needed.

Run the tests:

```bash
pip install pytest
python -m pytest tests/ -q
```

## Windows 11 portable build (zero install)

A ready-to-run portable bundle - embedded Python 3.12 runtime + the full app -
ships alongside this repo (`CyberMapAI-Windows-portable.zip`): copy the folder
anywhere (USB stick works), double-click **`Start-CyberMap.bat`** and the
dashboard opens at <http://127.0.0.1:8000>. No installation, no admin rights,
no registry changes; delete the folder to uninstall. Details:
[packaging/windows/README-WINDOWS.txt](packaging/windows/README-WINDOWS.txt).

Prefer a single `.exe` instead? One command on any Windows machine with Python
installed builds `dist/CyberMapAI.exe` via PyInstaller:

```bat
packaging\windows\build_windows.bat
```

## Raspberry Pi 3 B+ (recommended setup)

```bash
git clone https://github.com/AbduF/CyberMap-AI.git
cd CyberMap-AI
bash deploy/install_pi.sh
```

The installer creates a virtualenv, runs the test suite, installs a systemd service and prints the dashboard URL (`http://<pi-ip>:8000`). Full walkthrough including kiosk mode: [docs/RASPBERRY_PI.md](docs/RASPBERRY_PI.md).

## Configuration

Copy `.env.example` to `.env`, export the variables (or edit `config.py` defaults):

```bash
export CYBERMAP_AI_API_KEY="sk-..."            # optional, enables the LLM assistant
export CYBERMAP_AI_BASE_URL="https://api.openai.com/v1"
export CYBERMAP_AI_MODEL="gpt-4o-mini"
export CYBERMAP_PORT=8000
export CYBERMAP_SSE_INTERVAL=1.5               # raise to 2.0 on a Pi
```

Without an AI key the assistant works fully offline: it answers from the live engine data (status, prediction, tips, explainers) in English and Arabic.

## Production mode

```bash
./run_pi.sh    # gunicorn: 2 workers x 4 threads, ~55 MB RSS
```

## How the data works (honesty note)

Real-time global attack telemetry is sold commercially; there is no free public worldwide feed. CyberMap AI therefore ships with a **statistically-realistic simulation engine** (weighted countries, time-of-day patterns, burst campaigns, realistic ports/protocols) and is honest about it: the header shows a `SIMULATED FEED` badge and the system panel states the mode.

Plugging in real data is straightforward - implement a feed adapter that calls `engine._make_event()`-shaped events (see `core/attack_engine.py`) from sources such as AbuseIPDB, GreyNoise, or your own IDS/SIEM. News and internet-speed cards already use **real live data** (RSS + Cloudflare probe).

## Architecture

```
app.py                    Flask entry: REST + SSE endpoints
core/
  attack_engine.py        threat engine, forecast, threat level, campaigns
  news_feed.py            RSS fetcher + offline fallback snapshot
  speed_monitor.py        ping/jitter loop + on-demand throughput test
  ai_assistant.py         LLM client (OpenAI-compatible) + Local Analyst
  geo.py                  bilingual country/city/attack-type reference
templates/index.html      dashboard shell (EN/AR data-i18n)
static/js/                i18n, api+SSE, canvas charts, world & UAE maps, chat
static/data/              simplified world GeoJSON (55 KB) + UAE outline
deploy/                   systemd service + Pi installer
packaging/windows/        PyInstaller spec + one-click Windows build + CI
                          + README for the portable bundle
tests/                    12 pytest smoke/contract tests
scripts/benchmark.py      latency / throughput / SSE / RSS benchmark
```

**Stack:** Python 3.9+ / Flask 3, vanilla ES2020 canvas frontend, SSE live stream, pytest, gunicorn. No build step, no JS frameworks, no map/chart libraries.

## Documentation

| Doc | What's inside |
| --- | --- |
| [SETUP.md](SETUP.md) | Full PC / laptop / server setup, AI assistant config, troubleshooting |
| [docs/RASPBERRY_PI.md](docs/RASPBERRY_PI.md) | Pi 3 B+ from SD-card flash to kiosk mode, service management |
| [docs/PERFORMANCE.md](docs/PERFORMANCE.md) | Measured baselines (x86 + Pi) and how to benchmark your unit |
| [docs/QA_UX_REVIEW.md](docs/QA_UX_REVIEW.md) | QA / UI / UX review findings, accessibility and advisories |
| [docs/QA_SECURITY_REVIEW.md](docs/QA_SECURITY_REVIEW.md) | Build verification: tests, live walkthroughs, performance, security review of the code and the Windows bundle |
| [docs/GITHUB_UPLOAD_STEPS.md](docs/GITHUB_UPLOAD_STEPS.md) | How this repo was published; everyday update and Pi deploy flow |
| [CHANGELOG.md](CHANGELOG.md) | Release history: what shipped in v1.0.3 and the QA fixes folded in |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Ground rules, dev setup and PR workflow |
| [SECURITY.md](SECURITY.md) | Vulnerability reporting, supported versions, secrets handling |

## Performance

Measured baseline and the full Raspberry Pi 3 B+ methodology: [docs/PERFORMANCE.md](docs/PERFORMANCE.md).

Reference numbers (x86 CI-class core, 2 vCPU): `/api/state` p95 **2 ms** at ~520 req/s, index page ~810 req/s, SSE ~1 msg/s per client (0.8 KB avg), server RSS **53 MB**. On a Pi 3 B+ the same endpoints are CPU-bound at roughly 40-80 req/s - still 10x more than a dashboard full of kiosk clients needs. Benchmark your own unit with:

```bash
python3 scripts/benchmark.py --base http://127.0.0.1:8000
```

## QA / UX review

The interface went through a documented QA pass (desktop/mobile, EN/AR-RTL, contrast, loading/error states, low-power degradation): [docs/QA_UX_REVIEW.md](docs/QA_UX_REVIEW.md). The shipped v1.0.3 build was then re-verified end to end - automated suite, live-server walkthroughs, performance and a security review - in [docs/QA_SECURITY_REVIEW.md](docs/QA_SECURITY_REVIEW.md) (verdict: **PASS**).

## License

[MIT](LICENSE) - AbduF 2026
