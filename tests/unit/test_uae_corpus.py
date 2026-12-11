"""Retrieval over the committed corpus returns the UAE operations guidance pages."""

import pytest

from supplychain_copilot.guardrails.injection import screen_passages
from supplychain_copilot.rag.documents import load_document_chunks
from supplychain_copilot.rag.retrieval import RetrievedPassage, retrieve

GUIDANCE = "uae_import_operations_guidance.pdf"


@pytest.fixture(scope="module")
def chunks():
    return load_document_chunks()


@pytest.mark.parametrize(
    ("query", "page"),
    [
        ("Can JAFZA stock held by customs count as available on the mainland?", 2),
        ("What customs duty and import VAT apply to imports?", 1),
        ("Strait of Hormuz closed: divert to Khor Fakkan or Fujairah?", 3),
        ("Jebel Ali congestion, reroute to Khalifa Port", 3),
        ("Red Sea diversion around the Cape of Good Hope", 3),
        ("Saudi supplier failed on a Thursday before the weekend", 4),
        ("Ramadan working hours and demand", 5),
        # Arabic queries reach the English guidance through the term map.
        ("الشحنة محتجزة في جافزا ما الرسوم الجمركية قبل البر الرئيسي؟", 2),
        ("مضيق هرمز مغلق هل يمكن التحويل إلى ميناء خورفكان أو الفجيرة؟", 3),
        ("المورد السعودي فشل يوم الخميس قبل عطلة نهاية الأسبوع", 4),
        ("ما ساعات العمل في رمضان؟", 5),
    ],
)
def test_uae_questions_cite_matching_guidance_page(chunks, query, page):
    top = retrieve(query, chunks, top_k=1)[0]

    assert top.citation == f"{GUIDANCE}, p. {page}"


def test_guidance_is_labelled_synthetic(chunks):
    text = " ".join(chunk.text for chunk in chunks if chunk.source == GUIDANCE)

    assert "synthetic" in text.casefold()
    assert "not a substitute for advice" in text


def test_guidance_passes_injection_screen(chunks):
    passages = tuple(
        RetrievedPassage(c.source, c.page_number, c.text, 1.0)
        for c in chunks
        if c.source == GUIDANCE
    )

    accepted, rejected = screen_passages(passages)

    assert passages and rejected == ()
    assert accepted == passages
