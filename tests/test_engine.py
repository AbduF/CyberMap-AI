"""Engine tests: event shape, live rates, forecast contract, threat levels,
UAE event shape, top-10 contracts (tests 1-5 of the documented suite)."""
import time
from collections import deque

from core.attack_engine import AttackEngine, THREAT_LEVELS


def make_engine():
    return AttackEngine(interval=1.5, seed=42)


def run_ticks(engine, n=40):
    for _ in range(n):
        engine.tick()


def test_engine_event_shape_and_rates():
    eng = make_engine()
    run_ticks(eng, 10)
    assert len(eng.events) > 0
    ev = eng.events[-1]
    for key in ("ts", "type", "severity", "src", "src_en", "src_ar", "dst",
                "dst_en", "dst_ar", "lat", "lon", "src_lat", "src_lon",
                "port", "protocol"):
        assert key in ev, f"missing key {key}"
    assert isinstance(ev["port"], int) and ev["port"] > 0
    # F-07: per-tick EMA -> rate live from the first seconds, never stuck at 0
    assert eng.rate_ema > 0, "rate EMA must be live after first ticks"


def test_forecast_contract():
    eng = make_engine()
    run_ticks(eng, 30)
    # exercise the regression branch with synthetic minute buckets
    now = time.time()
    eng.minute_buckets = deque(
        [(int((now - i * 60) // 60), 400 - i * 5) for i in range(30, 0, -1)],
        maxlen=120)
    f = eng.forecast()
    assert f["horizon_minutes"] == 60
    assert f["expected_volume"] >= 0
    assert f["trend"] in ("up", "down", "stable")
    assert 0.0 <= f["confidence"] <= 1.0
    assert len(f["likely_vectors"]) >= 1
    shares = sum(v["share"] for v in f["likely_vectors"])
    assert 0 < shares <= 1.001
    for v in f["likely_vectors"]:
        assert v["key"] in eng.type_counts
        assert v["share"] > 0


def test_threat_levels():
    eng = make_engine()
    level, score = eng.threat_level()
    assert level == "Low" and score == 0.0          # empty engine -> Low
    assert set(THREAT_LEVELS) == {"Low", "Guarded", "Elevated", "High", "Severe"}
    eng.rate_ema = 1200.0
    for _ in range(120):                            # populate high-severity history
        ev, _atk, _src = eng._make_event()
        eng.events.append(ev)
    level, score = eng.threat_level()
    assert level in ("High", "Severe")
    assert 0.0 <= score <= 1.0


def test_uae_event_shape():
    eng = make_engine()
    hit = None
    for _ in range(300):
        eng.tick()
        if eng.uae_hits:
            hit = eng.uae_hits[-1]
            break
    assert hit is not None, "expected at least one UAE hit in 300 ticks"
    for key in ("ts", "city_en", "city_ar", "emirate_key", "type",
                "type_en", "type_ar", "severity", "src_en", "src_ar",
                "lat", "lon"):
        assert key in hit, f"missing UAE hit key {key}"
    assert hit["city_en"] and hit["city_ar"]
    assert hit["emirate_key"] in {e["key"] for e in
                                  __import__("core.geo", fromlist=["EMIRATES"]).EMIRATES}


def test_top10_contracts():
    eng = make_engine()
    run_ticks(eng, 60)
    s = eng.snapshot()
    assert len(s["top_sources"]) <= 10
    assert len(s["top_targets"]) <= 10
    for entry in s["top_sources"] + s["top_targets"]:
        assert {"iso", "en", "ar", "count"} <= set(entry)
        assert entry["count"] > 0
    counts = [e["count"] for e in s["top_sources"]]
    assert counts == sorted(counts, reverse=True)     # ranked order
    assert len(s["types"]) == 12
    share_sum = sum(t["share"] for t in s["types"])
    assert 0.99 <= share_sum <= 1.01
