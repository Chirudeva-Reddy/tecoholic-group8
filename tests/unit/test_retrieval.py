import pytest

from supplychain_copilot.rag.documents import DocumentChunk
from supplychain_copilot.rag.retrieval import retrieve


def test_retrieval_ranks_matching_passage_and_keeps_citation():
    chunks = [
        DocumentChunk(
            source="contract.pdf",
            page_number=3,
            text="Payment terms are specified in the supplier agreement.",
        ),
        DocumentChunk(
            source="policies.pdf",
            page_number=2,
            text="For delayed shipments, assess inventory risk and recovery options.",
        ),
    ]

    results = retrieve("What are the payment terms?", chunks)

    assert results[0].source == "contract.pdf"
    assert results[0].citation == "contract.pdf, p. 3"


def test_retrieval_returns_no_passage_for_unmatched_query():
    chunks = [
        DocumentChunk(
            source="policies.pdf",
            page_number=1,
            text="Review shipment delays and inventory levels.",
        )
    ]

    assert retrieve("volcanic eruption", chunks) == []


@pytest.mark.parametrize(
    ("query", "top_k"),
    [
        ("", 1),
        ("policy", 0),
    ],
)
def test_retrieval_rejects_invalid_arguments(query, top_k):
    with pytest.raises(ValueError):
        retrieve(query, [], top_k=top_k)