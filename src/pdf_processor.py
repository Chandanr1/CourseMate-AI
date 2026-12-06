"""Validate PDFs and extract ordered, one-based physical pages."""

import re
import os
from dataclasses import dataclass
from pathlib import Path

import pymupdf


class PDFError(ValueError):
    """An upload cannot be processed as an ordinary PDF."""


@dataclass(frozen=True)
class Page:
    number: int
    text: str
    ocr_unresolved: bool = False

    @property
    def low_text(self) -> bool:
        return sum(character.isalnum() for character in self.text) < 30


def safe_filename(name: str) -> str:
    name = re.split(r"[/\\]", name)[-1]
    stem = name[:-4] if name.lower().endswith(".pdf") else name
    stem = re.sub(r"[^\w .-]", "_", stem).strip(" .")[:120].rstrip(" .")
    return f"{stem or 'document'}.pdf"


def read_page(page, number: int) -> Page:
    native = Page(number, page.get_text("text", sort=True).strip())
    if not native.low_text or not page.get_image_info():
        return native
    tessdata = os.environ.get("TESSDATA_PREFIX") or str(
        Path(__file__).resolve().parents[1] / "data" / "tessdata"
    )
    if (Path(tessdata) / "eng.traineddata").is_file():
        try:
            layer = page.get_textpage_ocr(language="eng", tessdata=tessdata, dpi=200, full=False)
            recovered = page.get_text("text", textpage=layer, sort=True).strip()
            if len(recovered.split()) > len(native.text.split()) or (
                sum(c.isalnum() for c in recovered) > sum(c.isalnum() for c in native.text)
            ):
                return Page(number, recovered)
        except (RuntimeError, ValueError):
            pass
    return Page(number, native.text, ocr_unresolved=True)


def extract_pages(content: bytes, max_mib: int) -> list[Page]:
    if len(content) > max_mib * 1024 * 1024:
        raise PDFError(f"This PDF exceeds the {max_mib} MiB upload limit.")
    if b"%PDF-" not in content[:1024]:
        raise PDFError("This file does not have a PDF header.")
    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            if document.needs_pass or (document.metadata or {}).get("encryption"):
                raise PDFError("Encrypted PDFs are unsupported. Upload an unlocked copy.")
            if document.is_repaired or document.page_count < 1:
                raise PDFError("This PDF is damaged or has no pages. Export a fresh copy.")
            return [
                read_page(page, number)
                for number, page in enumerate(document, start=1)
            ]
    except PDFError:
        raise
    except (RuntimeError, ValueError) as error:
        raise PDFError("Could not read this PDF. Export a fresh copy and try again.") from error
