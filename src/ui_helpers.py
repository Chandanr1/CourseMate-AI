"""Render evidence and study results without interpreting model text as Markdown."""

from collections.abc import Iterable

import streamlit as st

from src.citations import Evidence, resolve, source_label
from src.exports import flashcards_csv, study_json
from src.schemas import Cited
from src.study_tools import StudyResult


def evidence_panel(title: str, sources: Iterable[Evidence]) -> None:
    with st.expander(title):
        for source in sources:
            st.text(source_label(source))
            st.text(source.excerpt)
            st.divider()


def cited_text(text: str, item: Cited, evidence: dict[str, Evidence]) -> None:
    references = " · ".join(source_label(source) for source in resolve(item, evidence))
    st.text(f"{text}  ({references})")


def render_quiz(result: StudyResult, version: str) -> None:
    letters = "ABCD"
    with st.form(f"quiz-{version}"):
        selected = []
        for index, item in enumerate(result.items, start=1):
            st.text(f"{index}. {item.question}")
            selected.append(st.radio(
                f"Answer for question {index}", list(range(4)), index=None,
                key=f"{version}-{index}",
                format_func=lambda option, item=item: f"{letters[option]}. {item.options[option]}",
                label_visibility="collapsed",
            ))
        if st.form_submit_button("Submit answers"):
            st.session_state.quiz_submission = (version, selected)

    submission = st.session_state.get("quiz_submission")
    if submission and submission[0] == version:
        answers = submission[1]
        score = sum(choice == item.correct_index for choice, item in zip(answers, result.items, strict=True))
        st.success(f"Score: {score}/{len(result.items)}")
        for index, (choice, item) in enumerate(zip(answers, result.items, strict=True), start=1):
            selected_label = letters[choice] if choice is not None else "Unanswered"
            st.text(f"{index}. Your answer: {selected_label} · Correct: {letters[item.correct_index]}")
            cited_text(item.explanation, item, result.evidence)


def render_study(kind: str, result: StudyResult, version: str) -> None:
    st.caption(result.coverage.describe())
    if result.note:
        st.info(result.note)
    if not result.items:
        return
    if kind == "summary":
        offset = 0
        for index, size in enumerate(result.batch_sizes, start=1):
            if len(result.batch_sizes) > 1:
                st.markdown(f"**Section {index} of {len(result.batch_sizes)}**")
            for item in result.items[offset:offset + size]:
                cited_text(f"• {item.text}", item, result.evidence)
            offset += size
    elif kind == "quiz":
        render_quiz(result, version)
    else:
        for index, item in enumerate(result.items, start=1):
            if kind == "flashcards":
                st.text(f"{index}. {item.front}")
                with st.expander(f"Reveal card {index}"):
                    cited_text(item.back, item, result.evidence)
            else:
                st.text(f"{index}. {item.question}")
                cited_text(item.answer, item, result.evidence)

    submitted = st.session_state.get("quiz_submission", (None,))[0] == version
    if kind != "quiz" or submitted:
        used = {key for item in result.items for key in item.evidence_ids}
        evidence_panel("Supporting source excerpts", (
            source for key, source in result.evidence.items() if key in used
        ))
        st.download_button(
            "Download JSON", study_json(result), f"coursemate-{kind}.json",
            "application/json", key=f"download-{kind}", on_click="ignore",
        )
        if kind == "flashcards":
            st.download_button(
                "Download CSV", flashcards_csv(result), "coursemate-flashcards.csv",
                "text/csv", on_click="ignore",
            )
