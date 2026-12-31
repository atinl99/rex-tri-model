"""Shared helpers for the synthetic data package."""
from __future__ import annotations

import re

DEVANAGARI_RE = re.compile(r"[\u0900-\u097f]")
LATIN_RE = re.compile(r"[A-Za-z]")


def tri(hi: str, hing: str, en: str) -> dict[str, str]:
    return {"hi": hi, "hinglish": hing, "en": en}


def fmt_num(value) -> str:
    """Format an int/float without trailing .0 and without thousands separators."""
    if isinstance(value, int):
        return str(value)
    if float(value).is_integer():
        return str(int(value))
    return f"{value:g}"
