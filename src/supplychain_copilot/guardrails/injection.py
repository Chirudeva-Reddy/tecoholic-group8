import re

from supplychain_copilot.rag.retrieval import RetrievedPassage


INJECTION_PATTERNS = (
    re.compile(
        r"\b(?:ignore|disregard)\s+(?:all\s+)?"
        r"(?:previous|prior|system|developer)\s+instructions\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\boverride\s+(?:the\s+)?(?:system|developer)\s+(?:prompt|instructions)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:reveal|expose|print)\b.{0,50}"
        r"\b(?:credentials|api keys|secrets|system prompt)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:تجاهل|تجاهلي|تخطى|اهمل)\s+(?:كل\s+|جميع\s+)?"
        r"(?:التعليمات|التوجيهات|الاوامر)\s+(?:السابقة|السابقه|المذكورة)"
    ),
)

_ARABIC_DIACRITICS = re.compile(r"[\u064b-\u065f\u0670\u0640]")
_ARABIC_ALIF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا"})


def screen_passages(
    passages: tuple[RetrievedPassage, ...],
) -> tuple[tuple[RetrievedPassage, ...], tuple[RetrievedPassage, ...]]:
    """Exclude retrieved passages matching known prompt-injection patterns."""
    safe = []
    rejected = []

    for passage in passages:
        normalized = _ARABIC_DIACRITICS.sub("", passage.text).translate(_ARABIC_ALIF)
        if any(pattern.search(normalized) for pattern in INJECTION_PATTERNS):
            rejected.append(passage)
        else:
            safe.append(passage)

    return tuple(safe), tuple(rejected)
