"""Live open-data feed tests (v1.0.4): parsing, enrichment, event contract,
mode fallback and engine integration. No network access - all HTTP helpers
are mocked with fixture payloads mirroring the verified live schemas."""
import json
import random

import pytest

import core.live_feed as lf
from core.attack_engine import AttackEngine
from core.geo import ATTACK_TYPES

TOPPORTS_XML = """<topports>
  <port><rank>1</rank><targetport>6881</targetport><records>576690</records><targets>240</targets><sources>3938</sources></port>
  <port><rank>2</rank><targetport>80</targetport><records>547889</records><targets>284</targets><sources>7681</sources></port>
  <port><rank>3</rank><targetport>22</targetport><records>411002</records><targets>312</targets><sources>9041</sources></port>
  <port><rank>4</rank><targetport>445</targetport><records>305551</records><targets>198</targets><sources>5210</sources></port>
</topports>"""

TOPIPS_XML = """<topips>
  <ip><rank>1</rank><source>13.94.254.200</source><reports>319739</reports><targets>1</targets></ip>
  <ip><rank>2</rank><source>194.224.249.214</source><reports>309508</reports><targets>1</targets></ip>
  <ip><rank>3</rank><source>45.155.205.233</source><reports>211012</reports><targets>2</targets></ip>
</topips>"""

FEODO_JSON = json.dumps([
    {"ip_address": "162.243.103.246", "port": 8080, "status": "online",
     "hostname": None, "as_number": 14061, "as_name": "DIGITALOCEAN-ASN",
     "country": "US", "first_seen": "2022-06-04 21:24:53",
     "last_online": "2026-12-01", "malware": "Emotet"},
    {"ip_address": "50.16.16.211", "port": 443, "status": "offline",
     "hostname": None, "as_number": 14618, "as_name": "AMAZON-AES",
     "country": "JP", "first_seen": "2025-01-01 00:00:00",
     "last_online": "2026-11-30", "malware": "QakBot"},
])

GEO_BATCH = [
    {"status": "success", "country": "United States", "countryCode": "US",
     "lat": 38.6, "lon": -90.2},
    {"status": "success", "country": "Spain", "countryCode": "ES",
     "lat": 41.5, "lon": 2.06},
    {"status": "success", "country": "Russia", "countryCode": "RU",
     "lat": 55.7, "lon": 37.6},
]


class FakeNet:
    """Replacement for the module-level HTTP helpers."""

    def __init__(self, fail=False):
        self.fail = fail
        self.posts = []

    def get(self, url):
        if self.fail:
            raise RuntimeError("network down")
        if "topports" in url:
            return TOPPORTS_XML
        if "topips" in url:
            return TOPIPS_XML
        if "ipblocklist" in url:
            return FEODO_JSON
        raise AssertionError("unexpected url " + url)

    def post(self, url, payload):
        self.fail_raises()
        self.posts.append((url, list(payload)))
        return GEO_BATCH[:len(payload)]

    def fail_raises(self):
        if self.fail:
            raise RuntimeError("network down")


@pytest.fixture()
def net(monkeypatch):
    fake = FakeNet()
    monkeypatch.setattr(lf, "_http_get", fake.get)
    monkeypatch.setattr(lf, "_http_post_json", fake.post)
    return fake


@pytest.fixture()
def live_feed(net):
    feed = lf.LiveFeed(interval=300)
    feed.refresh()
    return feed


def test_port_type_mapping_covers_valid_vectors():
    valid = {t["key"] for t in ATTACK_TYPES}
    for port, mix in lf.PORT_TYPES.items():
        assert 0 < port <= 65535
        assert mix, f"port {port} has empty mix"
        for key, weight in mix.items():
            assert key in valid, f"unknown vector {key} for port {port}"
            assert weight > 0
    for key, w in lf.DEFAULT_PORT_TYPES.items():
        assert key in valid and w > 0


def test_parse_xml_and_json_equivalent():
    xml = lf._parse_any(TOPPORTS_XML)
    assert "topports" in xml and len(xml["topports"]) == 4
    assert xml["topports"][0]["targetport"] == "6881"
    js = lf._parse_any(json.dumps(
        {"topports": [{"targetport": 6881, "records": 576690}]}))
    assert js["topports"][0]["targetport"] == 6881


def test_refresh_builds_real_aggregates(live_feed, net):
    assert live_feed.live is True
    assert len(live_feed.ports) == 4
    total = 576690 + 547889 + 411002 + 305551
    assert live_feed.records_total == total
    assert live_feed.real_rate_per_min == pytest.approx(total / 1440.0)
    assert live_feed.country_weights                     # geo enrichment ran
    assert set(live_feed.country_weights) <= {"US", "ES", "RU"}
    assert net.posts and net.posts[0][1][0] == "13.94.254.200"
    st = live_feed.status()
    assert st["mode"] == "live" and st["live"] is True
    assert st["providers"]["dshield_topports"] is True
    assert st["providers"]["geo_ip_api"] is True
    assert st["real_rate_per_min"] > 0


def test_make_events_contract(live_feed):
    rng = random.Random(7)
    events = live_feed.make_events(12, rng)
    assert events, "aggregates present -> representative events expected"
    valid_types = {t["key"] for t in ATTACK_TYPES}
    for ev in events:
        for key in ("ts", "type", "severity", "src", "src_en", "src_ar",
                    "dst", "dst_en", "dst_ar", "lat", "lon", "src_lat",
                    "src_lon", "port", "protocol"):
            assert key in ev, f"missing contract key {key}"
        assert ev["src_only"] is True
        assert ev["dst"] is None and ev["dst_en"] is None
        assert ev["type"] in valid_types
        assert ev["severity"] in ("low", "medium", "high", "critical")
        assert isinstance(ev["port"], int) and ev["port"] > 0
        assert ev["provider"]
        assert ev["src"] and ev["src_en"] and ev["src_ar"]
        assert isinstance(ev["lat"], float) and isinstance(ev["lon"], float)
        c2 = ev["provider"].startswith("abuse.ch")
        if not c2:
            assert ev["ip"], "dshield events carry the real attacker IP"


def test_offline_fallback(net):
    net.fail = True
    feed = lf.LiveFeed(interval=300)
    feed.refresh()
    assert feed.live is False
    st = feed.status()
    assert st["mode"] == "simulated" and st["live"] is False
    assert st["error"]
    assert feed.make_events(5, random.Random(1)) == []


def test_stale_data_leaves_live_mode(live_feed):
    assert live_feed.status()["live"] is True
    live_feed.fetched_at -= lf.STALE_AFTER + 60
    st = live_feed.status()
    assert st["mode"] == "simulated" and st["live"] is False


def test_engine_live_integration(live_feed):
    eng = AttackEngine(interval=1.5, seed=1)
    eng.attach_live_feed(live_feed)
    for _ in range(6):
        eng.tick()
    assert eng.feed_mode == "live"
    assert len(eng.events) > 0
    for ev in eng.events:
        assert ev["src_only"] is True and ev["dst"] is None
        assert ev["provider"]
    s = eng.snapshot()
    assert s["feed"]["mode"] == "live"
    assert s["feed"]["real_rate_per_min"] > 0
    assert s["top_targets"] == []          # no fabricated victims
    assert len(s["types"]) == 12           # analytics still work
    f = s["forecast"]
    assert f["expected_volume"] >= 0
    assert 0.0 <= f["confidence"] <= 1.0
    assert f["expected_volume"] >= eng.rate_ema - 1.0   # scaled to real volume


def test_engine_falls_back_to_simulation(net):
    net.fail = True
    feed = lf.LiveFeed(interval=300)
    feed.refresh()
    eng = AttackEngine(interval=1.5, seed=42)
    eng.attach_live_feed(feed)
    for _ in range(10):
        eng.tick()
    assert eng.feed_mode == "simulated"
    assert eng.events, "simulation continues when feeds are down"
    for ev in eng.events:
        assert ev["dst"] is not None       # simulated events keep arcs
        assert "src_only" not in ev


def test_tick_events_scaling(live_feed):
    rng = random.Random(3)
    draws = [live_feed.tick_events(rng, 1.5) for _ in range(200)]
    assert all(0 <= n <= 5 for n in draws)
    assert sum(draws) > 50                 # trickle never stalls
