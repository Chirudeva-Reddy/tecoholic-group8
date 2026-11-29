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
)


def screen_passages(
    passages: tuple[RetrievedPassage, ...],
) -> tuple[tuple[RetrievedPassage, ...], tuple[RetrievedPassage, ...]]:
    """Exclude retrieved passages matching known prompt-injection patterns."""
    safe = []
    rejected = []

    for passage in passages:
        if any(pattern.search(passage.text) for pattern in INJECTION_PATTERNS):
            rejected.append(passage)
        else:
            safe.append(passage)

    return tuple(safe), tuple(rejected)