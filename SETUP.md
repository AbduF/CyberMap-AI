# CyberMap AI - Setup Guide (PC / laptop / server)

## 1. Prerequisites

- Python 3.9+ (3.11 or 3.12 recommended) - check with `python3 --version`
- Git
- Any modern browser (Chrome, Edge, Firefox, Safari)
- Internet access for live news + speed probe (optional - everything else works offline)

## 2. Get the code

```bash
git clone https://github.com/AbduF/CyberMap-AI.git
cd CyberMap-AI
```

(or download the ZIP from GitHub and extract it)

## 3. Create a virtual environment

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

## 4. Install dependencies

```bash
pip install -r requirements.txt
```

That installs Flask, requests, feedparser and gunicorn only - about 15 MB.

## 5. Run it

```bash
python3 app.py
```

Open **http://localhost:8000**

You should see: the KPI row filling within a few seconds, attack arcs flying on the world map, UAE hits appearing in the live list, and news headlines loading within ~10 seconds.

## 6. Run the tests (recommended)

```bash
pip install pytest
python -m pytest tests/ -q
```

12 tests cover the engine, forecast, i18n key parity (EN/AR + HTML), chat intents, news fallback, map assets and all Flask routes.

## 7. Benchmark (optional)

```bash
python3 scripts/benchmark.py --base http://127.0.0.1:8000
```

Prints latency percentiles, requests/sec, SSE message rate and server RAM. See docs/PERFORMANCE.md.

## 8. Optional: enable the AI assistant

The dashboard is fully functional without any API key (Local Analyst mode). To connect a real LLM (any OpenAI-compatible endpoint):

```bash
export CYBERMAP_AI_API_KEY="your-key"
export CYBERMAP_AI_BASE_URL="https://api.openai.com/v1"   # or Ollama/LM Studio/Z.ai endpoint
export CYBERMAP_AI_MODEL="gpt-4o-mini"
```

The header badge switches from `local analyst` to `connected model`. The assistant receives live dashboard data (rates, top countries, forecast) as context, and can optionally pull fresh web snippets (DuckDuckGo) when `CYBERMAP_AI_WEB_SEARCH=1`.

## 9. Optional: production mode

```bash
./run_pi.sh        # gunicorn 2 workers x 4 threads
```

or with your own gunicorn:

```bash
gunicorn -w 2 --threads 4 -k gthread -b 0.0.0.0:8000 app:app
```

## 10. Troubleshooting

| Symptom | Fix |
| --- | --- |
| `Address already in use` | Another process holds port 8000: `CYBERMAP_PORT=8001 python3 app.py` |
| Map is empty | `static/data/world.json` missing - restore it from the repo |
| News shows "cached snapshot" | No outbound internet from the server host; feeds retry every 10 min |
| Speed test "unavailable" | The server host has no outbound access; ping chip will also show Offline |
| AI badge stays "local analyst" | No `CYBERMAP_AI_API_KEY` set, or the endpoint failed - check the server log |
| Arabic shows boxes | Install an Arabic-capable font (Noto Sans Arabic / IBM Plex Sans Arabic) or go online once so Google Fonts loads |

## 11. Data sources summary

- Attack feed: built-in simulation engine (see README "How the data works")
- News: Google News RSS (UAE EN/AR), The Hacker News, KrebsOnSecurity - fallback snapshot bundled
- Speed: Cloudflare speed endpoints (latency every 10 s, 1 MB download on demand)
