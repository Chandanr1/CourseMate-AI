import pytest

from src.pdf_processor import PDFError, extract_pages, safe_filename
from conftest import pdf_bytes


def test_physical_pages_and_low_text():
    pages = extract_pages(pdf_bytes("A regular page with enough text to extract.", "", "page 3"), 1)
    assert [page.number for page in pages] == [1, 2, 3]
    assert [page.low_text for page in pages] == [False, True, True]
    assert pages[1].text == ""
    assert pages[2].text == "page 3"


@pytest.mark.parametrize(("content", "message"), [
    (b"not a PDF", "header"),
    (b"%PDF-1.7 broken", "read"),
    (pdf_bytes("Some private course text.", encrypted=True), "Encrypted"),
    (b"x" * (1024**2 + 1), "upload limit"),
], ids=["not-pdf", "damaged", "encrypted", "oversize"])
def test_reject_unusable_pdfs(content, message):
    with pytest.raises(PDFError, match=message):
        extract_pages(content, 1)


def test_filename_is_safe_for_display():
    assert safe_filename(r"..\private/../topic<script>.PDF") == "topic_script_.pdf"
    assert safe_filename(".pdf") == "document.pdf"
