"""Build a local retrieval query from the current and recent user questions."""

import re

from src.citations import Evidence, make_evidence
from src.document_manager import DocumentManager

FOLLOW_UP = re.compile(
    r"\b(it|its|they|their|that|those|these|this|former|latter|above|them)\b"
    r"|^\s*(and\b|(why|how|when|where)\??$|how so\b|what about\b|give (an |another )?example\b)",
    re.IGNORECASE,
)


def retrieval_query(question: str, recent_questions: list[str]) -> str:
    if recent_questions and FOLLOW_UP.search(question):
        prior_questions = "\n".join(text[:400] for text in recent_questions[-2:])
        return f"{question}\nRecent questions:\n{prior_questions}"
    return question


def retrieve(
    library: DocumentManager, question: str, document_ids: list[str], recent_questions: list[str],
) -> tuple[str, dict[str, Evidence]]:
    query = retrieval_query(question, recent_questions)
    return query, make_evidence(library.search(query, document_ids))
