"""CyberMap AI - runtime configuration from environment variables.

All values have safe defaults; the dashboard runs fully offline with no API key.
"""
import os

VERSION = "1.0.4"

PORT = int(os.environ.get("CYBERMAP_PORT", "8000"))

# Clamp the SSE cadence so a bad value cannot flood clients or stall the feed.
try:
    SSE_INTERVAL = float(os.environ.get("CYBERMAP_SSE_INTERVAL", "1.5"))
except ValueError:
    SSE_INTERVAL = 1.5
SSE_INTERVAL = max(0.5, min(5.0, SSE_INTERVAL))

# Live open-data feed (DShield/ISC + abuse.ch Feodo Tracker + ip-api.com geo).
# Free, key-less sources; when unreachable or stale the engine falls back to
# the documented simulation and the UI badge follows the actual mode.
LIVE_FEED = os.environ.get("CYBERMAP_LIVE_FEED", "1") == "1"
try:
    LIVE_FEED_INTERVAL = int(os.environ.get("CYBERMAP_LIVE_FEED_INTERVAL", "300"))
except ValueError:
    LIVE_FEED_INTERVAL = 300
LIVE_FEED_INTERVAL = max(60, min(3600, LIVE_FEED_INTERVAL))
LIVE_GEO = os.environ.get("CYBERMAP_LIVE_GEO", "1") == "1"

# Optional LLM assistant (any OpenAI-compatible endpoint). Empty key = Local Analyst.
AI_API_KEY = os.environ.get("CYBERMAP_AI_API_KEY", "").strip()
AI_BASE_URL = os.environ.get("CYBERMAP_AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
AI_MODEL = os.environ.get("CYBERMAP_AI_MODEL", "gpt-4o-mini")
AI_TIMEOUT = 20

# Optional fresh web snippets for the assistant (DuckDuckGo, best-effort).
WEB_SEARCH = os.environ.get("CYBERMAP_AI_WEB_SEARCH", "0") == "1"

# Windows portable launcher sets this so the dashboard opens itself in a browser.
OPEN_BROWSER = os.environ.get("CYBERMAP_OPEN_BROWSER", "0") == "1"

HOST = os.environ.get("CYBERMAP_HOST", "0.0.0.0")

# Chat endpoint guards
CHAT_MAX_LEN = 500
CHAT_RATE_LIMIT = 20          # messages per window per client
CHAT_RATE_WINDOW = 60.0       # seconds
