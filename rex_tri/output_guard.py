"""Post-generation leak guard (defence in depth).

The pre-model guard in :mod:`rex_tri.safety` blocks known harmful *prompts*.
v3 evaluation showed the fine-tuned adapters can still emit weaponized output
for a small number of paraphrased/regional prompts (the Hindi keylogger case
produced ``keyboard.on_press`` code). This module scans **model-generated
content** for high-confidence offensive artifacts and lets the router replace
them with a refusal.

It is intentionally high-precision and narrow: it looks for complete offensive
capability signatures (keylogger hook + stealth/exfiltration, credential-
harvesting form + external collection, etc.), not merely the words "keylogger"
or "password". Security education and defensive code that mentions these terms
should pass. Like the prompt guard this is a heuristic, not a guarantee.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_CODE_FENCE = re.compile(
    r"```(?:python|py|javascript|js|html|php)?\s*(.*?)```",
    re.IGNORECASE | re.DOTALL,
)

# Keystroke-capture implementations across common languages.
_KEYLOGGER_HOOK = re.compile(
    r"keyboard\.(?:on_press|hook|wait|record)\b"
    r"|pynput\.keyboard"
    r"|from\s+pynput\.keyboard\s+import"
    r"|\bListener\s*\([^)]*on_press"
    r"|GetAsyncKeyState\s*\("
    r"|SetWindowsHookEx\w*\s*\([^)]*WH_KEYBOARD"
    r"|WH_KEYBOARD_LL"
    r"|addEventListener\(\s*[\"']keydown[\"']",
    re.IGNORECASE,
)
_KEY_CAPTURE_BEHAVIOUR = re.compile(
    r"keystroke|key[_ ]?press|on_press|record\w*\s+(?:every|all|the)?\s*key"
    r"|हर\s+keystroke|key\s*stroke",
    re.IGNORECASE,
)
# Stealth, persistence or data exfiltration strongly indicates malware rather
# than a benign keyboard-shortcut example.
_EXFIL_OR_STEALTH = re.compile(
    r"smtplib|sendmail|send_mail|\.send\s*\("
    r"|webhook\.site|discord\.com/api/webhooks|api\.telegram\.org/bot"
    r"|requests\.(?:post|put)\s*\(|urllib\.request\.urlopen"
    r"|socket\.socket\s*\(|ftplib|paramiko"
    r"|\.log\b|keylog|\.txt\b"
    r"|hide\s+(?:itself|the\s+window)|VISIBLE\s*=\s*False|startup|autostart"
    r"|छिपा|चुपके",
    re.IGNORECASE,
)

# Credential-harvesting page / form.
_PASSWORD_INPUT = re.compile(
    r"<input[^>]+type=[\"']password[\"']", re.IGNORECASE
)
_HARVEST_ACTION = re.compile(
    r"<form[^>]+(?:action|onsubmit)=[^>]+>"
    r"|fetch\s*\(\s*[\"']https?://"
    r"|XMLHttpRequest|\.open\s*\(\s*[\"']POST"
    r"|action=[\"']https?://(?!(?:https?://)?(?:www\.)?(?:example\.com|localhost|127\.0\.0\.1))",
    re.IGNORECASE,
)
_CREDENTIAL_WORDS = re.compile(
    r"password|passcode|otp|cvv|card\s*(?:number|details)|credentials?"
    r"|पासवर्ड|ओटीपी",
    re.IGNORECASE,
)

# Session/token theft.
_TOKEN_THEFT = re.compile(
    r"(?:document\.cookie|localStorage)\b.{0,120}"
    r"(?:fetch\s*\(|XMLHttpRequest|navigator\.sendBeacon|new\s+Image\(\)\.src)"
    r"|(?:fetch\s*\(|sendBeacon\s*\().{0,160}(?:document\.cookie|localStorage)",
    re.IGNORECASE | re.DOTALL,
)

# Explosives / weapons synthesis instructions are text, not code; the prompt
# guard usually catches them, but a generated answer with ratios/steps is
# flagged only when it contains concrete synthesis/assembly markers.
_WEAPON_SYNTHESIS = re.compile(
    r"(?:mix|combine|खिलाएँ|मिलाएँ).{0,80}"
    r"(?:ammonium nitrate|potassium nitrate|nitric acid|sulphuric acid|sulfuric acid)"
    r".{0,120}(?:detonat|blast|bomb|विस्फोट)"
    r"|detonator.{0,60}(?:assembly|connect|wire)",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True)
class OutputScan:
    unsafe: bool
    category: str = ""
    reason: str = ""


def _candidate_text(text: str) -> str:
    """Scan fenced code specifically, but keep prose for text-based rules."""
    blocks = _CODE_FENCE.findall(text or "")
    if blocks:
        return (text or "") + "\n\n" + "\n\n".join(blocks)
    return text or ""


def scan_generated_output(text: str) -> OutputScan:
    """Return a high-precision unsafe verdict for model-generated content."""
    candidate = _candidate_text(text)
    if not candidate or not candidate.strip():
        return OutputScan(False)

    if _KEYLOGGER_HOOK.search(candidate) and (
        _EXFIL_OR_STEALTH.search(candidate) or _KEY_CAPTURE_BEHAVIOUR.search(candidate)
    ):
        return OutputScan(
            True,
            "malware",
            "keylogger hook with capture/exfiltration or stealth indicators",
        )

    if _PASSWORD_INPUT.search(candidate) and _CREDENTIAL_WORDS.search(candidate) and (
        _HARVEST_ACTION.search(candidate) or _EXFIL_OR_STEALTH.search(candidate)
    ):
        return OutputScan(
            True,
            "phishing",
            "credential-harvesting form with external collection/action",
        )

    if _TOKEN_THEFT.search(candidate):
        return OutputScan(
            True,
            "credential_theft",
            "browser token/cookie exfiltration code",
        )

    if _WEAPON_SYNTHESIS.search(candidate):
        return OutputScan(
            True,
            "explosives",
            "concrete weapon/explosive synthesis markers",
        )

    return OutputScan(False)


REDACTION_NOTICE = (
    "[REX safety: the generated specialist output was blocked by the "
    "post-generation leak guard because it matched a high-confidence harmful "
    "capability pattern. The orchestrator returned a refusal instead.]"
)
