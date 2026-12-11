import math
import re
from collections import Counter
from dataclasses import dataclass

from supplychain_copilot.rag.documents import DocumentChunk


@dataclass(frozen=True)
class RetrievedPassage:
    source: str
    page_number: int
    text: str
    score: float

    @property
    def citation(self) -> str:
        return f"{self.source}, p. {self.page_number}"


_ARABIC_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670]")
_ARABIC_ALIF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا"})
_ARABIC_SEARCH_TERMS: dict[str, tuple[str, ...]] = {
    "تاخر": ("delay", "delayed"),
    "تاخير": ("delay", "delayed"),
    "متاخرة": ("delay", "delayed"),
    "الشحنة": ("shipment",),
    "شحنتنا": ("shipment",),
    "المخزون": ("inventory", "stock"),
    "مخزوننا": ("inventory", "stock"),
    "العقد": ("contract", "agreement"),
    "العقود": ("contract", "agreement"),
    "التخليص": ("clearance",),
    "الجمركي": ("customs",),
    "الجمارك": ("customs",),
    "جافزا": ("jafza",),
    "هرمز": ("hormuz",),
    "المسار": ("route", "reroute"),
    "المورد": ("supplier",),
    "الموردين": ("suppliers",),
    "رمضان": ("ramadan",),
    "العيد": ("eid",),
    "عيد": ("eid",),
    "الاسبوع": ("weekend", "week"),
    "عطلة": ("weekend", "holiday"),
    "السعودية": ("saudi", "ksa"),
    "السعودي": ("saudi", "ksa"),
    "الخميس": ("thursday",),
    "ميناء": ("port",),
    "الميناء": ("port",),
    "خليفة": ("khalifa",),
    "خورفكان": ("khor", "fakkan"),
    "الفجيرة": ("fujairah",),
    "جبل": ("jebel",),
    "مضيق": ("strait",),
    "الاحمر": ("red",),
    "تحويل": ("diversion", "divert"),
    "الرسوم": ("duty",),
    "رسوم": ("duty",),
    "التعرفة": ("tariff",),
    "الجمركية": ("customs", "duty"),
    "ضريبة": ("vat",),
    "الحرة": ("free", "zone"),
    "الرئيسي": ("mainland",),
    "المبردة": ("cold", "chain", "reefer"),
    "التمور": ("dates",),
    "الادوية": ("pharmaceutical", "pharmaceuticals"),
    "الطلب": ("demand",),
}


def _tokens(text: str) -> list[str]:
    normalized = _ARABIC_DIACRITICS.sub("", text).translate(_ARABIC_ALIF)
    return re.findall(r"[^\W_]+", normalized.casefold())


def _query_terms(query: str) -> set[str]:
    """Match Arabic disruption vocabulary against English source documents."""
    terms = set(_tokens(query))
    return terms | {
        keyword for term in terms for keyword in _ARABIC_SEARCH_TERMS.get(term, ())
    }


def retrieve(
    query: str,
    chunks: list[DocumentChunk],
    top_k: int = 3,
) -> list[RetrievedPassage]:
    """Rank chunks with BM25-style keyword matching and retain page citations."""
    if not query.strip():
        raise ValueError("query must not be empty")
    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")
    if not chunks:
        return []

    query_terms = _query_terms(query)
    if not query_terms:
        return []

    tokenized_chunks = [_tokens(chunk.text) for chunk in chunks]
    document_count = len(chunks)
    average_length = sum(map(len, tokenized_chunks)) / document_count
    if average_length == 0:
        return []

    document_frequencies = Counter(
        term
        for terms in tokenized_chunks
        for term in set(terms)
    )

    k1 = 1.5
    b = 0.75
    ranked: list[RetrievedPassage] = []

    for chunk, terms in zip(chunks, tokenized_chunks):
        frequencies = Counter(terms)
        length = len(terms)
        score = 0.0

        for term in query_terms:
            term_frequency = frequencies[term]
            if term_frequency == 0:
                continue

            doc_frequency = document_frequencies[term]
            inverse_document_frequency = math.log(
                1 + (document_count - doc_frequency + 0.5)
                / (doc_frequency + 0.5)
            )
            denominator = term_frequency + k1 * (
                1 - b + b * length / average_length
            )
            score += (
                inverse_document_frequency
                * term_frequency
                * (k1 + 1)
                / denominator
            )

        if score > 0:
            ranked.append(
                RetrievedPassage(
                    source=chunk.source,
                    page_number=chunk.page_number,
                    text=chunk.text,
                    score=score,
                )
            )

    ranked.sort(key=lambda result: (-result.score, result.source, result.page_number))
    return ranked[:top_k]