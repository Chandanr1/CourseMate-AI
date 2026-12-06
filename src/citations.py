"""Bind model-visible evidence IDs to authoritative local metadata."""

from dataclasses import asdict, dataclass

from langchain_core.documents import Document

from src.schemas import Cited


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    filename: str
    page: int
    chunk_id: str
    excerpt: str


def make_evidence(chunks: list[Document]) -> dict[str, Evidence]:
    evidence = {}
    for index, chunk in enumerate(chunks, start=1):
        key = f"E{index}"
        evidence[key] = Evidence(
            key, chunk.metadata["filename"], chunk.metadata["page"],
            chunk.metadata["chunk_id"], chunk.page_content,
        )
    return evidence


def validate_citations(items: list[Cited], evidence: dict[str, Evidence]) -> None:
    if any(key not in evidence for item in items for key in item.evidence_ids):
        raise ValueError("A citation refers to an evidence ID outside the supplied passages.")


def resolve(item: Cited, evidence: dict[str, Evidence]) -> list[Evidence]:
    validate_citations([item], evidence)
    return [evidence[key] for key in dict.fromkeys(item.evidence_ids)]


def source_label(source: Evidence) -> str:
    return f"{source.filename}, p. {source.page} [{source.evidence_id}]"


def export_sources(evidence: dict[str, Evidence]) -> dict:
    return {key: asdict(source) for key, source in evidence.items()}
