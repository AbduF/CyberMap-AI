"""CyberMap AI threat engine.

Statistically-realistic attack simulation: weighted countries, time-of-day
patterns, burst campaigns, realistic ports/protocols. Honest by design - the
UI labels this feed as simulated.

QA fixes folded in:
- F-03: forecast "likely vectors" shares computed from real per-type counts.
- F-07: per-tick EMA makes rates live from the first seconds (no minute buckets).
"""
import math
import random
import threading
import time
import queue
from collections import deque

from core.geo import (ATTACK_TYPES, COUNTRIES, EMIRATES, SEVERITY_ORDER,
                      UAE_CITIES, type_by_key, country, weighted_choice)

THREAT_LEVELS = ["Low", "Guarded", "Elevated", "High", "Severe"]

# Multiplier per hour of day (local server time) - SOC reality: quiet nights.
HOUR_MULTIPLIER = [
    0.55, 0.50, 0.45, 0.42, 0.40, 0.45, 0.60, 0.75,
    0.90, 1.00, 1.10, 1.15, 1.20, 1.15, 1.10, 1.15,
    1.25, 1.30, 1.20, 1.10, 1.00, 0.90, 0.80, 0.65,
]

BASE_EVENTS_PER_TICK = 7      # baseline events per engine tick
EMA_ALPHA = 0.25              # per-tick EMA responsiveness
HISTORY = 2000


class AttackEvent(dict):
    """Plain dict with fixed shape - keeps SSE JSON contract stable."""


class Campaign:
    """A burst campaign: one type, one origin, temporary rate multiplier."""

    def __init__(self, type_key, src_iso, multiplier, ends_at):
        self.type_key = type_key
        self.src_iso = src_iso
        self.multiplier = multiplier
        self.ends_at = ends_at

    def active(self, now):
        return now < self.ends_at


class AttackEngine:
    def __init__(self, interval=1.5, seed=None):
        self.interval = max(0.5, float(interval))
        self.rng = random.Random(seed)
        self.lock = threading.RLock()
        self.events = deque(maxlen=HISTORY)
        self.uae_hits = deque(maxlen=200)
        self.type_counts = {t["key"]: 0 for t in ATTACK_TYPES}
        self.minute_buckets = deque(maxlen=120)   # (minute_ts, count)
        self.current_minute = None
        self.current_minute_count = 0
        self.rate_ema = 0.0                        # events / minute, live
        self.started_at = time.time()
        self.campaign = None
        self.subscribers = set()
        self.sources_seen = deque(maxlen=1000)
        self.uae_total = 0
        self.live_feed = None            # optional core.live_feed.LiveFeed
        self.feed_mode = "simulated"     # "live" | "simulated"
        self.live_info = {}              # last LiveFeed.status() snapshot
        self._stop = threading.Event()
        self._thread = None

    # ------------------------------------------------------------- lifecycle
    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, daemon=True,
                                            name="cybermap-engine")
            self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.is_set():
            self.tick()
            self._stop.wait(self.interval)

    # ------------------------------------------------------------- live feed
    def attach_live_feed(self, feed):
        """Register a core.live_feed.LiveFeed (duck-typed; wired in app.py)."""
        self.live_feed = feed

    def feed_snapshot(self):
        """Feed status for API consumers: mode, providers, real rates."""
        info = dict(self.live_info or {})
        info["mode"] = self.feed_mode
        info["live"] = self.feed_mode == "live"
        return info

    # ------------------------------------------------------------- simulation
    def _time_multiplier(self, now=None):
        return HOUR_MULTIPLIER[time.localtime(now).tm_hour]

    def _maybe_campaign(self, now):
        if self.campaign and not self.campaign.active(now):
            self.campaign = None
        if self.campaign is None and self.rng.random() < 0.012:
            t = self.rng.choice(ATTACK_TYPES)
            src = self.rng.choice(["CN", "RU", "IR", "KP", "BR", "VN", "TR"])
            self.campaign = Campaign(t["key"], src,
                                     multiplier=self.rng.uniform(2.0, 3.5),
                                     ends_at=now + self.rng.uniform(45, 150))

    def _make_event(self, now=None):
        """Create one engine event (also the documented adapter shape for
        plugging real feeds: reuse core.attack_engine.AttackEngine._make_event
        output keys from sources such as AbuseIPDB / GreyNoise / IDS)."""
        now = now or time.time()
        self._maybe_campaign(now)

        if self.campaign and self.rng.random() < 0.45:
            atk = type_by_key(self.campaign.type_key)
            src_iso = self.campaign.src_iso
        else:
            atk = self._pick_type()
            src_iso = self._pick_source(now)

        dst_iso = self._pick_target(now)
        src, dst = country(src_iso), country(dst_iso)
        port = self.rng.choice(atk["ports"])
        ev = AttackEvent(
            ts=round(now, 3),
            type=atk["key"],
            severity=atk["severity"],
            src=src_iso, src_en=src["en"], src_ar=src["ar"],
            dst=dst_iso, dst_en=dst["en"], dst_ar=dst["ar"],
            lat=dst["lat"], lon=dst["lon"],
            src_lat=src["lat"], src_lon=src["lon"],
            port=port, protocol=atk["protocol"],
        )
        return ev, atk, src_iso

    def _pick_type(self):
        # Base weights favor noisy low-severity scans less than real SOC mixes;
        # keep a stable, believable distribution.
        weights = {
            "port_scan": 0.16, "phishing": 0.13, "brute_force": 0.12,
            "ddos": 0.11, "malware": 0.11, "xss": 0.07, "mitm": 0.06,
            "sql_injection": 0.06, "credential_stuffing": 0.06,
            "botnet_c2": 0.05, "ransomware": 0.04, "zero_day": 0.03,
        }
        types = list(weights.items())
        total = sum(w for _, w in types)
        roll = self.rng.random() * total
        acc = 0.0
        for key, w in types:
            acc += w
            if roll <= acc:
                return type_by_key(key)
        return type_by_key("port_scan")

    def _pick_source(self, now):
        if self.campaign and self.campaign.active(now):
            return self.campaign.src_iso
        items = [{"iso": iso, "src": c["src"]} for iso, c in COUNTRIES.items()]
        return weighted_choice(items, "src", self.rng)["iso"]

    def _pick_target(self, now):
        items = [{"iso": iso, "tgt": c["tgt"]} for iso, c in COUNTRIES.items()]
        return weighted_choice(items, "tgt", self.rng)["iso"]

    # ------------------------------------------------------------- tick
    def _uae_hit(self, ev, atk, rng):
        """Local UAE-panel hit (labeled simulation - see docs/LIVE_FEED.md)."""
        city = weighted_choice(UAE_CITIES, "w", rng)
        emirate = self._emirate_for_city(city)
        return {
            "ts": ev["ts"], "city_en": city["en"], "city_ar": city["ar"],
            "emirate_key": emirate["key"],
            "type": ev["type"], "type_en": atk["en"], "type_ar": atk["ar"],
            "severity": ev["severity"],
            "src_en": ev["src_en"], "src_ar": ev["src_ar"],
            "lat": city["lat"], "lon": city["lon"],
        }

    def tick(self):
        now = time.time()
        with self.lock:
            batch, uae_batch = [], []

            # follow the live-feed mode when one is attached
            if self.live_feed is not None:
                st = self.live_feed.status()
                self.feed_mode = "live" if st.get("live") else "simulated"
                self.live_info = st

            if self.feed_mode == "live" and self.live_feed is not None:
                # ---- real open-data mode -------------------------------
                n_live = self.live_feed.tick_events(self.rng, self.interval)
                for ev in self.live_feed.make_events(n_live, self.rng):
                    self.events.append(ev)
                    self.type_counts[ev["type"]] += 1
                    self.sources_seen.append(ev["src"])
                    batch.append(ev)
                n = len(batch)
                # UAE panel keeps a labeled local simulation: no open feed
                # discloses per-country victim data (docs/LIVE_FEED.md)
                for _ in range(3):
                    sim_ev, sim_atk, _src = self._make_event(now)
                    if sim_ev["dst"] == "AE":
                        hit = self._uae_hit(sim_ev, sim_atk, self.rng)
                        self.uae_hits.append(hit)
                        self.uae_total += 1
                        uae_batch.append(hit)
                        break
            else:
                # ---- documented simulation mode ------------------------
                mult = self._time_multiplier(now)
                if self.campaign and self.campaign.active(now):
                    mult *= self.campaign.multiplier
                n = max(0, int(self.rng.gauss(BASE_EVENTS_PER_TICK * mult, 1.6)))
                for _ in range(n):
                    ev, atk, _src = self._make_event(now)
                    self.events.append(ev)
                    self.type_counts[ev["type"]] += 1
                    self.sources_seen.append(ev["src"])
                    batch.append(ev)
                    if ev["dst"] == "AE":
                        hit = self._uae_hit(ev, atk, self.rng)
                        self.uae_hits.append(hit)
                        self.uae_total += 1
                        uae_batch.append(hit)

            # minute buckets for the forecast
            minute = int(now // 60)
            if self.current_minute != minute:
                if self.current_minute is not None:
                    self.minute_buckets.append((self.current_minute,
                                                self.current_minute_count))
                self.current_minute = minute
                self.current_minute_count = 0
            self.current_minute_count += n

            # per-tick EMA -> rates are live from the first seconds (F-07)
            instant_rate = n * (60.0 / self.interval)
            self.rate_ema = (EMA_ALPHA * instant_rate) + (1 - EMA_ALPHA) * self.rate_ema

        if self.subscribers and (batch or uae_batch):
            frame = {"attacks": batch, "uae": uae_batch}
            for q in list(self.subscribers):
                try:
                    q.put_nowait(frame)
                except queue.Full:
                    pass
        return n

    def _emirate_for_city(self, city):
        name = city["en"]
        mapping = {
            "Dubai": "dubai", "Abu Dhabi": "abu_dhabi", "Sharjah": "sharjah",
            "Ajman": "ajman", "Fujairah": "fujairah",
            "Ras Al Khaimah": "ras_al_khaimah", "Umm Al Quwain": "umm_al_quwain",
        }
        if name in mapping:
            return next(e for e in EMIRATES if e["key"] == mapping[name])
        return EMIRATES[0]  # Al Ain -> Abu Dhabi emirate

    # ------------------------------------------------------------- analytics
    def threat_level(self):
        """Rate + severity mix -> Low..Severe."""
        with self.lock:
            rate = self.rate_ema
            recent = list(self.events)[-120:]
        if not recent:
            return "Low", 0.0
        sev_score = sum(SEVERITY_ORDER[e["severity"]] for e in recent) / (len(recent) * 3.0)
        score = min(1.0, (rate / 900.0) * 0.6 + sev_score * 0.55)
        idx = min(4, int(score * 5))
        return THREAT_LEVELS[idx], round(score, 3)

    def forecast(self):
        """60-minute regression: volume, trend, confidence, likely vectors.

        F-03: vector shares come from real per-type counts of the last hour.
        """
        with self.lock:
            buckets = list(self.minute_buckets)
            recent_counts = {k: 0 for k in self.type_counts}
            horizon = time.time() - 3600
            for ev in reversed(self.events):
                if ev["ts"] < horizon:
                    break
                recent_counts[ev["type"]] += 1

        if len(buckets) >= 6:
            xs = [b[0] for b in buckets]
            ys = [b[1] for b in buckets]
            x0 = xs[0]
            xs_n = [x - x0 for x in xs]
            n = len(xs_n)
            mean_x = sum(xs_n) / n
            mean_y = sum(ys) / n
            sxx = sum((x - mean_x) ** 2 for x in xs_n)
            sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs_n, ys))
            slope = sxy / sxx if sxx else 0.0
            intercept = mean_y - slope * mean_x
            expected = max(0.0, intercept + slope * (xs_n[-1] + 60)) if n else 0.0
            ss_tot = sum((y - mean_y) ** 2 for y in ys)
            ss_res = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs_n, ys))
            r2 = 1.0 - (ss_res / ss_tot) if ss_tot else 0.0
            r2 = max(0.0, min(1.0, r2))
        else:
            expected = self.rate_ema
            slope = 0.0
            r2 = 0.5
            x0 = 0

        # live mode: scale the trickle-based regression up to the real
        # reported volume (disclosed in docs/LIVE_FEED.md)
        if self.feed_mode == "live" and self.rate_ema > 0:
            real = float((self.live_info or {}).get("real_rate_per_min") or 0)
            if real > 0:
                expected = expected * (real / self.rate_ema)

        if slope > 0.15:
            trend = "up"
        elif slope < -0.15:
            trend = "down"
        else:
            trend = "stable"

        total = sum(recent_counts.values()) or 1
        ranked = sorted(recent_counts.items(), key=lambda kv: kv[1], reverse=True)
        vectors = [{"key": k, "share": round(v / total, 4)}
                   for k, v in ranked[:3] if v > 0]
        if not vectors:
            vectors = [{"key": "port_scan", "share": 1.0}]

        return {
            "expected_volume": int(round(expected)),
            "trend": trend,
            "confidence": round(r2, 2),
            "likely_vectors": vectors,
            "horizon_minutes": 60,
        }

    # ------------------------------------------------------------- snapshots
    def snapshot(self):
        now = time.time()
        level, score = self.threat_level()
        with self.lock:
            events = list(self.events)
        recent_5m = [e for e in events if e["ts"] > now - 300]
        sources_active = len(set(e["src"] for e in recent_5m))

        total = sum(self.type_counts.values()) or 1
        top_types = sorted(self.type_counts.items(),
                           key=lambda kv: kv[1], reverse=True)
        types_payload = []
        for key, count in top_types:
            t = type_by_key(key)
            types_payload.append({
                "key": key, "en": t["en"], "ar": t["ar"],
                "severity": t["severity"], "count": count,
                "share": round(count / total, 4),
            })

        def top_countries(field, limit=10):
            counts = {}
            for e in recent_5m:
                iso = e[field]
                if iso is None:      # live events have no disclosed target
                    continue
                counts[iso] = counts.get(iso, 0) + 1
            ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:limit]
            out = []
            for iso, count in ranked:
                c = country(iso)
                out.append({"iso": iso, "en": c["en"], "ar": c["ar"],
                            "count": count,
                            "lat": c["lat"], "lon": c["lon"]})
            return out

        return {
            "rate": round(self.rate_ema, 1),
            "threat": {"level": level, "score": score},
            "active_sources": sources_active,
            "events_total": sum(self.type_counts.values()),
            "uae_total": self.uae_total,
            "uptime_s": int(now - self.started_at),
            "types": types_payload,
            "top_sources": top_countries("src"),
            "top_targets": top_countries("dst"),
            "uae_hits": list(self.uae_hits)[-12:],
            "recent": events[-40:],
            "forecast": self.forecast(),
            "feed": self.feed_snapshot(),
        }

    # ------------------------------------------------------------- SSE
    def subscribe(self):
        q = queue.Queue(maxsize=256)
        with self.lock:
            self.subscribers.add(q)
        return q

    def unsubscribe(self, q):
        with self.lock:
            self.subscribers.discard(q)
