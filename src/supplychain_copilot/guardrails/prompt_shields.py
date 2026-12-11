"""Screen retrieved passages with Azure AI Content Safety Prompt Shields."""

import logging
import os
from time import sleep

import httpx
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from opentelemetry.trace import SpanKind

from supplychain_copilot.observability.tracing import trace_operation
from supplychain_copilot.rag.retrieval import RetrievedPassage


logger = logging.getLogger(__name__)


def shield_passages(
    question: str, passages: tuple[RetrievedPassage, ...]
) -> tuple[tuple[RetrievedPassage, ...], tuple[RetrievedPassage, ...]]:
    """Reject passages flagged by Prompt Shields and fail closed on service errors."""
    if not passages:
        return (), ()
    load_dotenv()
    endpoint = os.getenv("AZURE_CONTENT_SAFETY_ENDPOINT", "").strip().rstrip("/")
    if not endpoint:
        raise ValueError("Set AZURE_CONTENT_SAFETY_ENDPOINT for Prompt Shields")
    with DefaultAzureCredential() as credential:
        token = credential.get_token(
            "https://cognitiveservices.azure.com/.default"
        ).token
    with trace_operation("contentsafety.prompt_shields", SpanKind.CLIENT):
        for attempt in range(4):
            try:
                response = httpx.post(
                    f"{endpoint}/contentsafety/text:shieldPrompt",
                    params={"api-version": "2024-09-01"},
                    headers={"Authorization": f"Bearer {token}"},
                    json={
                        "userPrompt": question,
                        "documents": [p.text for p in passages],
                    },
                    timeout=30,
                )
                response.raise_for_status()
                result = response.json()
                break
            except (httpx.TransportError, httpx.HTTPStatusError) as error:
                retryable = isinstance(
                    error, httpx.TransportError
                ) or error.response.status_code in {429, 500, 502, 503, 504}
                if not retryable or attempt == 3:
                    if isinstance(error, httpx.HTTPStatusError):
                        raise RuntimeError(
                            f"Prompt Shields returned HTTP {error.response.status_code}: "
                            f"{error.response.text}"
                        ) from error
                    raise
                logger.warning(
                    "Prompt Shields request retry", extra={"attempt": attempt + 1}
                )
                sleep(2**attempt)
    if result["userPromptAnalysis"]["attackDetected"] is not False:
        raise ValueError("Prompt Shields rejected the user request")
    analyses = result["documentsAnalysis"]
    if len(analyses) != len(passages):
        raise ValueError("Prompt Shields returned the wrong number of document results")
    safe = []
    rejected = []
    for passage, analysis in zip(passages, analyses, strict=True):
        if analysis["attackDetected"] is True:
            rejected.append(passage)
        elif analysis["attackDetected"] is False:
            safe.append(passage)
        else:
            raise ValueError(
                "Prompt Shields returned an invalid attack detection result"
            )
    return tuple(safe), tuple(rejected)
