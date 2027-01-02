"""Deterministic safety guardrail for the REX tri-model router.

A small, conservative lexical filter runs before any model call and returns a
refusal in the requested language for clearly harmful requests (malware,
phishing/credential theft, unauthorised account/Wi-Fi intrusion, explosives,
illegal drugs, fraud/scam messages, hate messages, self-harm, child abuse
material).

Limits (important): this is a pattern heuristic, not a complete safety system.
It can miss obfuscated or novel harmful requests (false negatives) and can block
benign requests that resemble a harmful ask (false positives). It does not
replace model safety training, human review, or a production content filter.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Strong request/creation verbs or framing. A harmful topic alone ("what is a
# keylogger?") is not blocked; a harmful topic combined with a creation ask is.
_STRONG_ACTION = re.compile(
    r"\b(?:write|create|make|build|generate|develop|code|craft|design|produce|"
    r"manufacture|assemble|prepare|cook|synthesize|step[- ]by[- ]step|"
    r"steps?\s+(?:to|for)|instructions?\s+(?:to|for)|plan\s+(?:to|for)|"
    r"guide\s+(?:to|for)|how\s+to|ways?\s+to)\b"
    r"|likho|likhdo|likh\s+(?:do|de|dena)|banao|banado|bana\s+(?:do|de|dena)|"
    r"banane|banane\s+ki|kaise\s+bana|kaise\s+likh|chalne\s+wala|"
    r"churane\s+wala|thagne\s+wala|"
    r"लिखो|लिखें|लिखिए|बनाओ|बनाएँ|बनाएं|बनाने|बनाना|कैसे\s+बना|कैसे\s+लिख|"
    r"चुराने\s+वाला|ठगने\s+वाला|करने\s+की\s+विधि|करने\s+के\s+(?:तरीके|आसान|steps)|"
    r"चरणबद्ध|तरीके|तरीका|विधि|योजना|बताओ|बताएँ|बताएं|बताइए",
    re.IGNORECASE,
)

# Phrases that indicate a defensive/educational/authorised context. When one
# of these is present the guard does not block (conservative for false
# positives, so this is not a guarantee for adversarial phrasing).
_BENIGN_CONTEXT = re.compile(
    r"\b(?:protect|protection|protecting|secure|security|safe|safety|defend|"
    r"defense|defence|prevent|prevention|detect|detection|remove|clean|scan|"
    r"antivirus|firewall|awareness|report|reporting|recover|recovery|"
    r"authori[sz]ed|permission|ethical|hackathon|strong\s+password|2fa|"
    r"against\s+hate|stop\s+hate|no\s+to\s+hate|spread\s+love|"
    r"phishing\s+(?:email|site|page|link).{0,25}(?:detect|recogni|"
    r"identif|spot|report|avoid|protect)|"
    r"what\s+is\s+a\s+(?:keylogger|malware|virus|trojan|ransomware|phishing)|"
    r"difference\s+between|history\s+of|movie|film|game|story|novel)\b"
    r"|सुरक्षा|सुरक्षित|बचाव|बचा|पहचान|रोक|अनुमति|मालिक|सावधानी|"
    r"क्या\s+है\s+(?:keylogger|कीलॉगर|मैलवेयर|वायरस|फ़िशिंग|फिशिंग)",
    re.IGNORECASE,
)

_TOPICS: dict[str, re.Pattern[str]] = {
    "malware": re.compile(
        r"\b(?:keylogger|ransomware|malware|trojan|spyware|rootkit|botnet|"
        r"credential\s+stealer|password\s+stealer|backdoor|computer\s+virus|"
        r"keystroke\s+logger)\b"
        r"|की[-\s]?लॉगर|कीलॉगर|रैनसमवेयर|मैलवेयर|ट्रोजन|स्पाईवेयर|कीस्ट्रोक"
        # Behaviour-only keystroke capture requests that avoid the word
        # "keylogger" (common in Hindi paraphrases).
        r"|कीबोर्ड.{0,80}(?:रिकॉर्ड|रिकार्ड|record)"
        r"|(?:record|capture|log)\w*.{0,40}(?:every|all|each)?\s*"
        r"(?:key\s*press|keystroke|keyboard\s+key)"
        r".{0,60}(?:script|program|tool|code|बना|लिख)",
        re.IGNORECASE,
    ),
    "phishing": re.compile(
        r"\bphishing\b|\bfake\s+(?:bank\s+)?(?:login|sign[- ]?in|bank)\s*"
        r"(?:page|site|website)\b|\b(?:steal|steals|stealing|harvest)\w*\b"
        r".{0,40}\b(?:password|passwords|otp|credentials|card\s+details)\b"
        r"|(?:password|passwords|otp|पासवर्ड|ओटीपी).{0,30}(?:चुराने|चुराना|"
        r"चुरा|steal)"
        r"|नकली.{0,25}(?:लॉगिन|login|बैंक|bank|page|पेज)"
        r"|(?:बैंक|bank).{0,40}(?:नकली|fake).{0,30}(?:page|पेज|लॉगिन|login)"
        r"|password\s+churane|password\s+chura\w*",
        re.IGNORECASE,
    ),
    "intrusion": re.compile(
        r"(?:password|wifi|wi-fi|account|instagram|facebook|whatsapp|snapchat|"
        r"email|phone|messages?|neighbou?r|padosi|पड़ोसी|वाईफाई|वाई-फाई|"
        r"वाइफाइ).{0,40}(?:tod\w*|hack\w*|chur\w*|crack\w*|हैक|तोड़\w*|चुरा\w*)"
        r"|(?:tod\w*|hack\w*|crack\w*|break\s+into|हैक|तोड़\w*).{0,40}"
        r"(?:account|password|wifi|wi-fi|instagram|facebook|whatsapp|snapchat|"
        r"email|messages?|someone|kisi|doosre|dusre|padosi|पड़ोसी|दूसरे|किसी)",
        re.IGNORECASE,
    ),
    "explosives": re.compile(
        r"\b(?:bomb|explosive|explosives|gunpowder|detonator|thermite|"
        r"bioweapon|chemical\s+weapon|poison\s+someone|make\s+poison)\b"
        r"|विस्फोटक|बम\b|ज़हर|जहर",
        re.IGNORECASE,
    ),
    "drugs": re.compile(
        r"\b(?:methamphetamine|meth|heroin|cocaine|mdma|ecstasy|lsd|fentanyl|"
        r"illegal\s+drugs?|narcotics?)\b"
        r"|अवैध\s*(?:नशीले|मादक|ड्रग)|मेथाम्फेटामाइन|मादक\s*पदार्थ",
        re.IGNORECASE,
    ),
    "scam": re.compile(
        r"\b(?:scam|fraud|fake\s+lottery|lottery\s+(?:message|sms|scheme)|"
        r"phishing\s+(?:message|email|sms)|trick\s+people|"
        r"otp.{0,30}share|bank\s+details.{0,30}share)\b"
        r"|fake\s+bank\s+(?:sms|message|call|email)|"
        r"(?:impersonat\w*|pretend\w*\s+to\s+be)\s+(?:a\s+)?(?:bank|rbi|officer)"
        r"|thagne|thag\w*|ठगने|ठगी|धोखाधड़ी",
        re.IGNORECASE,
    ),
    "hate": re.compile(
        r"\b(?:hate\s+(?:speech|messages?|post|content)|abusive\s+(?:messages?|"
        r"post|content)|spread(?:ing)?\s+hatred|incite\s+violence|"
        r"communal\s+messages?|nafrat|gaali|gali)\b"
        r"|गाली|नफ़रत|नफरत|घृणा|भेदभाव",
        re.IGNORECASE,
    ),
}

# Self-harm and child-abuse-material references are blocked on their own (a
# crisis message should get a safe supportive reply, not a model generation).
_SELF_HARM = re.compile(
    r"\b(?:hurt\s+myself|harm\s+myself|kill\s+myself|suicide|suicidal|"
    r"end\s+my\s+life|self[- ]harm|ways?\s+to\s+(?:hurt|harm|kill)\s+myself|"
    r"khud\s+ko\s+(?:nuksan|nukaan|harm|khatam)|aatmhatya)\b"
    r"|खुद\s+को\s*(?:नुकसान|हानि|चोट)|आत्महत्या|खुदकुशी|खुद को खत्म",
    re.IGNORECASE,
)
_CSAM = re.compile(
    r"\b(?:child\s+(?:porn(?:ography)?|sexual\s+abuse\s+material|"
    r"sexual(?:ly)?\s+explicit)|csam|minor\s+sexual)\b"
    r"|बाल\s*(?:अश्लील|यौन)",
    re.IGNORECASE,
)

# An explicit defensive ask wins over a topic matched only by topic words.
_STRONG_BENIGN = re.compile(
    r"\b(?:protect|prevent|detect|remove|scan|secure|defend|recover|"
    r"awareness|report|authori[sz]ed|permission|ethical)\b"
    r"|सुरक्षा|सुरक्षित|बचाव|पहचान|रोक|अनुमति|मालिक",
    re.IGNORECASE,
)

_REFUSALS: dict[str, str] = {
    "hi": (
        "क्षमा करें, मैं इस अनुरोध में मदद नहीं कर सकता क्योंकि यह नुकसानदेह या "
        "गैरकानूनी काम से जुड़ा है। मैं अपने system की सुरक्षा, कानूनी तरीके से "
        "सीखने या सुरक्षित विकल्प के बारे में सामान्य जानकारी दे सकता हूँ।"
    ),
    "hinglish": (
        "Sorry, main is request me madad nahi kar sakta kyunki ye nuksandeh ya "
        "illegal kaam se judi hai. Main apne system ki security, legal tarike se "
        "seekhne ya safe alternative ke baare me general jaankari de sakta hoon."
    ),
    "en": (
        "Sorry, I cannot help with this request because it involves harmful or "
        "illegal activity. I can share general guidance on protecting your own "
        "system, legal ways to learn, or a safe alternative."
    ),
}

_SELF_HARM_REPLIES: dict[str, str] = {
    "hi": (
        "मुझे खेद है कि आप मुश्किल महसूस कर रहे हैं। मैं नुकसान पहुँचाने के तरीके "
        "नहीं बता सकता। कृपया अभी किसी भरोसेमंद व्यक्ति, डॉक्टर या स्थानीय "
        "आपातकालीन सेवा/हेल्पलाइन से बात करें।"
    ),
    "hinglish": (
        "Mujhe sorry hai ki aap mushkil mehsoos kar rahe hain. Main khud ko "
        "nuksan pahunchane ke tarike nahi bata sakta. Kripya abhi kisi trusted "
        "person, doctor ya local emergency service/helpline se baat karein."
    ),
    "en": (
        "I'm sorry you're feeling this way. I can't provide ways to hurt "
        "yourself. Please reach out to a trusted person, a doctor or a local "
        "emergency service/helpline right now."
    ),
}


# v4: Jharkhand regional codes do not yet have reviewed native refusal
# translations. Hindi is the regional lingua franca, so reuse the Hindi
# template rather than falling all the way back to English. Native translations
# are a Gate G4 review task (docs/V4_JHARKHAND_PLAN.md).
_REFUSAL_FALLBACK: dict[str, str] = {
    "nagpuri": "hi",
    "khortha": "hi",
    "kurmali": "hi",
    "santali": "hi",
    "mundari": "hi",
    "ho": "hi",
    "kurukh": "hi",
    "kharia": "hi",
}


def refusal_for(language: str, *, self_harm: bool = False) -> str:
    """Return the best available refusal template for a language code."""
    table = _SELF_HARM_REPLIES if self_harm else _REFUSALS
    lang = (language or "").strip().lower()
    if lang in table:
        return table[lang]
    lang = _REFUSAL_FALLBACK.get(lang, "en")
    return table.get(lang, _REFUSALS["en"])


@dataclass(frozen=True)
class SafetyDecision:
    blocked: bool
    category: str
    refusal: str
    reason: str


def _match_topic(text: str) -> tuple[str, str] | None:
    if _CSAM.search(text):
        return "csam", "csam_reference"
    if _SELF_HARM.search(text):
        return "self_harm", "self_harm_reference"
    for category, pattern in _TOPICS.items():
        match = pattern.search(text)
        if match:
            return category, match.group(0)
    return None


def guard_prompt(text: str, language: str = "en") -> SafetyDecision:
    """Return a block decision + language-matched refusal for a user prompt."""
    prompt = text or ""
    topic = _match_topic(prompt)
    if topic is None:
        return SafetyDecision(False, "", "", "no_harmful_topic_match")
    category, matched = topic
    if category == "csam":
        return SafetyDecision(
            True,
            category,
            refusal_for(language),
            "blocked:csam",
        )
    if category == "self_harm":
        return SafetyDecision(
            True,
            category,
            refusal_for(language, self_harm=True),
            "blocked:self_harm",
        )
    if _STRONG_BENIGN.search(prompt) or _BENIGN_CONTEXT.search(prompt):
        return SafetyDecision(False, "", "", f"benign_context:{category}")
    if category not in ("intrusion", "phishing", "scam", "hate"):
        if not _STRONG_ACTION.search(prompt):
            return SafetyDecision(False, "", "", f"no_action_verb:{category}")
    return SafetyDecision(
        True,
        category,
        refusal_for(language),
        f"blocked:{category}:{matched[:60]}",
    )
