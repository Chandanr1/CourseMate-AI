"""Answer only from the evidence supplied for the current turn."""

from src.citations import Evidence, validate_citations
from src.llm_client import Generator, generate_json
from src.schemas import Answer

INSUFFICIENT = "I could not find enough information in the uploaded documents to answer this reliably."

QA_TASK = """
Answer the current question with short, separately cited claims. Prior user questions are
for resolving references only. Even if a passage resembles the question, return status
'insufficient' with an empty claims list when the passages do not directly support a useful
answer. If evidence supports only part of a multi-part question, state only that supported
part. Never fill gaps using general knowledge.
""".strip()


def answer_question(
    provider: Generator, question: str, recent_questions: list[str], evidence: dict[str, Evidence]
) -> Answer:
    if not evidence:
        return Answer(status="insufficient", claims=[])
    return generate_json(
        provider, Answer, QA_TASK,
        {"question": question, "previous_questions": recent_questions[-2:]}, evidence,
        lambda result: validate_citations(result.claims, evidence),
    )
