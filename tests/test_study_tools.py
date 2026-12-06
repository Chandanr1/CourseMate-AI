import csv
import io
import json

import pytest
from pydantic import ValidationError

from config.settings import Settings
from src.exports import flashcards_csv, safe_cell, study_json
from src.llm_client import GenerationError
from src.schemas import QuizItem
from src.study_tools import generate_study


def quiz_item():
    return {
        "question": "Which message initiates a TCP connection?",
        "options": ["SYN", "ACK", "FIN", "RST"],
        "correct_index": 0, "explanation": "The client sends SYN first.", "evidence_ids": ["E1"],
    }


@pytest.mark.parametrize("changes", [
    {"correct_index": 4}, {"correct_index": "0"}, {"options": ["SYN"]},
    {"options": ["SYN", "ACK", "Ack!", "RST"]}, {"evidence_ids": []}, {"extra": "bad"},
])
def test_quiz_schema_rejects_invalid_output(changes):
    with pytest.raises(ValidationError):
        QuizItem.model_validate({**quiz_item(), **changes})


def test_quiz_repairs_and_returns_fewer_distinct_questions(provider, chunk):
    item = quiz_item()
    mock = provider("bad json", json.dumps({"items": [item, item]}))
    result = generate_study(mock, "quiz", [chunk("The TCP client sends SYN.")], 1, Settings(), count=3)
    assert len(mock.calls) == 2
    assert len(result.items) == 1 and "1 of 3" in result.note
    exported = json.loads(study_json(result))
    assert exported["sources"]["E1"]["excerpt"] == "The TCP client sends SYN."


def test_full_summary_visits_every_batch_and_checks_batch_citations(provider, chunk):
    chunks = [chunk("alpha " * 500, 1), chunk("beta " * 600, 2)]
    first = '{"points":[{"text":"Alpha","evidence_ids":["E1"]}]}'
    second = '{"points":[{"text":"Beta","evidence_ids":["E2"]}]}'
    mock = provider(first, first, second)
    result = generate_study(mock, "summary", chunks, 3, Settings(batch_chars=4000))
    assert [item.text for item in result.items] == ["Alpha", "Beta"]
    assert result.batch_sizes == [1, 1]
    assert result.coverage.selected_pages == 3
    assert result.coverage.processed_chunks == result.coverage.selected_chunks == 2
    assert [entry["id"] for entry in json.loads(mock.calls[1][1])["passages"]] == ["E2"]


def test_summary_batch_limit_fails_before_any_calls(provider, chunk):
    mock = provider()
    with pytest.raises(GenerationError, match="No calls were made"):
        generate_study(
            mock, "summary", [chunk("a" * 3000), chunk("b" * 3000, 2)], 2,
            Settings(batch_chars=4000, max_study_batches=1),
        )
    assert not mock.calls


def test_flashcard_csv_neutralizes_formulas(provider, chunk):
    mock = provider('{"items":[{"front":"=1+1","back":"@SUM(1,2)","evidence_ids":["E1"]}]}')
    result = generate_study(mock, "flashcards", [chunk("Text")], 1, Settings())
    rows = list(csv.reader(io.StringIO(flashcards_csv(result))))
    assert rows[1][:2] == ["'=1+1", "'@SUM(1,2)"]
    assert safe_cell("  +2+2") == "'  +2+2"
    assert safe_cell("\rhello") == "'\rhello"


def test_viva_generation(provider, chunk):
    mock = provider('{"items":[{"question":"What does SYN do?","answer":"It starts setup.","evidence_ids":["E1"]}]}')
    result = generate_study(mock, "viva", [chunk("SYN starts TCP setup.")], 1, Settings(), count=1)
    assert result.items[0].answer == "It starts setup."
    assert not result.note
