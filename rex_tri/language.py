"""Language detection, labels and reply directives for REX Tri-Model.

v1-v3 supported Hindi / Hinglish / English only. v4 adds the main languages of
Jharkhand as an explicit research scope:

* Indo-Aryan (Devanagari): Nagpuri/Sadri, Khortha, Kurmali/Panchpargania;
* Austroasiatic Munda: Santali (Ol Chiki *and* Devanagari/Latin), Mundari, Ho,
  Kharia;
* Dravidian: Kurukh/Oraon.

Important honesty note: script/marker detection and directives do **not** mean
the small Qwen checkpoints speak these languages fluently. The v3 models were
trained only on hi/hinglish/en. The v4 registry is the routing/evaluation
scaffold; actual quality needs reviewed data, retraining and native-speaker
evaluation (see docs/V4_JHARKHAND_PLAN.md).
"""
from __future__ import annotations

import re

# Order matters for the UI/dropdown and for stable tests.
SUPPORTED_LANGUAGES: tuple[str, ...] = (
    "hi",
    "hinglish",
    "en",
    "nagpuri",
    "khortha",
    "kurmali",
    "santali",
    "mundari",
    "ho",
    "kurukh",
    "kharia",
)

# Static metadata. ``auto_detect`` is False where the shared Devanagari script
# provides no reliable seed lexicon; users pick these explicitly (or a future
# reviewed lexicon/model classifier adds detection).
LANGUAGE_REGISTRY: dict[str, dict[str, str | bool]] = {
    "hi": {
        "label": "Hindi",
        "family": "Indo-Aryan",
        "script": "Devanagari",
        "region": "India-wide",
        "auto_detect": True,
    },
    "hinglish": {
        "label": "Hinglish",
        "family": "Indo-Aryan (Hindi + English)",
        "script": "Latin (romanized)",
        "region": "Urban India",
        "auto_detect": True,
    },
    "en": {
        "label": "English",
        "family": "Germanic",
        "script": "Latin",
        "region": "Global",
        "auto_detect": True,
    },
    "nagpuri": {
        "label": "Nagpuri / Sadri",
        "family": "Indo-Aryan (Bihari/Eastern Hindi)",
        "script": "Devanagari",
        "region": "Jharkhand (Ranchi, Gumla, Lohardaga, Khunti, Simdega) + Chota Nagpur",
        "auto_detect": True,
    },
    "khortha": {
        "label": "Khortha",
        "family": "Indo-Aryan (Magahi/Khortha)",
        "script": "Devanagari",
        "region": "North Chotanagpur (Dhanbad, Bokaro, Giridih, Hazaribagh, Koderma, Chatra)",
        "auto_detect": True,
    },
    "kurmali": {
        "label": "Kurmali / Panchpargania",
        "family": "Indo-Aryan (Eastern Magadhan)",
        "script": "Devanagari / Bengali",
        "region": "East/South Jharkhand (Seraikela-Kharsawan, East Singhbhum, Ranchi fringe)",
        "auto_detect": False,
    },
    "santali": {
        "label": "Santali",
        "family": "Austroasiatic (Munda)",
        "script": "Ol Chiki (ᱚᱞ ᱪᱤᱠᱤ); also Devanagari/Latin",
        "region": "Jharkhand, West Bengal, Odisha, Assam + Nepal/Bangladesh",
        "auto_detect": True,  # Ol Chiki block is unambiguous
    },
    "mundari": {
        "label": "Mundari",
        "family": "Austroasiatic (Munda)",
        "script": "Devanagari / Latin",
        "region": "Khunti, Ranchi, Gumla, Simdega, West Singhbhum",
        "auto_detect": False,
    },
    "ho": {
        "label": "Ho",
        "family": "Austroasiatic (Munda)",
        "script": "Devanagari / Latin (Varang Kshiti uncommon digitally)",
        "region": "West Singhbhum (Chaibasa), East Singhbhum, Seraikela-Kharsawan",
        "auto_detect": False,
    },
    "kurukh": {
        "label": "Kurukh / Oraon",
        "family": "Dravidian (North Dravidian)",
        "script": "Devanagari / Latin",
        "region": "Raigarh/Surguja belt, Gumla, Lohardaga, Jashpur (Jharkhand/Chhattisgarh)",
        "auto_detect": False,
    },
    "kharia": {
        "label": "Kharia",
        "family": "Austroasiatic (Munda, South Munda)",
        "script": "Devanagari / Latin",
        "region": "Simdega, Gumla, Ranchi and Odisha border",
        "auto_detect": False,
    },
}

LANGUAGE_LABELS: dict[str, str] = {
    code: str(meta["label"]) for code, meta in LANGUAGE_REGISTRY.items()
}

# Keep in sync with training/train_lora.py (enforced by tests). The directives
# are deliberately written in English meta-language with the native script
# name so the same text works even when the small model has weak target-language
# coverage. Do not promise native fluency.
LANGUAGE_DIRECTIVES: dict[str, str] = {
    "hi": (
        "Reply in Hindi using Devanagari script. Keep code, identifiers and "
        "technical terms in English where that is natural."
    ),
    "hinglish": (
        "Reply in Hinglish: natural romanized Hindi mixed with English the way "
        "Indian developers speak online. Do not use Devanagari script."
    ),
    "en": "Reply in clear, concise English.",
    "nagpuri": (
        "Reply in Nagpuri (also called Sadri/Sadani), the Devanagari-script "
        "Indo-Aryan lingua franca of Jharkhand's Chota Nagpur plateau. Use "
        "simple Nagpuri/Sadri forms and the traditional Johar greeting where "
        "natural; keep code, identifiers and technical terms in English. If a "
        "Nagpuri word is uncertain, use simple Hindi rather than inventing one."
    ),
    "khortha": (
        "Reply in Khortha, a Devanagari-script Indo-Aryan language of North "
        "Chotanagpur (Jharkhand). Use simple Khortha forms where natural and "
        "the Johar greeting when appropriate; keep code and technical terms in "
        "English. If a Khortha form is uncertain, use simple Hindi."
    ),
    "kurmali": (
        "Reply in Kurmali/Panchpargania, an Eastern Indo-Aryan language of "
        "east/south Jharkhand, using Devanagari script (Bengali script is also "
        "used regionally). Keep code and technical terms in English; if a "
        "Kurmali word is uncertain, use simple Hindi or English."
    ),
    "santali": (
        "Reply in Santali, an Austroasiatic Munda language. Match the user's "
        "script: if the question is in Ol Chiki (ᱚᱞ ᱪᱤᱠᱤ), reply in Ol Chiki; "
        "otherwise use Devanagari Santali. Keep code and technical terms in "
        "English. Do not invent Santali vocabulary; where uncertain, give the "
        "meaning in simple Hindi and English alongside."
    ),
    "mundari": (
        "Reply in Mundari, a Munda (Austroasiatic) language of Jharkhand, in "
        "the same script as the user (Devanagari or Latin). Keep code and "
        "technical terms in English; where Mundari wording is uncertain, "
        "provide simple Hindi and English rather than fabricated words."
    ),
    "ho": (
        "Reply in Ho, a Munda (Austroasiatic) language of the Singhbhum "
        "region, in the same script as the user (Devanagari or Latin). Keep "
        "code and technical terms in English; where Ho wording is uncertain, "
        "provide simple Hindi and English rather than fabricated words."
    ),
    "kurukh": (
        "Reply in Kurukh (Oraon), a North Dravidian language of Jharkhand and "
        "neighbouring Chhattisgarh, in Devanagari or Latin script matching the "
        "user. Keep code and technical terms in English; where Kurukh wording "
        "is uncertain, use simple Hindi/English."
    ),
    "kharia": (
        "Reply in Kharia, a South Munda language of the Simdega/Gumla region, "
        "in Devanagari or Latin script matching the user. Keep code and "
        "technical terms in English; where Kharia wording is uncertain, use "
        "simple Hindi/English."
    ),
}

_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_OL_CHIKI = re.compile(r"[᱐-᱿]")
# (Literal ranges above equal U+0900-U+097F and U+1C50-U+1C7F.)
_LATIN_WORD = re.compile(r"[A-Za-z']+")

# Distinctive romanized Hindi markers. Ambiguous English words (to, do, me, hi,
# par, ka, ki, ke, ko, se) are deliberately excluded.
_HINGLISH_MARKERS = frozenset({
    "kya", "kyu", "kyun", "kyon", "kaise", "kaisa", "kaisi", "hai", "hain",
    "hoon", "hun", "mera", "meri", "mujhe", "muje", "tum", "tumhara",
    "aap", "aapka", "yeh", "ye", "woh", "iska", "iski", "usme", "isme",
    "ismein", "karo", "kar", "karna", "kijiye", "batao", "bata", "samjhao",
    "samjhaao", "samjha", "likho", "likh", "banao", "bana", "dena",
    "dijiye", "chahiye", "nahi", "nahin", "mat", "toh", "bhi", "mein",
    "aur", "agar", "jab", "tab", "abhi", "thoda", "zyada", "accha", "acha",
    "theek", "sahi", "galat", "bhai", "yaar", "raha", "rahi", "rahe",
    "gaya", "gayi", "gaye", "hoga", "hogi", "kuch", "kuchh", "sab", "apna",
    "apne", "wala", "wali", "wale", "bataiye", "likhiye", "kijiye",
})

# High-precision Latin markers for the Jharkhand languages. Bare tokens that
# overlap English/Hinglish (e.g. "ho") are intentionally absent.
_LATIN_REGIONAL_MARKERS: dict[str, str] = {
    "nagpuri": "nagpuri",
    "sadri": "nagpuri",
    "sadani": "nagpuri",
    "johar": "nagpuri",  # cross-community Jharkhand greeting; regional fallback
    "khortha": "khortha",
    "kurmali": "kurmali",
    "panchpargania": "kurmali",
    "santali": "santali",
    "santal": "santali",
    "olchiki": "santali",
    "mundari": "mundari",
    "kurukh": "kurukh",
    "oraon": "kurukh",
    "kharia": "kharia",
}

# Conservative Devanagari seed lexicons. Each entry is matched as a substring so
# vowel marks/orthographic variation do not break matching. These are seed
# heuristics, not reviewed dictionaries. Autonyms are immediate classifiers.
_REGIONAL_AUTONYMS: dict[str, tuple[str, ...]] = {
    "nagpuri": ("नागपुरी", "सदरी", "सदानी", "नागपुरिया"),
    "khortha": ("खोरठा", "खोरथा", "खोरठी"),
    "kurmali": ("कुरमाली", "कुड़माली", "पंचपरगनिया"),
}

_REGIONAL_MARKERS: dict[str, tuple[str, ...]] = {
    "nagpuri": (
        "जोहार", "हमरा", "तोहर", "तोहरे", "कइसन", "कैसन", "कतेक",
        "होला", "होली", "रहल", "रहले", "खातिर", "देब", "लेब", "बढ़िया",
        "नागपुर", "छोटानागपुर",
    ),
    "khortha": (
        "खोरठा", "छौ", "छो", "गेलौ", "गेलई", "करौ", "देखौ", "सुनौ",
        "हमनी", "तोहर", "होय",
    ),
    "kurmali": (
        "कुरमाली", "पंचपरगनिया", "झारखंडी भाषा",
    ),
}

# Jharkhand place names reinforce a regional reading when a weak regional
# marker (Johar) is present.
_JHARKHAND_PLACES = (
    "झारखंड", "झारखण्ड", "रांची", "जमशेदपुर", "धनबाद", "बोकारो", "गिरिडीह",
    "हजारीबाग", "देवघर", "दुमका", "गुमला", "लोहरदगा", "खूंटी", "चाईबासा",
    "सरायकेला", "सिमडेगा", "पलामू", "मेदिनीनगर", "कोडरमा", "चतरा", "गढ़वा",
    "पाकुड़", "साहेबगंज", "गोड्डा", "खरसावां",
)

_LANGUAGE_ALIASES: dict[str, str] = {
    "auto": "auto",
    "hi": "hi",
    "hindi": "hi",
    "hin": "hi",
    "hinglish": "hinglish",
    "hi-en": "hinglish",
    "hing": "hinglish",
    "en": "en",
    "english": "en",
    # Jharkhand languages and common names/spellings.
    "nagpuri": "nagpuri",
    "sadri": "nagpuri",
    "sadani": "nagpuri",
    "nagpuria": "nagpuri",
    "khortha": "khortha",
    "kurmali": "kurmali",
    "panchpargania": "kurmali",
    "santali": "santali",
    "santal": "santali",
    "sat": "santali",
    "mundari": "mundari",
    "munda": "mundari",
    "ho": "ho",
    "ho-language": "ho",
    "kurukh": "kurukh",
    "oraon": "kurukh",
    "kharia": "kharia",
}


def _detect_devanagari_regional(text: str) -> str | None:
    # Autonyms are unambiguous within this small registry.
    for lang, words in _REGIONAL_AUTONYMS.items():
        if any(word in text for word in words):
            return lang
    scores: dict[str, int] = {}
    for lang, markers in _REGIONAL_MARKERS.items():
        scores[lang] = sum(1 for marker in markers if marker in text)
    best_lang = max(scores, key=lambda key: scores[key])
    best_score = scores[best_lang]
    has_johar = "जोहार" in text
    has_place = any(place in text for place in _JHARKHAND_PLACES)
    # Require at least two distinct seed markers, or one marker plus a
    # Jharkhand place/Johar context, to avoid flipping ordinary Hindi.
    if best_score >= 2:
        return best_lang
    if best_score >= 1 and (has_place or has_johar):
        return best_lang
    if has_johar and has_place:
        return "nagpuri"
    return None


def detect_language(text: str) -> str:
    """Return a supported language code for a user request.

    Auto-detection is intentionally conservative. Ol Chiki is an unambiguous
    Santali signal; Devanagari regional classification uses a small seed
    lexicon; the remaining Jharkhand languages (Mundari, Ho, Kurukh, Kharia and
    usually Kurmali) must be selected explicitly because they share scripts and
    lack a reviewed detector here.
    """
    value = text or ""
    if len(_OL_CHIKI.findall(value)) >= 2:
        return "santali"
    if len(_DEVANAGARI.findall(value)) >= 2:
        regional = _detect_devanagari_regional(value)
        if regional is not None:
            return regional
        return "hi"
    words = {word.lower().strip(".,!?;:") for word in _LATIN_WORD.findall(value)}
    regional_hits = {_LATIN_REGIONAL_MARKERS[w] for w in words if w in _LATIN_REGIONAL_MARKERS}
    if regional_hits:
        # If several regional names appear together, prefer the explicit
        # language-name token over the shared Johar greeting fallback.
        for word in words:
            if word in _LATIN_REGIONAL_MARKERS and word not in {"johar"}:
                return _LATIN_REGIONAL_MARKERS[word]
        return sorted(regional_hits)[0]
    if words & _HINGLISH_MARKERS:
        return "hinglish"
    return "en"


def resolve_language(requested: str, text: str) -> str:
    """Resolve an explicit or automatic language choice to a supported code."""
    key = (requested or "auto").strip().lower()
    mapped = _LANGUAGE_ALIASES.get(key)
    if mapped is None:
        raise ValueError(
            "Unsupported language "
            f"'{requested}'. Use auto or one of: {', '.join(SUPPORTED_LANGUAGES)}."
        )
    if mapped == "auto":
        return detect_language(text)
    return mapped
