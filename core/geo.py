"""Bilingual (EN/AR) geo and attack-type reference for CyberMap AI.

Every entry carries English and Arabic names - the i18n parity tests depend on
this completeness. Coordinates are rough centers used for map arcs and markers.
"""

# 12 attack vectors: key, EN, AR, severity, typical ports, protocol.
ATTACK_TYPES = [
    {"key": "ddos",                 "en": "DDoS",                "ar": "حجب الخدمة الموزّع",      "severity": "high",     "ports": [80, 443],          "protocol": "UDP"},
    {"key": "phishing",             "en": "Phishing",            "ar": "التصيّد",                 "severity": "medium",   "ports": [443, 25],          "protocol": "HTTPS"},
    {"key": "ransomware",           "en": "Ransomware",          "ar": "فدية البيانات",           "severity": "critical", "ports": [445],              "protocol": "SMB"},
    {"key": "zero_day",             "en": "Zero-Day",            "ar": "ثغرة يوم الصفر",          "severity": "critical", "ports": [8443, 3389],       "protocol": "TCP"},
    {"key": "malware",              "en": "Malware",             "ar": "برمجيات خبيثة",           "severity": "high",     "ports": [443],              "protocol": "TCP"},
    {"key": "sql_injection",        "en": "SQL Injection",       "ar": "حقن قواعد البيانات",      "severity": "high",     "ports": [3306, 5432],       "protocol": "TCP"},
    {"key": "xss",                  "en": "XSS",                 "ar": "البرمجة النصية العابرة",  "severity": "medium",   "ports": [80, 443],          "protocol": "HTTP"},
    {"key": "brute_force",          "en": "Brute Force",         "ar": "التخمين العنيف",          "severity": "medium",   "ports": [22, 3389],         "protocol": "SSH/RDP"},
    {"key": "mitm",                 "en": "Man-in-the-Middle",   "ar": "هجوم الوسيط",             "severity": "medium",   "ports": [443],              "protocol": "TLS"},
    {"key": "port_scan",            "en": "Port Scan",           "ar": "مسح المنافذ",             "severity": "low",      "ports": [21, 22, 80, 443, 8080], "protocol": "TCP"},
    {"key": "credential_stuffing",  "en": "Credential Stuffing", "ar": "حشو بيانات الاعتماد",     "severity": "high",     "ports": [443],              "protocol": "HTTPS"},
    {"key": "botnet_c2",            "en": "Botnet C2",           "ar": "شبكة روبوتات (C2)",       "severity": "critical", "ports": [6667, 8443],       "protocol": "IRC/TCP"},
]

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}

# Countries: ISO2, EN, AR, map center, relative weight as attack SOURCE and TARGET.
COUNTRIES = {
    "CN": {"en": "China",            "ar": "الصين",            "lat": 35.0,  "lon": 103.0,  "src": 16, "tgt": 3},
    "RU": {"en": "Russia",           "ar": "روسيا",            "lat": 61.5,  "lon": 90.0,   "src": 13, "tgt": 2},
    "US": {"en": "United States",    "ar": "الولايات المتحدة", "lat": 39.8,  "lon": -98.5,  "src": 7,  "tgt": 14},
    "IR": {"en": "Iran",             "ar": "إيران",            "lat": 32.4,  "lon": 53.7,   "src": 8,  "tgt": 1},
    "KP": {"en": "North Korea",      "ar": "كوريا الشمالية",   "lat": 40.3,  "lon": 127.5,  "src": 5,  "tgt": 1},
    "BR": {"en": "Brazil",           "ar": "البرازيل",         "lat": -14.2, "lon": -51.9,  "src": 5,  "tgt": 2},
    "IN": {"en": "India",            "ar": "الهند",            "lat": 21.0,  "lon": 78.0,   "src": 6,  "tgt": 7},
    "VN": {"en": "Vietnam",          "ar": "فيتنام",           "lat": 14.1,  "lon": 108.3,  "src": 4,  "tgt": 1},
    "TR": {"en": "Turkey",           "ar": "تركيا",            "lat": 39.0,  "lon": 35.2,   "src": 4,  "tgt": 2},
    "UA": {"en": "Ukraine",          "ar": "أوكرانيا",         "lat": 48.4,  "lon": 31.2,   "src": 4,  "tgt": 2},
    "PK": {"en": "Pakistan",         "ar": "باكستان",          "lat": 30.4,  "lon": 69.3,   "src": 3,  "tgt": 1},
    "ID": {"en": "Indonesia",        "ar": "إندونيسيا",        "lat": -2.5,  "lon": 118.0,  "src": 3,  "tgt": 1},
    "NG": {"en": "Nigeria",          "ar": "نيجيريا",          "lat": 9.1,   "lon": 8.7,    "src": 3,  "tgt": 1},
    "RO": {"en": "Romania",          "ar": "رومانيا",          "lat": 45.9,  "lon": 24.9,   "src": 2,  "tgt": 1},
    "NL": {"en": "Netherlands",      "ar": "هولندا",           "lat": 52.1,  "lon": 5.3,    "src": 2,  "tgt": 3},
    "DE": {"en": "Germany",          "ar": "ألمانيا",          "lat": 51.2,  "lon": 10.4,   "src": 2,  "tgt": 6},
    "GB": {"en": "United Kingdom",   "ar": "المملكة المتحدة",  "lat": 54.0,  "lon": -2.0,   "src": 2,  "tgt": 5},
    "FR": {"en": "France",           "ar": "فرنسا",            "lat": 46.6,  "lon": 2.4,    "src": 2,  "tgt": 4},
    "SA": {"en": "Saudi Arabia",     "ar": "السعودية",         "lat": 24.0,  "lon": 45.0,   "src": 2,  "tgt": 5},
    "AE": {"en": "United Arab Emirates", "ar": "الإمارات",     "lat": 24.0,  "lon": 54.2,   "src": 1,  "tgt": 8},
    "EG": {"en": "Egypt",            "ar": "مصر",              "lat": 26.8,  "lon": 30.8,   "src": 2,  "tgt": 2},
    "JO": {"en": "Jordan",           "ar": "الأردن",           "lat": 31.2,  "lon": 36.5,   "src": 1,  "tgt": 1},
    "QA": {"en": "Qatar",            "ar": "قطر",              "lat": 25.3,  "lon": 51.2,   "src": 1,  "tgt": 2},
    "KW": {"en": "Kuwait",           "ar": "الكويت",           "lat": 29.3,  "lon": 47.5,   "src": 1,  "tgt": 2},
    "BH": {"en": "Bahrain",          "ar": "البحرين",          "lat": 26.0,  "lon": 50.5,   "src": 1,  "tgt": 1},
    "OM": {"en": "Oman",             "ar": "عُمان",            "lat": 21.5,  "lon": 57.0,   "src": 1,  "tgt": 1},
    "SG": {"en": "Singapore",        "ar": "سنغافورة",         "lat": 1.35,  "lon": 103.8,  "src": 1,  "tgt": 3},
    "JP": {"en": "Japan",            "ar": "اليابان",          "lat": 36.2,  "lon": 138.2,  "src": 1,  "tgt": 4},
    "KR": {"en": "South Korea",      "ar": "كوريا الجنوبية",   "lat": 36.5,  "lon": 127.9,  "src": 1,  "tgt": 3},
    "CA": {"en": "Canada",           "ar": "كندا",             "lat": 56.1,  "lon": -106.3, "src": 1,  "tgt": 2},
    "AU": {"en": "Australia",        "ar": "أستراليا",         "lat": -25.3, "lon": 133.8,  "src": 1,  "tgt": 2},
    "ES": {"en": "Spain",            "ar": "إسبانيا",          "lat": 40.2,  "lon": -3.7,   "src": 1,  "tgt": 2},
    "IT": {"en": "Italy",            "ar": "إيطاليا",          "lat": 41.9,  "lon": 12.5,   "src": 1,  "tgt": 2},
    "IL": {"en": "Israel",           "ar": "إسرائيل",          "lat": 31.4,  "lon": 34.9,   "src": 2,  "tgt": 2},
    "TW": {"en": "Taiwan",           "ar": "تايوان",           "lat": 23.7,  "lon": 121.0,  "src": 1,  "tgt": 2},
}

# The seven emirates - markers on the UAE mini-map.
EMIRATES = [
    {"key": "abu_dhabi",     "en": "Abu Dhabi",      "ar": "أبوظبي",      "lat": 24.45, "lon": 54.38},
    {"key": "dubai",         "en": "Dubai",          "ar": "دبي",         "lat": 25.20, "lon": 55.27},
    {"key": "sharjah",       "en": "Sharjah",        "ar": "الشارقة",     "lat": 25.35, "lon": 55.39},
    {"key": "ajman",         "en": "Ajman",          "ar": "عجمان",       "lat": 25.40, "lon": 55.44},
    {"key": "umm_al_quwain", "en": "Umm Al Quwain",  "ar": "أم القيوين",  "lat": 25.56, "lon": 55.55},
    {"key": "ras_al_khaimah","en": "Ras Al Khaimah", "ar": "رأس الخيمة",  "lat": 25.79, "lon": 55.94},
    {"key": "fujairah",      "en": "Fujairah",       "ar": "الفجيرة",     "lat": 25.12, "lon": 56.33},
]

# Cities used in the "latest hits" UAE feed.
UAE_CITIES = [
    {"en": "Dubai",          "ar": "دبي",           "lat": 25.20, "lon": 55.27, "w": 5},
    {"en": "Abu Dhabi",      "ar": "أبوظبي",        "lat": 24.45, "lon": 54.38, "w": 5},
    {"en": "Sharjah",        "ar": "الشارقة",       "lat": 25.35, "lon": 55.39, "w": 3},
    {"en": "Al Ain",         "ar": "العين",         "lat": 24.21, "lon": 55.75, "w": 2},
    {"en": "Ajman",          "ar": "عجمان",         "lat": 25.40, "lon": 55.44, "w": 1},
    {"en": "Fujairah",       "ar": "الفجيرة",       "lat": 25.12, "lon": 56.33, "w": 1},
    {"en": "Ras Al Khaimah", "ar": "رأس الخيمة",    "lat": 25.79, "lon": 55.94, "w": 1},
    {"en": "Umm Al Quwain",  "ar": "أم القيوين",    "lat": 25.56, "lon": 55.55, "w": 1},
]


def type_by_key(key):
    for t in ATTACK_TYPES:
        if t["key"] == key:
            return t
    return None


def country(iso):
    return COUNTRIES.get(iso)


def weighted_choice(items, weight_key, rng):
    """Pick one item from a list weighted by items[weight_key]."""
    total = sum(i[weight_key] for i in items)
    roll = rng.random() * total
    acc = 0.0
    for item in items:
        acc += item[weight_key]
        if roll <= acc:
            return item
    return items[-1]
