"""Manage the PDF library and publish only fully indexed documents."""

import hashlib
import json
import os
import re
from threading import RLock
from uuid import uuid4

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from pydantic import BaseModel

from config.settings import Settings
from src.embeddings import LocalEmbeddings
from src.pdf_processor import Page, extract_pages, safe_filename
from src.text_chunker import chunk_pages
from src.vector_store import VectorStore


class LibraryError(RuntimeError):
    pass


class DocumentInfo(BaseModel, frozen=True):
    document_id: str
    filename: str
    page_count: int
    text_pages: int
    low_text_pages: tuple[int, ...]
    ocr_unresolved_pages: tuple[int, ...] = ()
    chunk_count: int

    @property
    def status(self) -> str:
        if self.ocr_unresolved_pages:
            return "Some image-based pages need OCR review."
        if not self.text_pages:
            return "No extractable text. Scanned pages may require OCR."
        if self.low_text_pages:
            return f"Text extracted on {self.text_pages}/{self.page_count} pages. Some pages contain little text."
        return "Text extracted"


class LibraryState(BaseModel):
    collection: str
    index_config: dict
    documents: dict[str, DocumentInfo]


class DocumentManager:
    def __init__(self, settings: Settings, embeddings: Embeddings | None = None):
        self.settings = settings
        self.lock = RLock()
        self.uploads = settings.data_dir / "uploads"
        self.uploads.mkdir(parents=True, exist_ok=True)
        self.manifest = settings.data_dir / "library.json"
        self.vectors = VectorStore(
            settings.data_dir / "chroma",
            embeddings if embeddings is not None else LocalEmbeddings(
                settings.embedding_model, settings.resolved_embedding_revision
            ),
        )
        self.cleanup_pending = False
        if self.manifest.exists():
            self.state = LibraryState.model_validate_json(self.manifest.read_bytes())
        else:
            self._commit(LibraryState(
                collection=self._new_collection(), index_config=settings.index_config, documents={}
            ))
        self._cleanup()

    @property
    def needs_rebuild(self) -> bool:
        with self.lock:
            return (
                self.state.index_config != self.settings.index_config
                or self.state.collection not in self.vectors.collection_names()
            )

    def _require_current_index(self) -> None:
        if self.needs_rebuild:
            raise LibraryError("The index needs an explicit rebuild. Use Rebuild index in the sidebar.")

    def _new_collection(self) -> str:
        name = f"coursemate-{uuid4().hex}"
        self.vectors.create(name)
        return name

    def _commit(self, state: LibraryState) -> None:
        temporary = self.manifest.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(state.model_dump(mode="json"), file, ensure_ascii=False, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, self.manifest)
        self.state = state

    def _cleanup(self) -> None:
        """Retry deletion of unreferenced data after a failed or interrupted operation."""
        self.cleanup_pending = False
        try:
            collections = self.vectors.collection_names()
            for name in collections:
                if name.startswith("coursemate-") and name != self.state.collection:
                    self.vectors.drop(name)
            for path in self.uploads.glob("*.pdf"):
                if re.fullmatch(r"[a-f0-9]{64}", path.stem) and path.stem not in self.state.documents:
                    if self.state.collection in collections:
                        self.vectors.delete_document(self.state.collection, path.stem)
                    path.unlink()
        except Exception:
            self.cleanup_pending = True

    def documents(self) -> list[DocumentInfo]:
        with self.lock:
            return list(self.state.documents.values())

    def _prepare(self, document_id: str, filename: str, pages: list[Page]) -> tuple[DocumentInfo, list[Document]]:
        chunks = chunk_pages(
            pages, document_id, filename, self.settings.chunk_size, self.settings.chunk_overlap
        )
        info = DocumentInfo(
            document_id=document_id, filename=filename, page_count=len(pages),
            text_pages=sum(bool(page.text) for page in pages),
            low_text_pages=tuple(page.number for page in pages if page.low_text),
            ocr_unresolved_pages=tuple(page.number for page in pages if page.ocr_unresolved),
            chunk_count=len(chunks),
        )
        return info, chunks

    def upload(self, filename: str, content: bytes) -> tuple[DocumentInfo, bool]:
        """Return the document record and whether it was already indexed."""
        with self.lock:
            document_id = hashlib.sha256(content).hexdigest()
            if document_id in self.state.documents:
                return self.state.documents[document_id], True
            self._require_current_index()
            pages = extract_pages(content, self.settings.max_upload_mib)
            info, chunks = self._prepare(document_id, safe_filename(filename), pages)
            path = self.uploads / f"{document_id}.pdf"
            try:
                if path.exists():
                    self.vectors.delete_document(self.state.collection, document_id)
                path.write_bytes(content)
                self.vectors.add(self.state.collection, chunks)
                self._commit(self.state.model_copy(update={
                    "documents": {**self.state.documents, document_id: info},
                }))
            except Exception:
                self._cleanup()
                raise
            return info, False

    def delete(self, document_id: str) -> None:
        with self.lock:
            documents = self.state.documents.copy()
            if documents.pop(document_id, None) is None:
                return
            self._commit(self.state.model_copy(update={"documents": documents}))
            self._cleanup()

    def reset(self) -> None:
        with self.lock:
            self._commit(LibraryState(
                collection=self._new_collection(), index_config=self.settings.index_config,
                documents={},
            ))
            self._cleanup()

    def rebuild(self) -> None:
        with self.lock:
            collection = self._new_collection()
            documents = {}
            try:
                for info in self.state.documents.values():
                    content = (self.uploads / f"{info.document_id}.pdf").read_bytes()
                    if hashlib.sha256(content).hexdigest() != info.document_id:
                        raise LibraryError("A retained PDF changed on disk. Restore it or delete and re-upload.")
                    # A new-upload limit must not prevent rebuilding older accepted PDFs.
                    retained_mib = (len(content) + 2**20 - 1) // 2**20
                    pages = extract_pages(content, max(self.settings.max_upload_mib, retained_mib))
                    record, chunks = self._prepare(info.document_id, info.filename, pages)
                    self.vectors.add(collection, chunks)
                    documents[info.document_id] = record
                self._commit(LibraryState(
                    collection=collection, index_config=self.settings.index_config, documents=documents
                ))
            finally:
                self._cleanup()

    def _selected(self, document_ids: list[str]) -> list[str]:
        return [identifier for identifier in dict.fromkeys(document_ids) if identifier in self.state.documents]

    def search(self, query: str, document_ids: list[str]) -> list[Document]:
        with self.lock:
            self._require_current_index()
            selected = [
                identifier for identifier in self._selected(document_ids)
                if self.state.documents[identifier].chunk_count
            ]
            return self.vectors.search(self.state.collection, query, selected, self.settings.top_k)

    def selected_content(
        self, document_ids: list[str], start: int, end: int | None
    ) -> tuple[list[Document], int]:
        with self.lock:
            self._require_current_index()
            selected = self._selected(document_ids)
            documents = [self.state.documents[identifier] for identifier in selected]
            pages = sum(
                max(0, min(info.page_count, end or info.page_count) - start + 1)
                for info in documents
            )
            chunks = [
                chunk for chunk in self.vectors.read(self.state.collection, selected)
                if chunk.metadata["page"] >= start and (end is None or chunk.metadata["page"] <= end)
            ]
            return chunks, pages
