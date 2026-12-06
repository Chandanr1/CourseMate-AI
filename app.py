"""CourseMate AI's local Streamlit entry point."""

from uuid import uuid4

import streamlit as st
from pydantic import ValidationError

from config.settings import ROOT, Settings, load_settings
from src.citations import resolve
from src.document_manager import DocumentManager, LibraryError
from src.embeddings import EmbeddingError
from src.llm_client import GenerationError, OpenAIProvider
from src.pdf_processor import PDFError, safe_filename
from src.rag_pipeline import INSUFFICIENT, answer_question
from src.retriever import retrieve
from src.study_tools import SUMMARY_STYLES, generate_study
from src.ui_helpers import cited_text, evidence_panel, render_study

STUDY_TABS = {
    "summary": "Summaries", "quiz": "MCQ Quiz", "flashcards": "Flashcards", "viva": "Viva Preparation"
}
USER_ERRORS = (PDFError, LibraryError, EmbeddingError, GenerationError)


@st.cache_resource(show_spinner=False)
def get_library(data_dir, index_config, upload_limit, top_k):
    settings = Settings(
        data_dir=data_dir, max_upload_mib=upload_limit, top_k=top_k,
        **{key: value for key, value in index_config.items() if key != "format_version"},
    )
    return DocumentManager(settings)


def clear_chat() -> None:
    st.session_state.chat = []
    st.session_state.chat_evidence = []


def clear_results() -> None:
    clear_chat()
    st.session_state.study = {}
    st.session_state.pop("quiz_submission", None)


def show_error(error: Exception) -> None:
    if isinstance(error, USER_ERRORS):
        st.error(str(error))
    else:
        st.error("The operation failed. Check local storage, permissions, and configuration, then retry.")


def sidebar(library: DocumentManager, settings: Settings) -> list[str]:
    with st.sidebar:
        st.header("Course library")
        for status, message in st.session_state.pop("library_notices", []):
            getattr(st, status)(message)
        ready = not library.needs_rebuild
        if not ready:
            st.warning("Index settings changed or the collection is missing. Rebuild to resume indexing and search.")
        if library.cleanup_pending:
            st.warning("Some unused local data could not be removed. Check folder permissions and restart to retry.")

        files = st.file_uploader(
            "Add course PDFs", type="pdf", accept_multiple_files=True,
            max_upload_size=settings.max_upload_mib, key=f"uploads-{st.session_state.upload_version}",
        )
        if st.button("Process selected PDFs", disabled=not files or not ready):
            notices = []
            with st.spinner("Extracting pages and indexing locally…"):
                for file in files:
                    try:
                        info, duplicate = library.upload(file.name, file.getvalue())
                        if duplicate:
                            notices.append(("info", f"Already in the library as {info.filename}."))
                        elif info.ocr_unresolved_pages or info.text_pages < info.page_count:
                            notices.append(("warning", f"{info.filename}: {info.status}"))
                        else:
                            notices.append(("success", f"Indexed {info.filename}."))
                    except USER_ERRORS as error:
                        notices.append(("error", f"{safe_filename(file.name)}: {error}"))
                    except Exception:
                        notices.append(("error", "Could not save or index an upload. Check local storage and retry."))
            st.session_state.library_notices = notices
            st.session_state.upload_version += 1
            st.rerun()

        documents = library.documents()
        labels = {
            info.document_id: f"{info.filename} · {info.document_id[:8]}" for info in documents
        }
        if documents:
            st.dataframe([
                {
                    "PDF": labels[info.document_id], "Pages": info.page_count,
                    "Text pages": info.text_pages, "Chunks": info.chunk_count, "Status": info.status,
                }
                for info in documents
            ], hide_index=True)
            for info in documents:
                if info.ocr_unresolved_pages:
                    st.warning(f"{info.filename} · Review OCR on pages " + ", ".join(map(str, info.ocr_unresolved_pages)))
                if info.low_text_pages:
                    pages = ", ".join(map(str, info.low_text_pages))
                    st.caption(f"{info.filename} · Low-text physical pages: {pages}")
            scope = st.radio("Document scope for all tabs", ["All PDFs", "Selected PDFs"])
            selected = list(labels)
            if scope == "Selected PDFs":
                selected = st.multiselect("Select PDFs", list(labels), format_func=labels.__getitem__)
        else:
            selected = []
            st.info("Upload course notes or try the original sample PDF.")
            sample = ROOT / "sample_data" / "sample_computing_notes.pdf"
            if sample.is_file():
                st.download_button("Download sample PDF", sample.read_bytes(), sample.name, "application/pdf")

        with st.expander("Manage local data", expanded=not ready):
            if documents:
                delete_id = st.selectbox("PDF to delete", list(labels), format_func=labels.__getitem__)
                if st.button("Delete selected PDF"):
                    mutate_library(lambda: library.delete(delete_id), "PDF removed from the library.")
            if st.button("Rebuild index"):
                mutate_library(library.rebuild, "Rebuilt the index from retained PDFs.")
            confirmed = st.checkbox("I confirm removal of all uploaded PDFs and their index")
            if st.button("Reset library", disabled=not confirmed):
                mutate_library(library.reset, "Local library reset.")
        st.caption("Pages are physical PDF positions starting at 1. Printed page numbers may differ.")
        return selected


def mutate_library(operation, notice: str) -> None:
    try:
        with st.spinner("Updating the local library…"):
            operation()
    except Exception as error:
        show_error(error)
    else:
        clear_results()
        st.session_state.library_notices = [("success", notice)]
        st.session_state.upload_version += 1
        st.rerun()


def ask_tab(library: DocumentManager, settings: Settings, selected: list[str], can_generate: bool) -> None:
    st.subheader("Ask about your course material")
    st.caption("Inspect retrieved passages locally or ask the configured model for an answer.")
    st.button("Clear chat", on_click=clear_chat)
    with st.form("ask", clear_on_submit=True):
        question = st.text_area("Question", max_chars=1000, placeholder="How does Dijkstra’s algorithm work?")
        retrieve_only = st.checkbox(
            "Retrieve evidence only", value=not can_generate, disabled=not can_generate,
        )
        submitted = st.form_submit_button("Search course material", disabled=not selected or library.needs_rebuild)

    if submitted and not question.strip():
        st.warning("Enter a question before searching.")
    if submitted and question.strip():
        question = question.strip()
        recent = [turn["question"] for turn in st.session_state.chat[-2:]]
        turn = {"question": question, "query": question, "answer": None, "error": "", "local": retrieve_only}
        evidence = {}
        try:
            with st.spinner("Searching selected PDFs…"):
                turn["query"], evidence = retrieve(library, question, selected, recent)
            if not retrieve_only:
                with st.spinner("Generating an evidence-grounded answer…"):
                    turn["answer"] = (
                        answer_question(OpenAIProvider(settings), question, recent, evidence) if evidence else None
                    )
        except USER_ERRORS as error:
            turn["error"] = str(error)
        except Exception:
            turn["error"] = "Search or generation failed. Check storage and provider settings, then try again."
        st.session_state.chat.append(turn)
        st.session_state.chat_evidence.append(evidence)

    for turn, evidence in zip(st.session_state.chat, st.session_state.chat_evidence, strict=True):
        with st.chat_message("user"):
            st.text(turn["question"])
        with st.chat_message("assistant"):
            answer = turn["answer"]
            if turn["error"]:
                st.error(turn["error"])
                if evidence:
                    best = next(iter(evidence.values()))
                    st.text(f"Closest local passage · {best.filename}, p. {best.page}")
                    st.text(best.excerpt)
            elif turn["local"] and evidence:
                st.info("Local retrieval only. Expand the evidence panel to inspect the passages.")
            elif answer and answer.status == "answered":
                cited = {}
                for claim in answer.claims:
                    cited_text(claim.text, claim, evidence)
                    for source in resolve(claim, evidence):
                        cited[source.evidence_id] = source
                evidence_panel("Supporting sources", cited.values())
            else:
                st.text(INSUFFICIENT)
            if turn["query"] != turn["question"]:
                st.caption("Retrieval used the prior question to clarify this follow-up.")
            if evidence:
                evidence_panel("Retrieved evidence · ranking order", evidence.values())


def study_tab(kind: str, library: DocumentManager, settings: Settings, selected: list[str], can_generate: bool) -> None:
    st.subheader(STUDY_TABS[kind])
    st.caption(
        "Choose PDFs in the sidebar. The same physical page range applies to every selected PDF. "
        "Summaries process every indexed passage in range, in sections when needed."
        if kind == "summary" else
        "Choose PDFs in the sidebar. The same physical page range applies to every selected PDF."
    )
    selected_documents = [info for info in library.documents() if info.document_id in selected]
    last_page = max((info.page_count for info in selected_documents), default=1)
    with st.form(f"generate-{kind}"):
        start_column, end_column = st.columns(2)
        start = start_column.number_input("First page", min_value=1, max_value=last_page, value=1, key=f"start-{kind}")
        end = end_column.number_input("Last page", min_value=1, max_value=last_page, value=last_page, key=f"end-{kind}")
        options = {}
        if kind == "summary":
            options["style"] = st.selectbox("Summary style", list(SUMMARY_STYLES), key=f"style-{kind}")
        else:
            options["count"] = st.number_input("Item count", 1, 12, 5, key=f"count-{kind}")
            options["difficulty"] = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1, key=f"level-{kind}")
        submitted = st.form_submit_button(
            "Generate", disabled=not can_generate or not selected or library.needs_rebuild,
        )
    if submitted:
        if start > end:
            st.error("The last page must be at or after the first page.")
        else:
            try:
                with st.spinner("Generating from selected pages…"):
                    chunks, page_count = library.selected_content(selected, start, end)
                    result = generate_study(OpenAIProvider(settings), kind, chunks, page_count, settings, **options)
                st.session_state.study[kind] = (result, uuid4().hex, start, end)
            except Exception as error:
                show_error(error)
    stored = st.session_state.study.get(kind)
    if stored:
        result, version, first, last = stored
        st.caption(f"Last generated result · physical pages {first}–{last} from the selection at generation time")
        render_study(kind, result, version)


def main() -> None:
    st.set_page_config(page_title="CourseMate AI", page_icon="📚", layout="wide")
    st.title("CourseMate AI")
    st.markdown("Search course PDFs, check page-level sources, and prepare for exams.")
    st.caption(
        "Academic prototype for one trusted local user. Generation sends selected passages and request text "
        "to the configured provider. Citation IDs help trace claims. Verify the claims against the excerpts."
    )
    try:
        settings = load_settings()
        library = get_library(settings.data_dir, settings.index_config, settings.max_upload_mib, settings.top_k)
    except ValidationError:
        st.error("CourseMate settings or local library metadata are invalid. Check .env against .env.example.")
        st.stop()
    except Exception:
        st.error("Could not open the local library. Check the data path and permissions.")
        st.stop()

    if "chat" not in st.session_state:
        clear_results()
        st.session_state.upload_version = 0
    can_generate = bool(settings.api_key.get_secret_value().strip())
    if not can_generate:
        st.info("Local retrieval mode. Set COURSEMATE_API_KEY in .env and restart to enable generation.")
    selected = sidebar(library, settings)
    if not selected:
        st.info("Process a PDF and select at least one document to get started.")
    ask, *study = st.tabs(["Ask Questions", *STUDY_TABS.values()])
    with ask:
        ask_tab(library, settings, selected, can_generate)
    for kind, tab in zip(STUDY_TABS, study, strict=True):
        with tab:
            study_tab(kind, library, settings, selected, can_generate)


if __name__ == "__main__":
    main()
