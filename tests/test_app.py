"""All Flask routes: index/state/news/chat/health + 400 handling + cache and
security headers + static asset versioning (test 12 of the documented suite)."""
import re

import pytest

from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_flask_routes(client):
    # index: 200, no-store, versioned asset URLs, canvas present
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["Cache-Control"] == "no-store"
    assert "Content-Security-Policy" in r.headers
    html = r.get_data(as_text=True)
    assert 'id="worldmap"' in html
    assert 'id="feedBadge"' in html
    assert re.search(r'static/css/style\.css\?v=1\.0\.4', html)

    # state: full bootstrap contract
    r = client.get("/api/state")
    assert r.status_code == 200
    s = r.get_json()
    for key in ("rate", "threat", "types", "top_sources", "top_targets",
                "uae_hits", "recent", "forecast", "news", "speed",
                "assistant", "version", "feed"):
        assert key in s, f"state missing {key}"
    # feed contract: honest mode reporting (live open data or simulation)
    assert s["feed"]["mode"] in ("live", "simulated")
    assert isinstance(s["feed"]["live"], bool)
    assert isinstance(s["feed"].get("providers"), dict)
    assert s["assistant"]["mode"] in ("local", "ai")

    # news
    r = client.get("/api/news")
    assert r.status_code == 200
    n = r.get_json()
    assert "live" in n and "uae" in n["items"] and "global" in n["items"]

    # health
    r = client.get("/api/health")
    assert r.status_code == 200
    h = r.get_json()
    assert h["status"] == "ok" and h["version"] == "1.0.4"
    assert h["feed"]["mode"] in ("live", "simulated")

    # chat: empty message -> 400 (HTTP contract)
    r = client.post("/api/chat", json={"message": "   "})
    assert r.status_code == 400
    # valid message -> local analyst reply
    r = client.post("/api/chat", json={"message": "Give me a situation report",
                                       "lang": "en"})
    assert r.status_code == 200
    body = r.get_json()
    assert body["mode"] == "local" and body["reply"]

    # static assets: versioned + 1 h cache header (F-06)
    r = client.get("/static/js/main.js?v=1.0.4")
    assert r.status_code == 200
    assert "max-age=3600" in r.headers.get("Cache-Control", "")

    # SSE: first bytes carry the retry hint
    r = client.get("/api/stream")
    assert r.status_code == 200
    assert r.mimetype == "text/event-stream"
