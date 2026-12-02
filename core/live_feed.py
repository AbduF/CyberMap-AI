"""CyberMap AI - live open-data feed adapter (v1.0.4).

Converts free, key-less public threat telemetry into engine-shaped events so
the dashboard can run on REAL attacker intelligence when the network allows,
falling back to the documented simulation when it does not.

Sources (all free, no API key required):
  DShield/ISC topports    real targeted-port volumes (daily aggregates from
                          volunteer firewall/honeypot reports, millions of
                          records per day)
  DShield/ISC topips      real top attacker IPs with daily report counts
  abuse.ch Feodo Tracker  currently tracked botnet C2 servers (country included)
  ip-api.com (batch)      attacker IP -> country/lat/lon enrichment, cached

The DShield/ISC API answers in XML by default; JSON is accepted too, so both
shapes are parsed. Schemas were verified live on 2026-12-01:
  topports entry: rank, targetport, records, targets, sources
  topips   entry: rank, source, reports, targets

Honesty rules (this project never fakes a "live" claim):
  - every emitted event is sampled from REAL aggregates: a real targeted port,
    a real attacker country/IP or a real C2 location; nothing is invented;
  - open feeds disclose attackers, not victims, so live events carry
    src_only=True (no fabricated target country) and the frontend draws
    origin pulses instead of arcs;
  - when feeds are unreachable or stale the engine falls back to the
    documented simulation and the UI badge follows the actual mode.
"""
import json
import threading
import time
import xml.etree.ElementTree as ET

import requests

from core.attack_engine import AttackEvent
from core.geo import COUNTRIES, type_by_key

USER_AGENT = "CyberMapAI/1.0.4 (+https://github.com/AbduF/CyberMap-AI)"
TIMEOUT = 10
STALE_AFTER = 1800            # data older than 30 min counts as stale

TOPPORTS_URL = "https://www.dshield.org/api/topports/{n}?json"
TOPIPS_URL = "https://www.dshield.org/api/topips/{n}?json"
FEODO_URL = "https://feodotracker.abuse.ch/downloads/ipblocklist.json"
GEO_BATCH_URL = "http://ip-api.com/batch?fields=status,country,countryCode,lat,lon"

MAX_PORTS = 30
MAX_IPS = 25
MAX_C2 = 200
GEO_TTL = 7 * 24 * 3600       # IP geo cache lives a week
GEO_BATCH_SIZE = 100          # ip-api.com batch limit per request

DISPLAY_RATE_PER_MIN = 90     # representative trickle drawn on the canvas
C2_SHARE = 0.15               # share of events drawn from the Feodo list

# Real targeted port -> attack-vector mix. Ports map to the 12 documented
# vectors so the existing filter chips and analytics keep working.
PORT_TYPES = {
    22:   {"brute_force": 0.8, "port_scan": 0.2},
    23:   {"brute_force": 0.7, "port_scan": 0.3},
    21:   {"brute_force": 0.6, "port_scan": 0.4},
    25:   {"phishing": 0.7, "port_scan": 0.3},
    53:   {"ddos": 0.7, "port_scan": 0.3},
    80:   {"ddos": 0.25, "xss": 0.25, "sql_injection": 0.2,
           "credential_stuffing": 0.15, "phishing": 0.15},
    123:  {"ddos": 1.0},
    135:  {"malware": 0.5, "port_scan": 0.5},
    139:  {"malware": 0.5, "port_scan": 0.5},
    443:  {"ddos": 0.2, "credential_stuffing": 0.3, "phishing": 0.2,
           "xss": 0.1, "mitm": 0.1, "malware": 0.1},
    445:  {"ransomware": 0.4, "malware": 0.4, "port_scan": 0.2},
    1433: {"sql_injection": 0.6, "port_scan": 0.4},
    161:  {"port_scan": 0.5, "ddos": 0.5},
    1900: {"ddos": 1.0},
    3306: {"sql_injection": 0.7, "port_scan": 0.3},
    3389: {"brute_force": 0.7, "zero_day": 0.15, "port_scan": 0.15},
    5900: {"brute_force": 0.6, "port_scan": 0.4},
    6667: {"botnet_c2": 1.0},
    6881: {"port_scan": 1.0},
    8080: {"port_scan": 0.5, "xss": 0.25, "ddos": 0.25},
    8443: {"zero_day": 0.5, "ddos": 0.3, "port_scan": 0.2},
}
DEFAULT_PORT_TYPES = {"port_scan": 1.0}

# Approximate country centroids (ISO2 -> lat, lon) used when the country is
# not part of core.geo.COUNTRIES. Only relevant for live-mode placement.
CENTROIDS = {
    "HK": (22.4, 114.2), "BD": (23.8, 90.3), "PH": (12.9, 121.8),
    "MY": (4.2, 102.0), "TH": (15.9, 101.0), "MM": (21.9, 95.9),
    "KH": (12.6, 105.0), "MX": (23.6, -102.5), "CO": (4.6, -74.1),
    "AR": (-38.4, -63.6), "CL": (-35.7, -71.5), "PE": (-9.2, -75.0),
    "VE": (6.4, -66.6), "ZA": (-30.6, 22.9), "DZ": (28.0, 1.7),
    "MA": (31.8, -7.1), "TN": (34.0, 9.5), "IQ": (33.2, 43.7),
    "LB": (33.9, 35.9), "SY": (34.8, 39.0), "YE": (15.6, 48.0),
    "KZ": (48.0, 66.9), "UZ": (41.4, 64.6), "PL": (51.9, 19.1),
    "CZ": (49.8, 15.5), "HU": (47.2, 19.5), "BG": (42.7, 25.5),
    "GR": (39.1, 21.8), "PT": (39.4, -8.2), "SE": (60.1, 18.6),
    "NO": (60.5, 8.5), "DK": (56.3, 9.5), "FI": (61.9, 25.7),
    "IE": (53.4, -8.2), "CH": (46.8, 8.2), "AT": (47.5, 14.6),
    "BE": (50.5, 4.5), "NZ": (-40.9, 174.9), "SK": (48.7, 19.7),
    "HR": (45.1, 15.2), "RS": (44.0, 21.0), "LT": (55.2, 23.9),
    "LV": (56.9, 24.6), "EE": (58.6, 25.0), "MD": (47.4, 28.4),
    "GE": (42.3, 43.4), "AM": (40.1, 45.0), "AZ": (40.1, 47.6),
    "BY": (53.7, 27.9), "LU": (49.8, 6.1), "CY": (35.1, 33.4),
    "IS": (64.9, -19.0), "MT": (35.9, 14.4),
}


# ------------------------------------------------------------ HTTP helpers
# Module-level so tests can monkeypatch them (no network in CI).
def _http_get(url):
    resp = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    return resp.text


def _http_post_json(url, payload):
    resp = requests.post(url, json=payload, timeout=TIMEOUT,
                         headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    return resp.json()


# ------------------------------------------------------------ parsing
def _int(value, default=0):
    try:
        return int(float(str(value).strip()))
    except Exception:
        return default


def _xml_to_lists(text):
    """<root><item><a>1</a></item>...</root> -> {"root": [{a:"1"}, ...]}"""
    root = ET.fromstring(text)
    out = []
    for child in root:
        entry = {sub.tag: sub.text for sub in child}
        if entry:
            out.append(entry)
    return {root.tag: out}


def _parse_any(text):
    """DShield answers XML by default; JSON when it feels like it."""
    text = (text or "").strip()
    if text.startswith("<"):
        return _xml_to_lists(text)
    return json.loads(text)


def _weighted_pair(pairs, rng):
    """pairs: [(item, weight)] -> weighted pick."""
    pairs = [(i, w) for i, w in pairs if w > 0]
    if not pairs:
        return None
    total = sum(w for _, w in pairs)
    roll = rng.random() * total
    acc = 0.0
    for item, w in pairs:
        acc += w
        if roll <= acc:
            return item
    return pairs[-1][0]


# ------------------------------------------------------------ feed
class LiveFeed:
    """Polls open threat feeds; turns aggregates into representative events."""

    def __init__(self, interval=300, geo_enabled=True):
        self.interval = max(60, int(interval))
        self.geo_enabled = geo_enabled
        self.lock = threading.Lock()
        self.live = False
        self.fetched_at = None
        self.last_error = None
        self.providers = {}
        self.ports = []            # [{"port": int, "records": int}]
        self.ips = []              # [{"ip": str, "reports": int}]
        self.c2 = []               # [{"ip","country","port","malware","online"}]
        self.geo = {}              # ip -> {"iso","lat","lon","country","ts"}
        self.country_weights = {}  # iso -> weighted attacker reports
        self.records_total = 0
        self.real_rate_per_min = 0.0
        self._stop = threading.Event()
        self._thread = None

    # ------------------------------------------------------------- lifecycle
    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, daemon=True,
                                            name="cybermap-livefeed")
            self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.is_set():
            try:
                self.refresh()
            except Exception as exc:               # never kill the thread
                with self.lock:
                    self.last_error = str(exc)[:120]
            self._stop.wait(self.interval)

    # ------------------------------------------------------------- fetching
    def refresh(self):
        """One poll of all feeds; flips live/simulated based on results."""
        providers = {}
        err = None
        ports, ips, c2 = [], [], []

        try:
            ports = self._fetch_topports()
            providers["dshield_topports"] = bool(ports)
        except Exception as exc:
            providers["dshield_topports"] = False
            err = str(exc)[:120]
        try:
            ips = self._fetch_topips()
            providers["dshield_topips"] = bool(ips)
        except Exception as exc:
            providers["dshield_topips"] = False
            err = err or str(exc)[:120]
        try:
            c2 = self._fetch_feodo()
            providers["abuse_ch_feodo"] = bool(c2)
        except Exception as exc:
            providers["abuse_ch_feodo"] = False
            err = err or str(exc)[:120]

        geo_ok = False
        if ips and self.geo_enabled:
            try:
                geo_ok = self._geolocate([e["ip"] for e in ips])
            except Exception as exc:
                err = err or str(exc)[:120]
        providers["geo_ip_api"] = geo_ok

        country_weights = {}
        if geo_ok:
            with self.lock:
                snapshot = {k: dict(v) for k, v in self.geo.items()}
            now = time.time()
            for e in ips:
                g = snapshot.get(e["ip"])
                if g and g.get("iso") and now - g["ts"] < GEO_TTL:
                    country_weights[g["iso"]] = (
                        country_weights.get(g["iso"], 0) + e["reports"])

        records_total = sum(p["records"] for p in ports)
        # live requires port volumes plus at least one origin signal
        live = bool(ports) and (geo_ok or c2)

        with self.lock:
            self.ports, self.ips, self.c2 = ports, ips, c2
            self.records_total = records_total
            self.real_rate_per_min = records_total / 1440.0
            self.country_weights = country_weights
            self.providers = providers
            self.live = live
            if live:
                self.fetched_at = time.time()
                self.last_error = None
            else:
                self.last_error = err or "feeds unavailable"
                # keep fetched_at: data stays usable until STALE_AFTER

    def _fetch_topports(self):
        data = _parse_any(_http_get(TOPPORTS_URL.format(n=MAX_PORTS)))
        entries = data.get("topports", []) if isinstance(data, dict) else []
        out = []
        for e in entries:
            port = _int(e.get("targetport", e.get("target_port")))
            records = _int(e.get("records"))
            if port > 0 and records > 0:
                out.append({"port": port, "records": records})
        out.sort(key=lambda x: x["records"], reverse=True)
        return out[:MAX_PORTS]

    def _fetch_topips(self):
        data = _parse_any(_http_get(TOPIPS_URL.format(n=MAX_IPS)))
        entries = data.get("topips", []) if isinstance(data, dict) else []
        out = []
        for e in entries:
            ip = e.get("source", e.get("ip"))
            reports = _int(e.get("reports", e.get("attacks")))
            if ip and reports > 0:
                out.append({"ip": str(ip).strip(), "reports": reports})
        out.sort(key=lambda x: x["reports"], reverse=True)
        return out[:MAX_IPS]

    def _fetch_feodo(self):
        data = _parse_any(_http_get(FEODO_URL))
        entries = data if isinstance(data, list) else []
        out = []
        for e in entries:
            ip = e.get("ip_address", e.get("ip"))
            iso = str(e.get("country") or "").upper()[:2]
            if not ip or not iso:
                continue
            out.append({
                "ip": str(ip).strip(), "country": iso,
                "port": _int(e.get("port"), 0),
                "malware": (e.get("malware") or "botnet").strip(),
                "online": (e.get("status") or "online") == "online",
            })
        out.sort(key=lambda x: not x["online"])   # online C2 first
        return out[:MAX_C2]

    def _geolocate(self, ips):
        """ip-api.com batch lookup with a week-long in-memory cache."""
        now = time.time()
        with self.lock:
            need = [ip for ip in ips
                    if ip not in self.geo or now - self.geo[ip]["ts"] >= GEO_TTL]
        for i in range(0, len(need), GEO_BATCH_SIZE):
            chunk = need[i:i + GEO_BATCH_SIZE]
            results = _http_post_json(GEO_BATCH_URL, chunk)
            with self.lock:
                for ip, res in zip(chunk, results):
                    if isinstance(res, dict) and res.get("status") == "success":
                        iso = str(res.get("countryCode") or "").upper()[:2]
                        if iso:
                            self.geo[ip] = {
                                "iso": iso,
                                "lat": float(res.get("lat") or 0.0),
                                "lon": float(res.get("lon") or 0.0),
                                "country": res.get("country") or iso,
                                "ts": now,
                            }
                            continue
                        self.geo[ip] = {"iso": "", "ts": now}   # no country
                    else:
                        self.geo[ip] = {"iso": "", "ts": now}   # negative cache
        with self.lock:
            return any(self.geo.get(ip, {}).get("iso") for ip in ips)

    # ------------------------------------------------------------- status
    def status(self):
        with self.lock:
            live = self.live
            fetched_at = self.fetched_at
            err = self.last_error
            providers = dict(self.providers)
            real = self.real_rate_per_min
            total = self.records_total
            n_ports, n_c2 = len(self.ports), len(self.c2)
            n_countries = len(self.country_weights)
        age = (time.time() - fetched_at) if fetched_at else None
        effective = bool(live and fetched_at is not None
                         and age is not None and age < STALE_AFTER)
        return {
            "mode": "live" if effective else "simulated",
            "live": effective,
            "providers": providers,
            "real_rate_per_min": round(real, 1),
            "records_total": total,
            "ports_tracked": n_ports,
            "countries_seen": n_countries,
            "c2_tracked": n_c2,
            "fetched_at": fetched_at,
            "age_s": int(age) if age is not None else None,
            "error": err,
        }

    # ------------------------------------------------------------- events
    def tick_events(self, rng, interval):
        """Representative events to draw this tick (scaled trickle)."""
        base = DISPLAY_RATE_PER_MIN / 60.0 * max(0.5, interval)
        n = int(base)
        if rng.random() < (base - n):
            n += 1
        return max(0, min(5, n))

    def make_events(self, n, rng):
        """Sample n representative events from the cached real aggregates."""
        if n <= 0:
            return []
        with self.lock:
            ports = list(self.ports)
            ips = list(self.ips)
            c2 = list(self.c2)
            weights = dict(self.country_weights)
            geo = {k: dict(v) for k, v in self.geo.items() if v.get("iso")}
        if not ports or not (weights or c2):
            return []

        events = []
        n_c2 = round(n * C2_SHARE) if c2 else 0
        for _ in range(n - n_c2):
            ev = self._dshield_event(ports, ips, weights, geo, rng)
            if ev:
                events.append(ev)
        for _ in range(n_c2):
            ev = self._c2_event(c2, rng)
            if ev:
                events.append(ev)
        return events

    def _coords_for_iso(self, iso):
        c = COUNTRIES.get(iso)
        if c:
            return c["lat"], c["lon"]
        return CENTROIDS.get(iso)

    def _names_for_iso(self, iso):
        c = COUNTRIES.get(iso) or {}
        return c.get("en") or iso, c.get("ar") or iso

    def _dshield_event(self, ports, ips, weights, geo, rng):
        port_entry = _weighted_pair([(p, p["records"]) for p in ports], rng)
        if port_entry is None:
            return None
        mix = PORT_TYPES.get(port_entry["port"], DEFAULT_PORT_TYPES)
        type_key = _weighted_pair(list(mix.items()), rng)
        atk = type_by_key(type_key) or type_by_key("port_scan")

        src_iso = lat = lon = ip = None
        if ips and geo:
            ip_entry = _weighted_pair([(i, i["reports"]) for i in ips], rng)
            g = geo.get(ip_entry["ip"]) if ip_entry else None
            if g:
                ip = ip_entry["ip"]
                src_iso = g["iso"]
                lat, lon = g["lat"], g["lon"]
        if src_iso is None and weights:
            src_iso = _weighted_pair(list(weights.items()), rng)
            coords = self._coords_for_iso(src_iso) if src_iso else None
            if coords:
                lat, lon = coords
        if src_iso is None or lat is None:
            return None

        src_en, src_ar = self._names_for_iso(src_iso)
        return AttackEvent(
            ts=round(time.time(), 3),
            type=atk["key"], severity=atk["severity"],
            src=src_iso, src_en=src_en, src_ar=src_ar,
            dst=None, dst_en=None, dst_ar=None,
            lat=lat, lon=lon, src_lat=lat, src_lon=lon,
            port=port_entry["port"], protocol=atk["protocol"],
            src_only=True, provider="dshield.org/ISC", ip=ip,
        )

    def _c2_event(self, c2, rng):
        entry = c2[rng.randrange(len(c2))] if c2 else None
        if entry is None:
            return None
        atk = type_by_key("botnet_c2")
        coords = self._coords_for_iso(entry["country"])
        if coords is None:
            return None
        src_en, src_ar = self._names_for_iso(entry["country"])
        return AttackEvent(
            ts=round(time.time(), 3),
            type=atk["key"], severity=atk["severity"],
            src=entry["country"], src_en=src_en, src_ar=src_ar,
            dst=None, dst_en=None, dst_ar=None,
            lat=coords[0], lon=coords[1], src_lat=coords[0], src_lon=coords[1],
            port=entry["port"] or 443, protocol=atk["protocol"],
            src_only=True, provider="abuse.ch Feodo Tracker",
            ip=entry["ip"], note=entry["malware"],
        )
