"""Generate cited study material from explicit document and page selections."""

import json
from dataclasses import dataclass
from typing import Literal

from langchain_core.documents import Document

from config.settings import Settings
from src.citations import Evidence, make_evidence, validate_citations
from src.llm_client import GenerationError, Generator, generate_json
from src.schemas import Cited, Flashcards, Quiz, Summary, Viva, normalize

StudyKind = Literal["summary", "quiz", "flashcards", "viva"]
PRACTICE = {
    "quiz": (Quiz, "Create multiple-choice questions with four distinct options, one intended "
                   "correct option, its zero-based index, and a brief explanation."),
    "flashcards": (Flashcards, "Create flashcards with a short question or term on the front "
                               "and a concise answer on the back."),
    "viva": (Viva, "Create oral-exam questions with concise suggested answers."),
}
SUMMARY_STYLES = {
    "Short": "one concise overview point",
    "Detailed": "several clearly organized points with relevant definitions and relationships",
    "Revision bullets": "short standalone points suitable for exam revision",
}


@dataclass(frozen=True)
class Coverage:
    selected_pages: int
    pages_with_text: int
    processed_pages: int
    selected_chunks: int
    processed_chunks: int
    processed_batches: int

    def describe(self) -> str:
        return (
            f"Processed {self.processed_chunks}/{self.selected_chunks} chunks from "
            f"{self.processed_pages}/{self.pages_with_text} text-bearing pages across "
            f"{self.processed_batches} batches. The selection spans {self.selected_pages} "
            "physical pages. Text-bearing pages can still have gaps in extraction."
        )


@dataclass
class StudyResult:
    items: list[Cited]
    evidence: dict[str, Evidence]
    coverage: Coverage
    batch_sizes: list[int]
    note: str = ""


def make_batches(chunks: list[Document], budget: int) -> list[list[Document]]:
    batches = []
    batch = []
    used = 0
    for chunk in chunks:
        cost = len(json.dumps(chunk.page_content, ensure_ascii=False)) + 48
        if cost > budget:
            raise GenerationError("An excerpt exceeds the study batch limit. Increase COURSEMATE_BATCH_CHARS.")
        if batch and used + cost > budget:
            batches.append(batch)
            batch = []
            used = 0
        batch.append(chunk)
        used += cost
    if batch:
        batches.append(batch)
    return batches


def page_keys(chunks: list[Document]) -> set[tuple[str, int]]:
    return {(chunk.metadata["document_id"], chunk.metadata["page"]) for chunk in chunks}


def generate_study(
    provider: Generator, kind: StudyKind, chunks: list[Document], selected_pages: int,
    settings: Settings, *, style: str = "Short", count: int = 5, difficulty: str = "Medium",
) -> StudyResult:
    if not chunks:
        raise GenerationError("There is no extracted text in this selection. Try a different page range or an OCR copy.")
    if kind != "summary" and (not 1 <= count <= 12 or difficulty not in {"Easy", "Medium", "Hard"}):
        raise ValueError("Choose 1–12 items and an available difficulty.")
    if kind == "summary" and style not in SUMMARY_STYLES:
        raise ValueError("Choose an available summary style.")
    batches = make_batches(chunks, settings.batch_chars)
    if len(batches) > settings.max_study_batches:
        raise GenerationError(
            f"This selection requires {len(batches)} batches and the configured limit is "
            f"{settings.max_study_batches}. Narrow the selection or raise the limit. No calls were made."
        )

    evidence = make_evidence(chunks)
    entries = list(evidence.items())
    items: list[Cited] = []
    processed = 0
    batch_sizes = []
    seen = set()
    for batch in batches:
        batch_evidence = dict(entries[processed:processed + len(batch)])
        processed += len(batch)
        if kind == "summary":
            response = generate_json(
                provider, Summary,
                f"Summarize this batch using {SUMMARY_STYLES[style]}. Consider every passage "
                "and consolidate overlapping material. Add source IDs to each point.",
                {}, batch_evidence, lambda result: validate_citations(result.points, batch_evidence),
            )
            items.extend(response.points)
            batch_sizes.append(len(response.points))
        else:
            schema, task = PRACTICE[kind]
            remaining = count - len(items)

            def validate(result):
                validate_citations(result.items, batch_evidence)
                if len(result.items) > remaining:
                    raise ValueError("The response exceeds the requested item count.")

            response = generate_json(
                provider, schema,
                task + " Use only the supplied passages. Honor the requested difficulty and maximum "
                "count. Skip trivial variants or questions without direct support. Return fewer "
                "items or an empty list if evidence is insufficient.",
                {"max_items": remaining, "difficulty": difficulty}, batch_evidence, validate,
            )
            accepted = 0
            for item in response.items:
                key = normalize(item.front if kind == "flashcards" else item.question)
                if key and key not in seen:
                    seen.add(key)
                    items.append(item)
                    accepted += 1
            batch_sizes.append(accepted)
            if len(items) == count:
                break

    coverage = Coverage(
        selected_pages, len(page_keys(chunks)), len(page_keys(chunks[:processed])),
        len(chunks), processed, len(batch_sizes),
    )
    note = ""
    if kind != "summary" and len(items) < count:
        note = f"Produced {len(items)} of {count} requested items. The material yielded fewer distinct, cited items."
    return StudyResult(items, dict(entries[:processed]), coverage, batch_sizes, note)
