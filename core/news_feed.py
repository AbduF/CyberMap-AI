"""CyberMap AI news feed: RSS fetcher + bundled offline fallback snapshot.

QA fixes folded in:
- F-04: per-language filtering so Arabic headlines never leak into the English
  tab; graceful behavior when fewer than 3 items remain.
"""
import html
import json
import os
import re
import threading
import time

import feedparser
import requests

FALLBACK_PATH = os.path.join(os.path.dirname(__file__), "..", "static", "data", "news_fallback.json")
FETCH_INTERVAL = 600          # retry / refresh every 10 minutes
TIMEOUT = 8
MAX_PER_TAB_LANG = 5

TAG_RE = re.compile(r"<[^>]+>")

FEEDS = [
    {"tab": "uae",    "lang": "en", "source": "Google News UAE",
     "url": "https://news.google.com/rss/search?q=cybersecurity+OR+cyberattack+UAE&hl=en-AE&gl=AE&ceid=AE:en"},
    {"tab": "uae",    "lang": "ar", "source": "أخبار جوجل الإمارات",
     "url": "https://news.google.com/rss/search?q=الأمن+السيبراني+الإمارات&hl=ar&gl=AE&ceid=AE:ar"},
    {"tab": "global", "lang": "en", "source": "The Hacker News",
     "url": "https://feeds.feedburner.com/TheHackersNews"},
    {"tab": "global", "lang": "en", "source": "KrebsOnSecurity",
     "url": "https://krebsonsecurity.com/feed/"},
]


def _clean(text):
    text = html.unescape(text or "")
    return re.sub(r"\s+", " ", TAG_RE.sub("", text)).strip()


class NewsFeed:
    def __init__(self):
        self.lock = threading.Lock()
        self.items = {"uae": [], "global": []}
        self.live = False
        self.fetched_at = None
        self.last_error = None
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, daemon=True,
                                            name="cybermap-news")
            self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.is_set():
            self.refresh()
            self._stop.wait(FETCH_INTERVAL)

    # ------------------------------------------------------------- fetching
    def _fetch_feed(self, feed):
        resp = requests.get(feed["url"], timeout=TIMEOUT,
                            headers={"User-Agent": "CyberMapAI/1.0.4"})
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        out = []
        for entry in parsed.entries[:MAX_PER_TAB_LANG]:
            title = _clean(entry.get("title", ""))
            if not title:
                continue
            out.append({
                "id": entry.get("id", entry.get("link", title)),
                "title": title,
                "source": feed["source"],
                "url": entry.get("link", ""),
                "published": entry.get("published", ""),
                "ts": time.mktime(entry.get("published_parsed")) if entry.get("published_parsed") else time.time(),
                "lang": feed["lang"],
                "tab": feed["tab"],
            })
        return out

    def refresh(self):
        collected = {"uae": [], "global": []}
        ok = False
        err = None
        for feed in FEEDS:
            try:
                items = self._fetch_feed(feed)
                collected[feed["tab"]].extend(items)
                if items:
                    ok = True
            except Exception as exc:      # network down, bad feed, parse error
                err = str(exc)[:120]
        if ok:
            with self.lock:
                self.items = collected
                self.live = True
                self.fetched_at = time.time()
                self.last_error = None
        else:
            self.load_fallback(reason=err)

    def load_fallback(self, reason=None):
        """Bundle snapshot - the honest 'cached' state, never fake-live."""
        try:
            with open(FALLBACK_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as exc:
            with self.lock:
                self.items = {"uae": [], "global": []}
                self.live = False
                self.last_error = str(exc)[:120]
            return
        with self.lock:
            self.items = {"uae": data.get("uae", []), "global": data.get("global", [])}
            self.live = False
            self.fetched_at = None
            self.last_error = reason or "offline"

    # ------------------------------------------------------------- snapshot
    def snapshot(self):
        with self.lock:
            items = {tab: list(entries) for tab, entries in self.items.items()}
            live = self.live
            fetched_at = self.fetched_at
            err = self.last_error
        now = time.time()
        for tab, entries in items.items():
            entries.sort(key=lambda i: i.get("ts", 0), reverse=True)
            for i in entries:
                age = max(0, int(now - i.get("ts", now)))
                i["age_min"] = age // 60
        return {"live": live, "fetched_at": fetched_at, "error": err,
                "items": items}
