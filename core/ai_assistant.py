"""CyberMap AI assistant: optional LLM client + bilingual Local Analyst.

The chat answers with a situation report, next-hour prediction, security tips,
news and attack explainers. With a key it proxies any OpenAI-compatible API;
without one (or on any failure) it falls back to the built-in bilingual analyst.

QA fixes folded in:
- F-02 contract: chips send stable intent keys, not sentences.

v1.0.4: replies reflect the actual data mode (live open data vs documented
simulation) and report the real feed rate in live mode.
"""
import re

import requests

import config
from core.geo import ATTACK_TYPES, type_by_key

INTENTS = ["status", "predict", "tips", "news", "explain"]

USER_AGENT = "CyberMapAI/1.0.4"

# Stable chips keys -> the exact questions shown in the UI (i18n JSON carries
# the localized sentences under chat.q.<intent>).
CHIP_QUESTIONS = {
    "status": {"en": "Give me a situation report", "ar": "أعطني تقريراً عن الوضع"},
    "predict": {"en": "What will happen in the next hour?", "ar": "ماذا سيحدث في الساعة القادمة؟"},
    "tips": {"en": "Top security tips", "ar": "أهم النصائح الأمنية"},
    "news": {"en": "Latest security news", "ar": "آخر أخبار الأمن السيبراني"},
    "explain": {"en": "Explain ransomware", "ar": "اشرح لي فدية البيانات"},
}

_KEYWORDS = {
    "status": ["status", "situation", "report", "overview", "summar",
               "وضع", "تقرير", "حالة", "ملخص", "نظرة"],
    "predict": ["predict", "forecast", "next hour", "expect", "will",
                "توقّع", "توقع", "تنبؤ", "الساعة القادمة", "المتوقع"],
    "tips": ["tip", "tips", "advice", "protect", "harden", "recommend",
             "نصيحة", "نصائح", "حماية", "توصيات", "انصح"],
    "news": ["news", "headline", "latest", "breaking",
             "أخبار", "عناوين", "جديد", "آخر"],
    "explain": ["explain", "what is", "how does", "define", "meaning",
                "اشرح", "ما هو", "ما هي", "يعني", "تعريف"],
}

_EXPLAINERS = {
    "ddos": {
        "en": "A Distributed Denial-of-Service attack floods a service with traffic from many machines at once until legitimate users cannot reach it. Defenses: upstream scrubbing, CDN/WAF, rate limits, and an incident runbook.",
        "ar": "هجوم حجب الخدمة الموزّع يغرق الخدمة بحركة مرور من آلاف الأجهزة معاً حتى يعجز المستخدمون الشرعيون عن الوصول. الدفاعات: خدمات التنقية، CDN/WAF، حدود المعدل، وخطة استجابة جاهزة.",
    },
    "phishing": {
        "en": "Phishing tricks users into opening malicious links or attachments that steal credentials. Defenses: FIDO2/MFA, mail filtering, and reporting drills.",
        "ar": "التصيّد يخدع المستخدمين بروابط أو مرفقات خبيثة لسرقة بيانات الدخول. الدفاعات: المصادقة متعددة العوامل FIDO2، تصفية البريد، وتجارب الإبلاغ الدورية.",
    },
    "ransomware": {
        "en": "Ransomware encrypts files and demands payment, usually arriving via phishing or exposed RDP. Defenses: offline backups, EDR, network segmentation, and patch discipline.",
        "ar": "فدية البيانات تشفّر الملفات وتطالب بفدية، وتصل غالباً عبر التصيّد أو بروتوكول RDP المكشوف. الدفاعات: نسخ احتياطية معزولة، EDR، تقسيم الشبكة، وتحديث الأنظمة باستمرار.",
    },
    "zero_day": {
        "en": "A zero-day exploits a vulnerability the vendor has not patched yet. Defenses: layered controls, exploit mitigations, and rapid virtual patching via WAF/IPS.",
        "ar": "ثغرة يوم الصفر تستغل ثغرة لم يقم المطوّر بإصلاحها بعد. الدفاعات: طبقات حماية متعددة، تقنيات منع الاستغلال، والترقيع الافتراضي السريع عبر WAF/IPS.",
    },
    "malware": {
        "en": "Malware is any malicious software - stealers, backdoors, loaders. Defenses: least privilege, application allow-listing, and telemetry-driven EDR.",
        "ar": "البرمجيات الخبيثة تشمل السارقات والأبواب الخلفية ومحمّلات الأعباء. الدفاعات: أقل صلاحية ممكنة، قوائم سماح للتطبيقات، وأداة EDR مدعومة بالقياسات.",
    },
    "sql_injection": {
        "en": "SQL Injection injects database commands through unvalidated input. Defenses: parameterized queries, ORM, input validation, and minimal DB privileges.",
        "ar": "حقن قواعد البيانات يمرّر أوامر SQL عبر مدخلات غير مفحوصة. الدفاعات: استعلامات معلّمة، استخدام ORM، فحص المدخلات، وصلاحيات دنيا لقاعدة البيانات.",
    },
    "xss": {
        "en": "Cross-Site Scripting runs attacker JavaScript in victims' browsers. Defenses: output encoding, Content Security Policy, and frameworks that escape by default.",
        "ar": "البرمجة النصية العابرة للمواقع تنفّذ جافاسكربت المهاجم في متصفح الضحية. الدفاعات: ترميز المخرجات، سياسة أمان المحتوى CSP، وأطر تهرّب المدخلات تلقائياً.",
    },
    "brute_force": {
        "en": "Brute force guesses passwords until one works. Defenses: MFA, lockouts, VPN-only admin access, and geo/anomaly blocking on RDP and SSH.",
        "ar": "التخمين العنيف يجرّب كلمات المرور حتى تنجح إحداها. الدفاعات: المصادقة متعددة العوامل، قفل الحسابات، وصول الإدارة عبر VPN فقط، وحجب الشواذ على RDP وSSH.",
    },
    "mitm": {
        "en": "A man-in-the-middle intercepts traffic between two parties. Defenses: TLS everywhere, HSTS, certificate pinning, and avoiding untrusted networks.",
        "ar": "هجوم الوسيط يعترض الاتصال بين طرفين. الدفاعات: TLS في كل مكان، HSTS، تثبيت الشهادات، وتجنب الشبكات غير الموثوقة.",
    },
    "port_scan": {
        "en": "A port scan maps which services are reachable on a host - usually reconnaissance before an attack. Defenses: minimal exposed surface, firewall rules, and alerting on sweep patterns.",
        "ar": "مسح المنافذ يرصد الخدمات المكشوفة على الجهاز، وهو تمهيد قبل الهجوم غالباً. الدفاعات: تقليل السطح المكشوف، قواعد الجدار الناري، والتنبيه عند أنماط المسح.",
    },
    "credential_stuffing": {
        "en": "Credential stuffing replays leaked username/password pairs across many sites. Defenses: MFA, breached-password checks, bot detection, and per-device throttling.",
        "ar": "حشو بيانات الاعتماد يعيد استخدام أزواج تسريباً كلمات الدخول على مواقع كثيرة. الدفاعات: المصادقة متعددة العوامل، فحص الكلمات المسرّبة، كشف الروبوتات، وتقييد كل جهاز.",
    },
    "botnet_c2": {
        "en": "Botnet C2 is the command channel of infected machines - sending stolen data and receiving orders. Defenses: egress filtering, DNS monitoring, and sinking-hole known C2 domains.",
        "ar": "شبكة الروبوتات (C2) هي قناة الأوامر للأجهزة المصابة، ترسل البيانات المسروقة وتستلم التعليمات. الدفاعات: تصفية الاتصالات الصادرة، مراقبة DNS، وحجب نطاقات C2 المعروفة.",
    },
}

_TIPS = {
    "en": [
        "Turn on multi-factor authentication everywhere - it stops most credential attacks outright.",
        "Patch internet-facing systems within days; most intrusions use known, fixed bugs.",
        "Keep offline, tested backups - your fastest recovery from ransomware.",
        "Restrict RDP/SSH to VPN access and watch failed-login spikes in your logs.",
    ],
    "ar": [
        "فعّل المصادقة متعددة العوامل في كل مكان، فهي توقف معظم هجمات بيانات الدخول.",
        "حدّث الأنظمة المتصلة بالإنترنت خلال أيام، فمعظم الاختراقات تستغل ثغرات معروفة ومصلوحة.",
        "احتفظ بنسخ احتياطية معزولة ومجرّبة، فهي أسرع طريق للتعافي من الفدية.",
        "اقصر RDP وSSH على الوصول عبر VPN وراقب قمم محاولات الدخول الفاشلة في السجلات.",
    ],
}


class AIAssistant:
    def __init__(self, engine, news_feed):
        self.engine = engine
        self.news = news_feed

    # ------------------------------------------------------------- badge
    @property
    def badge(self):
        return "connected model" if config.AI_API_KEY else "local analyst"

    @property
    def mode(self):
        return "ai" if config.AI_API_KEY else "local"

    # ------------------------------------------------------------- context
    def _context(self):
        s = self.engine.snapshot()
        news = self.news.snapshot()
        top_src = s["top_sources"][0]["en"] if s["top_sources"] else "-"
        top_type = s["types"][0]["en"] if s["types"] else "-"
        f = s["forecast"]
        feed = s.get("feed", {})
        live = feed.get("mode") == "live"
        rate = feed.get("real_rate_per_min") if live and feed.get("real_rate_per_min") else s["rate"]
        feed_note = ("live open data (DShield/ISC + abuse.ch; attackers only, "
                     "victims not disclosed)" if live
                     else "documented simulation (feeds unreachable)")
        return (f"Live dashboard data: rate {rate} events/min, "
                f"threat level {s['threat']['level']}, top source {top_src}, "
                f"top vector {top_type}; forecast next hour ~{f['expected_volume']} "
                f"events ({f['trend']}, confidence {f['confidence']}), "
                f"likely vectors {[v['key'] for v in f['likely_vectors']]}; "
                f"news mode {'live' if news['live'] else 'cached'}; "
                f"attack feed mode: {feed_note}.")

    def _llm_reply(self, message, lang):
        url = f"{config.AI_BASE_URL}/chat/completions"
        sysprompt = ("You are CyberMap AI, a bilingual (English/Arabic) security "
                     f"dashboard assistant. Reply in {'Arabic' if lang == 'ar' else 'English'}. "
                     "Be concise, factual and grounded in the live data provided. "
                     "The feed switches between live open data (DShield/ISC, "
                     "abuse.ch) and a documented simulation when offline - state "
                     "the current data mode if asked.")
        payload = {
            "model": config.AI_MODEL,
            "messages": [{"role": "system", "content": sysprompt + "\n" + self._context()},
                         {"role": "user", "content": message[:config.CHAT_MAX_LEN]}],
            "max_tokens": 400,
            "temperature": 0.4,
        }
        resp = requests.post(url, json=payload, timeout=config.AI_TIMEOUT,
                             headers={"Authorization": f"Bearer {config.AI_API_KEY}",
                                      "User-Agent": USER_AGENT})
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def _web_snippets(self, query):
        """Optional DuckDuckGo snippets - best effort, never fatal."""
        if not config.WEB_SEARCH:
            return ""
        try:
            resp = requests.get("https://html.duckduckgo.com/html/",
                                params={"q": query[:200]}, timeout=8,
                                headers={"User-Agent": USER_AGENT})
            text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", resp.text))
            return " Web snippets: " + text[:300]
        except Exception:
            return ""

    # ------------------------------------------------------------- local analyst
    def _detect_intent(self, message):
        low = message.lower()
        for intent, words in _KEYWORDS.items():
            for w in words:
                if w in low or w in message:
                    return intent
        return "status"

    def _detect_type(self, message):
        low = message.lower()
        for t in ATTACK_TYPES:
            if t["key"] in low or t["en"].lower() in low or t["ar"] in message:
                return t
        return None

    def _local_reply(self, message, lang):
        intent = self._detect_intent(message)
        s = self.engine.snapshot()
        news = self.news.snapshot()
        f = s["forecast"]
        ar = lang == "ar"
        feed = s.get("feed", {})
        live = feed.get("mode") == "live"
        rate = feed.get("real_rate_per_min") if live and feed.get("real_rate_per_min") else s["rate"]

        if intent == "predict":
            vec = "، ".join(type_by_key(v["key"])[ar and "ar" or "en"]
                            for v in f["likely_vectors"])
            if ar:
                src_note = ("المصدر: بيانات مفتوحة حية (DShield/ISC)." if live
                            else "المصدر: محرّك المحاكاة الموثّق.")
                return (f"توقّع الساعة القادمة: نحو {f['expected_volume']} حدث "
                        f"(الاتجاه: {'صاعد' if f['trend']=='up' else 'هابط' if f['trend']=='down' else 'مستقر'}، "
                        f"الثقة {int(f['confidence']*100)}٪). المتجهات المرجّحة: {vec}. "
                        f"{src_note}")
            src_note = ("Source: live open data (DShield/ISC)." if live
                        else "Source: the documented simulation engine.")
            return (f"Next-hour forecast: ~{f['expected_volume']} events "
                    f"(trend {f['trend']}, confidence {int(f['confidence']*100)}%). "
                    f"Likely vectors: {vec}. {src_note}")

        if intent == "tips":
            return "\n".join("- " + tip for tip in _TIPS["ar" if ar else "en"])

        if intent == "news":
            tab = "uae" if ("uae" in message.lower() or "الإمارات" in message or "دبي" in message) else "global"
            lang_key = "ar" if ar else "en"
            items = [i for i in news["items"].get(tab, []) if i.get("lang") == lang_key]
            if not items:
                items = [i for i in news["items"].get("global", []) if i.get("lang") == lang_key]
            head = "أبرز العناوين:\n" if ar else "Headlines:\n"
            if not items:
                return "لا توجد عناوين متاحة الآن (الوضع: لقطة مخزّنة)." if ar else \
                       "No headlines available right now (cached snapshot mode)."
            return head + "\n".join("- " + i["title"] for i in items[:4])

        if intent == "explain":
            t = self._detect_type(message)
            if t is None:
                t = type_by_key("ransomware")
            return _EXPLAINERS[t["key"]]["ar" if ar else "en"]

        # default: situation report
        top_src = s["top_sources"][0][ar and "ar" or "en"] if s["top_sources"] else "-"
        top_type = s["types"][0][ar and "ar" or "en"] if s["types"] else "-"
        if ar:
            feed_line = ("التغذية: بيانات مفتوحة حية من DShield/ISC و abuse.ch "
                         "(لوحة الإمارات محاكاة محلية موسومة)." if live
                         else "التغذية محاكاة إحصائية موثّقة.")
            return (f"المعدل الحالي {rate} حدث/دقيقة، مستوى التهديد: {s['threat']['level']}. "
                    f"أكثر مصدر: {top_src}، أكثر نوع: {top_type}. "
                    f"ضربات الإمارات هذه الجلسة: {s['uae_total']}. "
                    f"{feed_line}")
        feed_line = ("Feed: live open data (DShield/ISC + abuse.ch); "
                     "the UAE panel is a labeled local simulation." if live
                     else "Feed is a documented statistical simulation.")
        return (f"Current rate {rate} events/min, threat level {s['threat']['level']}. "
                f"Top source: {top_src}, top vector: {top_type}. "
                f"UAE hits this session: {s['uae_total']}. "
                f"{feed_line}")

    # ------------------------------------------------------------- public API
    def reply(self, message, lang="en"):
        """Returns (text, mode). Raises ValueError on empty input."""
        if not message or not message.strip():
            raise ValueError("empty message")
        lang = "ar" if str(lang).lower().startswith("ar") else "en"
        if config.AI_API_KEY:
            try:
                text = self._llm_reply(message.strip(), lang)
                if config.WEB_SEARCH:
                    text += self._web_snippets(message.strip())
                return text, "ai"
            except Exception:
                pass  # honest fallback
        return self._local_reply(message.strip(), lang), "local"
