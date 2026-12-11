"""Entra-authenticated hybrid search over page-cited document chunks."""

import hashlib
import logging
import os
from time import sleep
from typing import Any

import httpx
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from opentelemetry.trace import SpanKind

from supplychain_copilot.llm.foundry import generate_embeddings
from supplychain_copilot.observability.tracing import trace_operation
from supplychain_copilot.rag.documents import DocumentChunk
from supplychain_copilot.rag.retrieval import RetrievedPassage


logger = logging.getLogger(__name__)
API_VERSION = "2024-07-01"
VECTOR_DIMENSIONS = 1536


def _setting(name: str) -> str:
    load_dotenv()
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Set {name} for Azure hybrid retrieval")
    return value


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed text in the configured Foundry deployment."""
    if not texts or any(not text.strip() for text in texts):
        raise ValueError("Embedding inputs must contain non-empty text")
    vectors = generate_embeddings(texts)
    if len(vectors) != len(texts) or any(
        len(vector) != VECTOR_DIMENSIONS for vector in vectors
    ):
        raise ValueError(
            "Embedding response count or dimensions do not match the index"
        )
    return vectors


def _request(method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
    endpoint = _setting("AZURE_SEARCH_ENDPOINT").rstrip("/")
    with DefaultAzureCredential() as credential:
        token = credential.get_token("https://search.azure.com/.default").token
    with trace_operation("search.request", SpanKind.CLIENT) as span:
        span.set_attribute("http.request.method", method)
        for attempt in range(4):
            try:
                response = httpx.request(
                    method,
                    f"{endpoint}{path}",
                    params={"api-version": API_VERSION},
                    headers={"Authorization": f"Bearer {token}"},
                    json=body,
                    timeout=60,
                )
                response.raise_for_status()
                return response.json()
            except (httpx.TransportError, httpx.HTTPStatusError) as error:
                retryable = isinstance(
                    error, httpx.TransportError
                ) or error.response.status_code in {429, 500, 502, 503, 504}
                if not retryable or attempt == 3:
                    if isinstance(error, httpx.HTTPStatusError):
                        raise RuntimeError(
                            f"Azure Search {method} {path} returned "
                            f"HTTP {error.response.status_code}: {error.response.text}"
                        ) from error
                    raise
                logger.warning(
                    "Azure Search request retry", extra={"attempt": attempt + 1}
                )
                sleep(2**attempt)
    raise RuntimeError("Azure Search request did not return a response")


def create_index() -> None:
    """Create the configured index; do not overwrite an existing index."""
    index = _setting("AZURE_SEARCH_INDEX")
    _request(
        "POST",
        "/indexes",
        {
            "name": index,
            "fields": [
                {"name": "id", "type": "Edm.String", "key": True},
                {"name": "source", "type": "Edm.String", "retrievable": True},
                {"name": "page", "type": "Edm.Int32", "retrievable": True},
                {
                    "name": "text",
                    "type": "Edm.String",
                    "searchable": True,
                    "retrievable": True,
                },
                {
                    "name": "vector",
                    "type": "Collection(Edm.Single)",
                    "searchable": True,
                    "retrievable": False,
                    "dimensions": VECTOR_DIMENSIONS,
                    "vectorSearchProfile": "masar",
                },
            ],
            "vectorSearch": {
                "algorithms": [{"name": "hnsw", "kind": "hnsw"}],
                "profiles": [{"name": "masar", "algorithm": "hnsw"}],
            },
        },
    )


def index_chunks(chunks: list[DocumentChunk]) -> int:
    """Upload a complete batch; raise if Azure rejects any individual document."""
    vectors = embed_texts([chunk.text for chunk in chunks])
    documents = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        identity = f"{chunk.source}\0{chunk.page_number}\0{chunk.text}"
        documents.append(
            {
                "@search.action": "upload",
                "id": hashlib.sha256(identity.encode()).hexdigest(),
                "source": chunk.source,
                "page": chunk.page_number,
                "text": chunk.text,
                "vector": vector,
            }
        )
    index = _setting("AZURE_SEARCH_INDEX")
    result = _request("POST", f"/indexes/{index}/docs/index", {"value": documents})
    failed = [item for item in result["value"] if not item["status"]]
    if failed:
        raise RuntimeError(f"Azure Search rejected {len(failed)} chunks: {failed}")
    return len(documents)


def retrieve_hybrid(query: str, top_k: int) -> list[RetrievedPassage]:
    """Run keyword and vector search together, preserving page-level citations."""
    if not query.strip() or top_k <= 0:
        raise ValueError("query must be non-empty and top_k must be greater than zero")
    vector = embed_texts([query])[0]
    index = _setting("AZURE_SEARCH_INDEX")
    result = _request(
        "POST",
        f"/indexes/{index}/docs/search",
        {
            "search": query,
            "vectorQueries": [
                {"kind": "vector", "vector": vector, "fields": "vector", "k": top_k}
            ],
            "select": "source,page,text",
            "top": top_k,
        },
    )
    return [
        RetrievedPassage(
            item["source"], item["page"], item["text"], item["@search.score"]
        )
        for item in result["value"]
    ]
