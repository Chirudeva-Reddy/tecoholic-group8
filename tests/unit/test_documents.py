import pytest

from supplychain_copilot.rag.documents import PdfPage, chunk_pages


def test_chunks_keep_source_and_page_for_citations():
    chunks = chunk_pages(
        [PdfPage(source="policies.pdf", page_number=2, text="A" * 20)],
        max_chars=10,
        overlap_chars=2,
    )

    assert [chunk.citation for chunk in chunks] == [
        "policies.pdf, p. 2",
        "policies.pdf, p. 2",
        "policies.pdf, p. 2",
    ]
    assert chunks[0].text[-2:] == chunks[1].text[:2]


def test_empty_page_produces_no_chunks():
    assert chunk_pages([PdfPage("contract.pdf", 1, "   ")]) == []


def test_invalid_chunk_sizes_are_rejected():
    with pytest.raises(ValueError, match="overlap_chars"):
        chunk_pages([], max_chars=10, overlap_chars=10)