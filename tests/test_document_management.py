import os
import subprocess
import sys

import pytest

from config.settings import ROOT
from src.document_manager import DocumentManager, LibraryError
from conftest import TestEmbeddings, pdf_bytes


def test_duplicate_reuses_index_and_delete_removes_vectors(library):
    content = pdf_bytes("TCP SYN starts a reliable byte-stream connection.")
    original, duplicate = library.upload("../notes.pdf", content)
    assert not duplicate
    assert original.filename == "notes.pdf"
    assert library.upload("renamed.pdf", content) == (original, True)
    assert library.vectors.embeddings.document_calls == 1
    assert library.vectors.read(library.state.collection, [original.document_id])
    library.delete(original.document_id)
    assert not library.documents()
    assert not library.vectors.read(library.state.collection, [original.document_id])
    assert not list(library.uploads.glob("*.pdf"))


def test_blank_pdf_is_retained_without_embeddings(library):
    info, _ = library.upload("scan.pdf", pdf_bytes(""))
    assert info.low_text_pages == (1,)
    assert not info.chunk_count and "OCR" in info.status
    assert library.vectors.embeddings.document_calls == 0
    assert not library.search("question", [info.document_id])


def test_persistence_in_a_fresh_process(library):
    info, _ = library.upload("persistent.pdf", pdf_bytes("A TCP connection starts by sending SYN."))
    code = """
import sys
from pathlib import Path
from config.settings import Settings
from src.document_manager import DocumentManager
from conftest import TestEmbeddings
library = DocumentManager(Settings(data_dir=Path(sys.argv[1])), TestEmbeddings())
record, = library.documents()
assert record.filename == 'persistent.pdf'
assert library.search('tcp syn', [record.document_id])[0].metadata['page'] == 1
assert library.vectors.embeddings.document_calls == 0
"""
    result = subprocess.run(
        [sys.executable, "-c", code, str(library.settings.data_dir)],
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "tests")},
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert info.page_count == 1


def test_configuration_change_requires_rebuild(library):
    info, _ = library.upload("notes.pdf", pdf_bytes("A database index helps ordered range lookups."))
    settings = library.settings.model_copy(update={"chunk_size": 800})
    rebuilt = DocumentManager(settings, TestEmbeddings())
    assert rebuilt.needs_rebuild
    with pytest.raises(LibraryError, match="explicit rebuild"):
        rebuilt.search("database index", [info.document_id])
    rebuilt.rebuild()
    assert not rebuilt.needs_rebuild
    assert rebuilt.documents() == [info]
    assert library.state.collection not in rebuilt.vectors.collection_names()
    rebuilt.reset()
    assert not rebuilt.documents()
    assert not list(rebuilt.uploads.glob("*.pdf"))
    assert len(rebuilt.vectors.collection_names()) == 1


def test_failed_upload_is_unpublished_and_retriable(library, monkeypatch):
    original = library.vectors.add
    content = pdf_bytes("A database index helps ordered range lookups.")

    def partial_write(name, chunks):
        original(name, chunks)
        raise RuntimeError("Interrupted index write")

    monkeypatch.setattr(library.vectors, "add", partial_write)
    with pytest.raises(RuntimeError, match="Interrupted"):
        library.upload("notes.pdf", content)
    assert not library.documents()
    assert library.vectors.client.get_collection(library.state.collection).count() == 0
    assert not list(library.uploads.glob("*.pdf"))
    monkeypatch.setattr(library.vectors, "add", original)
    assert not library.upload("notes.pdf", content)[1]


def test_failed_rebuild_keeps_previous_index(library, monkeypatch):
    info, _ = library.upload("notes.pdf", pdf_bytes("A database index helps ordered range lookups."))
    active = library.state.collection

    def fail(*args):
        raise RuntimeError("Embedding temporarily unavailable")

    monkeypatch.setattr(library.vectors, "add", fail)
    with pytest.raises(RuntimeError, match="Embedding temporarily unavailable"):
        library.rebuild()
    assert library.vectors.collection_names() == [active]
    assert library.search("database index", [info.document_id])[0].metadata["page"] == 1
