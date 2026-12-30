"""Lightweight Hindi / Hinglish / English detection and reply directives."""
from __future__ import annotations

import re

SUPPORTED_LANGUAGES: tuple[str, ...] = ("hi", "hinglish", "en")

LANGUAGE_LABELS: dict[str, str] = {
    "hi": "Hindi",
    "hinglish": "Hinglish",
    "en": "English",
}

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
}

_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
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

_LANGUAGE_ALIASES: dict[str, str] = {
    "auto": "auto",
    "hi": "hi",
    "hindi": "hi",
    "hinglish": "hinglish",
    "en": "en",
    "english": "en",
}


def detect_language(text: str) -> str:
    """Return ``hi``, ``hinglish`` or ``en`` for a user request.

    Devanagari text is treated as Hindi. Latin-script text containing
    distinctive romanized Hindi markers is treated as Hinglish; everything else
    falls back to English.
    """
    value = text or ""
    if len(_DEVANAGARI.findall(value)) >= 2:
        return "hi"
    words = {word.lower() for word in _LATIN_WORD.findall(value)}
    if words & _HINGLISH_MARKERS:
        return "hinglish"
    return "en"


def resolve_language(requested: str, text: str) -> str:
    """Resolve an explicit or automatic language choice to a supported code."""
    key = (requested or "auto").strip().lower()
    mapped = _LANGUAGE_ALIASES.get(key)
    if mapped is None:
        raise ValueError(
            f"Unsupported language '{requested}'. Use auto, hi, hinglish or en."
        )
    if mapped == "auto":
        return detect_language(text)
    return mapped
