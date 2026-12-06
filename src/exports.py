"""Readable study downloads with local evidence metadata."""

import csv
import io
import json
from dataclasses import asdict

from src.citations import export_sources, resolve, source_label
from src.study_tools import StudyResult


def study_json(result: StudyResult) -> str:
    used = {key for item in result.items for key in item.evidence_ids}
    return json.dumps({
        "coverage": asdict(result.coverage),
        "note": result.note,
        "batch_item_counts": result.batch_sizes,
        "items": [item.model_dump() for item in result.items],
        "sources": export_sources({key: result.evidence[key] for key in result.evidence if key in used}),
    }, indent=2, ensure_ascii=False)


def safe_cell(text: str) -> str:
    if text.startswith(("\t", "\r", "\n")) or text.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + text
    return text


def flashcards_csv(result: StudyResult) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL)
    writer.writerow(["Front", "Back", "Sources"])
    for card in result.items:
        values = [card.front, card.back, " | ".join(
            source_label(source) for source in resolve(card, result.evidence)
        )]
        writer.writerow([safe_cell(value) for value in values])
    return buffer.getvalue()
