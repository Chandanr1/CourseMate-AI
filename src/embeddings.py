"""Lazy, CPU-only Sentence Transformers embeddings through LangChain."""

from functools import cached_property

from langchain_core.embeddings import Embeddings


class EmbeddingError(RuntimeError):
    pass


class LocalEmbeddings(Embeddings):
    def __init__(self, model: str, revision: str = ""):
        self.model = model
        self.revision = revision

    @cached_property
    def backend(self):
        from langchain_huggingface import HuggingFaceEmbeddings

        model_kwargs = {"device": "cpu", "trust_remote_code": False}
        if self.revision:
            model_kwargs["revision"] = self.revision
        return HuggingFaceEmbeddings(
            model_name=self.model,
            model_kwargs=model_kwargs,
            encode_kwargs={"normalize_embeddings": True},
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        try:
            return self.backend.embed_documents(texts)
        except Exception as error:
            raise EmbeddingError(
                "Local embeddings failed. Check the model name, disk space, and Hugging Face "
                "connectivity for the first download. Then retry."
            ) from error

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]
