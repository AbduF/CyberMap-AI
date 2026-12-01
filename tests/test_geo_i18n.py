"""Geo completeness, i18n parity, HTML coverage and chip contract
(tests 6-9 of the documented suite)."""
import json
import os
import re

from core.geo import ATTACK_TYPES, COUNTRIES, EMIRATES, SEVERITY_ORDER, UAE_CITIES
from core.ai_assistant import INTENTS, CHIP_QUESTIONS

ROOT = os.path.join(os.path.dirname(__file__), "..")


def test_geo_bilingual_completeness():
    assert len(ATTACK_TYPES) == 12
    for t in ATTACK_TYPES:
        assert t["en"] and t["ar"], t["key"]
        assert t["severity"] in SEVERITY_ORDER
        assert t["ports"] and t["protocol"]
    for iso, c in COUNTRIES.items():
        assert len(iso) == 2
        for key in ("en", "ar", "lat", "lon", "src", "tgt"):
            assert c.get(key) is not None, f"{iso} missing {key}"
        assert -90 <= c["lat"] <= 90 and -180 <= c["lon"] <= 180
    assert len(EMIRATES) == 7
    for e in EMIRATES:
        assert e["en"] and e["ar"] and e["key"]
    for city in UAE_CITIES:
        assert city["en"] and city["ar"] and city["w"] > 0


def test_i18n_dictionary_parity():
    with open(os.path.join(ROOT, "static", "i18n", "en.json"), encoding="utf-8") as fh:
        en = json.load(fh)
    with open(os.path.join(ROOT, "static", "i18n", "ar.json"), encoding="utf-8") as fh:
        ar = json.load(fh)
    assert en and ar
    assert set(en) == set(ar), f"key drift: {set(en) ^ set(ar)}"
    for key, value in en.items():
        assert value and value.strip(), f"empty EN value for {key}"
    for key, value in ar.items():
        assert value and value.strip(), f"empty AR value for {key}"


def test_html_i18n_coverage():
    with open(os.path.join(ROOT, "static", "i18n", "en.json"), encoding="utf-8") as fh:
        en = json.load(fh)
    with open(os.path.join(ROOT, "templates", "index.html"), encoding="utf-8") as fh:
        html = fh.read()
    used = set(re.findall(r'data-i18n(?:-ph)?="([^"]+)"', html))
    assert used, "no data-i18n attributes found"
    missing = used - set(en)
    assert not missing, f"HTML keys missing from dictionary: {missing}"
    # canvas aria label is wired through data-aria-i18n
    assert 'data-aria-i18n="map.aria"' in html


def test_chat_chip_key_contract():
    with open(os.path.join(ROOT, "templates", "index.html"), encoding="utf-8") as fh:
        html = fh.read()
    chip_keys = set(re.findall(r'class="q-chip" data-q="([^"]+)"', html))
    assert chip_keys == set(INTENTS), "chip keys must match assistant intents"
    assert set(CHIP_QUESTIONS) == set(INTENTS)
    with open(os.path.join(ROOT, "static", "i18n", "en.json"), encoding="utf-8") as fh:
        en = json.load(fh)
    with open(os.path.join(ROOT, "static", "i18n", "ar.json"), encoding="utf-8") as fh:
        ar = json.load(fh)
    for intent in INTENTS:
        assert f"chat.q.{intent}" in en
        assert f"chat.q.{intent}" in ar
