"""Shared deterministic test fixtures. Chroma and PDF extraction stay real."""

import re

import pymupdf
import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from config.settings import Settings
from src.document_manager import DocumentManager


def pdf_bytes(*texts: str, encrypted: bool = False) -> bytes:
    with pymupdf.open() as document:
        for text in texts:
            page = document.new_page()
            if text:
                page.insert_text((72, 72), text)
        if encrypted:
            return document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="private", owner_pw="owner")
        return document.tobytes()


class TestEmbeddings(Embeddings):
    """An inexpensive word-presence vector to test plumbing independently of model quality."""

    __test__ = False
    vocabulary = ("dijkstra", "shortest", "tcp", "syn", "index", "database", "ignore", "secret")

    def __init__(self):
        self.document_calls = 0

    def embed_query(self, text: str) -> list[float]:
        words = set(re.findall(r"[a-z]+", text.lower()))
        return [float(word in words) for word in self.vocabulary] + [0.1]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.document_calls += 1
        return [self.embed_query(text) for text in texts]


@pytest.fixture
def library(tmp_path):
    return DocumentManager(Settings(data_dir=tmp_path), TestEmbeddings())


@pytest.fixture
def chunk():
    def create(text, page=1, offset=0):
        return Document(page_content=text, metadata={
            "document_id": "example", "filename": "notes.pdf", "page": page,
            "offset": offset, "chunk_id": f"example:{page}:{offset}",
        })
    return create


class ScriptedProvider:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []

    def complete(self, system, payload):
        self.calls.append((system, payload))
        return next(self.responses)


@pytest.fixture
def provider():
    return ScriptedProvider
