"""Environment settings and the persistent index compatibility signature."""

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr, model_validator

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_EMBEDDING_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"


class Settings(BaseModel):
    data_dir: Path = ROOT / "data"
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    embedding_revision: str = ""
    max_upload_mib: int = Field(25, ge=1, le=200)
    chunk_size: int = Field(700, ge=100, le=2000)
    chunk_overlap: int = Field(100, ge=0)
    top_k: int = Field(6, ge=1, le=20)
    batch_chars: int = Field(9000, ge=4000, le=30000)
    max_study_batches: int = Field(40, ge=1, le=200)
    max_output_tokens: int = Field(2400, ge=500, le=12000)
    timeout_seconds: float = Field(45, gt=0, le=300)
    llm_model: str = "gpt-4.1-mini"
    api_base: str = ""
    api_key: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def check_overlap(self):
        if 2 * self.chunk_overlap >= self.chunk_size:
            raise ValueError("Chunk overlap must be less than half of chunk size.")
        return self

    @property
    def resolved_embedding_revision(self) -> str:
        if not self.embedding_revision and self.embedding_model == DEFAULT_EMBEDDING_MODEL:
            return DEFAULT_EMBEDDING_REVISION
        return self.embedding_revision

    @property
    def index_config(self) -> dict:
        return {
            "format_version": 1,
            "embedding_model": self.embedding_model,
            "embedding_revision": self.resolved_embedding_revision,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
        }


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    values = {
        name: os.environ[f"COURSEMATE_{name.upper()}"]
        for name in Settings.model_fields
        if f"COURSEMATE_{name.upper()}" in os.environ
    }
    if "api_key" not in values:
        values["api_key"] = os.environ.get("OPENAI_API_KEY", "")
    if "data_dir" in values:
        values["data_dir"] = (ROOT / values["data_dir"]).resolve()
    return Settings(**values)
