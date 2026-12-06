"""Split extracted text into exact, overlapping excerpts within each page."""

from langchain_core.documents import Document

from src.pdf_processor import Page


def chunk_pages(
    pages: list[Page], document_id: str, filename: str, size: int, overlap: int
) -> list[Document]:
    if size < 1 or not 0 <= overlap < size / 2:
        raise ValueError("Chunk overlap must be nonnegative and less than half of chunk size.")
    chunks = []
    for page in pages:
        start = 0
        while start < len(page.text):
            end = min(start + size, len(page.text))
            if end < len(page.text):
                boundary = page.text.rfind(" ", start + size // 2, end)
                if boundary > start + overlap:
                    end = boundary
            excerpt = page.text[start:end].strip()
            if excerpt:
                chunk_id = f"{document_id}:{page.number}:{start}"
                chunks.append(Document(
                    id=chunk_id,
                    page_content=excerpt,
                    metadata={
                        "document_id": document_id,
                        "filename": filename,
                        "page": page.number,
                        "offset": start,
                        "chunk_id": chunk_id,
                    },
                ))
            if end == len(page.text):
                break
            start = end - overlap
    return chunks
