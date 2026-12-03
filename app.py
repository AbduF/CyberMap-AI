"""CyberMap AI - Flask entry: REST + SSE endpoints.

Routes:
  GET  /              dashboard shell (no-store)
  GET  /api/state     full bootstrap snapshot (~15 KB)
  GET  /api/news      news items per tab + live/cached flag
  POST /api/chat      assistant (Local Analyst or LLM), empty -> 400
  GET  /api/health    health + version + RSS
  GET  /api/stream    SSE: attacks batches, uae events, stats frames
  POST /api/speed/test  on-demand 1 MB download test
"""
import json
import threading
import time
import webbrowser
from collections import deque

from flask import Flask, Response, jsonify, render_template, request

import config
from core.ai_assistant import AIAssistant
from core.attack_engine import AttackEngine
from core.live_feed import LiveFeed
from core.news_feed import NewsFeed
from core.speed_monitor import SpeedMonitor

V = config.VERSION

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False
# F-06: versioned assets (?v=1.0.x) + 1 h browser cache. Flask 2.3+ defaults
# static files to no-cache, so the TTL must be configured explicitly.
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 3600

engine = AttackEngine(interval=config.SSE_INTERVAL)
news_feed = NewsFeed()
speed = SpeedMonitor()
assistant = AIAssistant(engine, news_feed)

# Live open-data feed (DShield/ISC + abuse.ch + ip-api.com). When feeds are
# unreachable or stale the engine falls back to the documented simulation
# and the UI badge follows the actual mode. See docs/LIVE_FEED.md.
live_feed = None
if config.LIVE_FEED:
    live_feed = LiveFeed(interval=config.LIVE_FEED_INTERVAL,
                         geo_enabled=config.LIVE_GEO)
    engine.attach_live_feed(live_feed)

_started = False


def start_background():
    """Idempotent background start (guards against Flask double-import)."""
    global _started
    if _started:
        return
    _started = True
    engine.start()
    news_feed.start()
    speed.start()
    if live_feed is not None:
        live_feed.start()


# --------------------------------------------------------------- cache/headers
@app.after_request
def harden(resp):
    """Cache policy (F-06) + baseline security headers."""
    if resp.mimetype == "text/html":
        resp.headers["Cache-Control"] = "no-store"
    elif request.path.startswith("/static/"):
        resp.headers.setdefault("Cache-Control", "public, max-age=3600")
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault("Content-Security-Policy",
                            "default-src 'self'; "
                            "style-src 'self' https://fonts.googleapis.com; "
                            "font-src 'self' https://fonts.gstatic.com data:; "
                            "img-src 'self' data:; "
                            "connect-src 'self'; "
                            "frame-ancestors 'none'; base-uri 'self'")
    return resp


# --------------------------------------------------------------- page
@app.route("/")
def index():
    start_background()
    return render_template("index.html", v=V, mode=assistant.mode,
                           badge=assistant.badge)


# --------------------------------------------------------------- REST
@app.route("/api/state")
def api_state():
    start_background()
    payload = engine.snapshot()
    payload["news"] = news_feed.snapshot()
    payload["speed"] = speed.snapshot()
    payload["assistant"] = {"mode": assistant.mode, "badge": assistant.badge}
    payload["version"] = V
    payload["feed"] = engine.feed_snapshot()
    return jsonify(payload)


@app.route("/api/news")
def api_news():
    start_background()
    return jsonify(news_feed.snapshot())


@app.route("/api/chat", methods=["POST"])
def api_chat():
    start_background()
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", ""))
    lang = "ar" if str(data.get("lang", "en")).lower().startswith("ar") else "en"

    if not message.strip():
        return jsonify({"error": "empty message"}), 400
    if len(message) > config.CHAT_MAX_LEN:
        return jsonify({"error": "message too long"}), 400
    if not _rate_ok(request.remote_addr or "?"):
        return jsonify({"error": "rate limited"}), 429

    try:
        text, mode = assistant.reply(message, lang)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"reply": text, "mode": mode})


@app.route("/api/speed/test", methods=["POST"])
def api_speed_test():
    start_background()
    return jsonify(speed.run_download_test())


@app.route("/api/health")
def api_health():
    start_background()
    try:
        with open("/proc/self/status", "r", encoding="utf-8") as fh:
            rss = next(line for line in fh if line.startswith("VmRSS:"))
        rss_mb = round(int(rss.split()[1]) / 1024, 1)
    except Exception:
        rss_mb = None
    return jsonify({
        "status": "ok", "version": V,
        "feed": engine.feed_snapshot(),
        "uptime_s": int(time.time() - engine.started_at),
        "rss_mb": rss_mb,
        "mode": assistant.mode,
    })


# --------------------------------------------------------------- SSE
@app.route("/api/stream")
def api_stream():
    start_background()
    q = engine.subscribe()

    def gen():
        try:
            yield "retry: 3000\n\n"
            while True:
                try:
                    frame = q.get(timeout=15)
                except Exception:
                    yield ": keepalive\n\n"
                    continue
                attacks, uae = frame.get("attacks", []), frame.get("uae", [])
                if attacks:
                    yield "event: attacks\ndata: " + json.dumps(
                        {"events": attacks}, separators=(",", ":")) + "\n\n"
                if uae:
                    yield "event: uae\ndata: " + json.dumps(
                        {"hits": uae}, separators=(",", ":")) + "\n\n"
                level, score = engine.threat_level()
                yield "event: stats\ndata: " + json.dumps(
                    {"rate": round(engine.rate_ema, 1), "threat": {"level": level, "score": score},
                     "uae_total": engine.uae_total,
                     "events_total": sum(engine.type_counts.values()),
                     "feed": engine.feed_snapshot()},
                    separators=(",", ":")) + "\n\n"
        finally:
            engine.unsubscribe(q)

    return Response(gen(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-store",
                             "X-Accel-Buffering": "no"})


# --------------------------------------------------------------- chat limiter
_chat_log = {}
_chat_lock = threading.Lock()


def _rate_ok(client):
    now = time.time()
    with _chat_lock:
        dq = _chat_log.setdefault(client, deque())
        while dq and dq[0] < now - config.CHAT_RATE_WINDOW:
            dq.popleft()
        if len(dq) >= config.CHAT_RATE_LIMIT:
            return False
        dq.append(now)
        return True


# --------------------------------------------------------------- main
def _open_browser(url):
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()


if __name__ == "__main__":
    start_background()
    url = f"http://127.0.0.1:{config.PORT}"
    if config.OPEN_BROWSER:
        _open_browser(url)
    print(f"CyberMap AI v{V} - {url}  (feed: {engine.feed_mode})")
    app.run(host=config.HOST, port=config.PORT, threaded=True, use_reloader=False)
