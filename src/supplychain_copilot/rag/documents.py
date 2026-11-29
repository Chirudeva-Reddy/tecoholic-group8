from dataclasses import dataclass
from pathlib import Path
import re

from pypdf import PdfReader


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
PDF_DIRECTORIES = (
    REPOSITORY_ROOT / "data" / "policies",
    REPOSITORY_ROOT / "data" / "contracts",
)


@dataclass(frozen=True)
class PdfPage:
    source: str
    page_number: int
    text: str


@dataclass(frozen=True)
class DocumentChunk:
    source: str
    page_number: int
    text: str

    @property
    def citation(self) -> str:
        return f"{self.source}, p. {self.page_number}"


def extract_pdf_pages(
    directories: tuple[Path, ...] = PDF_DIRECTORIES,
) -> list[PdfPage]:
    """Extract text from PDFs in the supplied directories."""
    pdf_paths = sorted(
        path
        for directory in directories
        if directory.is_dir()
        for path in directory.glob("*.pdf")
    )
    if not pdf_paths:
        raise FileNotFoundError("No PDF files found in the policy or contract folders")

    pages: list[PdfPage] = []
    for path in pdf_paths:
        extracted_for_file = 0
        with path.open("rb") as file:
            reader = PdfReader(file)
            for page_number, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                if text:
                    pages.append(PdfPage(path.name, page_number, text))
                    extracted_for_file += 1

        if extracted_for_file == 0:
            raise ValueError(
                f"No selectable text found in {path.name}; "
                "it may be scanned and require OCR"
            )

    return pages


def chunk_pages(
    pages: list[PdfPage],
    max_chars: int = 1200,
    overlap_chars: int = 150,
) -> list[DocumentChunk]:
    """Split extracted pages into overlapping chunks with page-level citations."""
    if max_chars <= 0:
        raise ValueError("max_chars must be greater than zero")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("overlap_chars must be non-negative and less than max_chars")

    chunks: list[DocumentChunk] = []
    step = max_chars - overlap_chars

    for page in pages:
        text = re.sub(r"\s+", " ", page.text).strip()
        for start in range(0, len(text), step):
            chunk_text = text[start : start + max_chars].strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        source=page.source,
                        page_number=page.page_number,
                        text=chunk_text,
                    )
                )

    return chunks


def load_document_chunks() -> list[DocumentChunk]:
    """Extract and chunk all policy and contract PDFs."""
    return chunk_pages(extract_pdf_pages())