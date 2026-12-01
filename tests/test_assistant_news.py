"""Assistant intents (bilingual, local mode, empty rejection) and the bundled
news fallback file (tests 10-11 of the documented suite)."""
import json
import os

import pytest

from core.ai_assistant import AIAssistant, INTENTS
from core.attack_engine import AttackEngine
from core.news_feed import NewsFeed, FALLBACK_PATH

ROOT = os.path.join(os.path.dirname(__file__), "..")


def make_assistant():
    engine = AttackEngine(interval=1.5, seed=7)
    for _ in range(30):
        engine.tick()
    news = NewsFeed()
    news.load_fallback()
    return AIAssistant(engine, news)


def test_chat_intents_bilingual():
    a = make_assistant()
    prompts = {
        "status": ["Give me a situation report", "أعطني تقريراً عن الوضع"],
        "predict": ["What will happen in the next hour?", "ماذا سيحدث في الساعة القادمة؟"],
        "tips": ["Top security tips", "أهم النصائح الأمنية"],
        "news": ["Latest security news", "آخر أخبار الأمن السيبراني"],
        "explain": ["Explain ransomware", "اشرح لي فدية البيانات"],
    }
    assert set(prompts) == set(INTENTS)
    for intent, (en_q, ar_q) in prompts.items():
        text_en, mode_en = a.reply(en_q, "en")
        text_ar, mode_ar = a.reply(ar_q, "ar")
        assert mode_en == "local" and mode_ar == "local"
        assert text_en and len(text_en) > 20
        assert text_ar and len(text_ar) > 20
        if intent == "explain":
            assert "Ransomware" in text_en or "ransomware" in text_en
            assert "فدية" in text_ar
    with pytest.raises(ValueError):
        a.reply("   ", "en")


def test_news_fallback_file():
    assert os.path.exists(FALLBACK_PATH)
    with open(FALLBACK_PATH, encoding="utf-8") as fh:
        data = json.load(fh)
    assert "uae" in data and "global" in data
    langs = {tab: {i["lang"] for i in items} for tab, items in data.items()}
    assert langs["uae"] == {"en", "ar"}
    assert langs["global"] == {"en", "ar"}
    for items in data.values():
        for item in items:
            assert item["title"].strip()
            assert item["source"].strip()
    # and the feed object loads it into the honest cached state
    feed = NewsFeed()
    feed.load_fallback()
    snap = feed.snapshot()
    assert snap["live"] is False
    assert snap["items"]["global"]
