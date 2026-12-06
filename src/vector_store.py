"""Persistent Chroma collections with LangChain indexing and search."""

from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


class VectorStore:
    def __init__(self, path: Path, embeddings: Embeddings):
        self.client = chromadb.PersistentClient(
            path=str(path), settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.embeddings = embeddings

    def create(self, name: str) -> None:
        self.client.create_collection(name, configuration={"hnsw": {"space": "cosine"}})

    def collection_names(self) -> list[str]:
        return [collection.name for collection in self.client.list_collections()]

    def drop(self, name: str) -> None:
        self.client.delete_collection(name)

    def _langchain(self, name: str) -> Chroma:
        return Chroma(
            client=self.client, collection_name=name, embedding_function=self.embeddings,
            create_collection_if_not_exists=False,
        )

    def add(self, name: str, chunks: list[Document]) -> None:
        if chunks:
            store = self._langchain(name)
            for start in range(0, len(chunks), 64):
                batch = chunks[start:start + 64]
                store.add_documents(batch, ids=[chunk.metadata["chunk_id"] for chunk in batch])

    def delete_document(self, name: str, document_id: str) -> None:
        self.client.get_collection(name).delete(where={"document_id": document_id})

    def search(self, name: str, query: str, document_ids: list[str], k: int) -> list[Document]:
        if not document_ids or not self.client.get_collection(name).count():
            return []
        return self._langchain(name).similarity_search(
            query, k=k, filter={"document_id": {"$in": document_ids}}
        )

    def read(self, name: str, document_ids: list[str]) -> list[Document]:
        if not document_ids:
            return []
        collection = self.client.get_collection(name)
        chunks = []
        offset = 0
        while True:
            records = collection.get(
                where={"document_id": {"$in": document_ids}},
                include=["documents", "metadatas"], limit=256, offset=offset,
            )
            for chunk_id, text, metadata in zip(
                records["ids"], records["documents"], records["metadatas"], strict=True
            ):
                chunks.append(Document(id=chunk_id, page_content=text, metadata=metadata))
            if len(records["ids"]) < 256:
                break
            offset += 256
        return sorted(chunks, key=lambda item: (
            item.metadata["document_id"], item.metadata["page"], item.metadata["offset"]
        ))
