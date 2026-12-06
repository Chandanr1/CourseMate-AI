"""Verify Streamlit and real local retrieval without a generation API key."""

import argparse
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

from config.settings import ROOT, load_settings
from src.document_manager import DocumentManager
from src.retriever import retrieve


def check_index() -> None:
    sample = ROOT / "sample_data" / "sample_computing_notes.pdf"
    settings = load_settings()
    library = DocumentManager(settings)
    info, duplicate = library.upload(sample.name, sample.read_bytes())
    assert not duplicate and info.page_count == 3 and info.chunk_count >= 3
    _, evidence = retrieve(library, "Which messages establish a TCP connection?", [info.document_id], [])
    assert evidence["E1"].page == 2 and "SYN-ACK" in evidence["E1"].excerpt
    assert DocumentManager(settings).documents() == [info]
    assert library.upload("renamed.pdf", sample.read_bytes())[1]
    library.delete(info.document_id)
    assert not library.documents()
    assert library.vectors.client.get_collection(library.state.collection).count() == 0
    print("Real embeddings and Chroma smoke passed. Top TCP evidence is on physical page 2.")


def check_ui() -> None:
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception and not app.error
    assert app.title[0].value == "CourseMate AI"
    assert [tab.label for tab in app.tabs] == [
        "Ask Questions", "Summaries", "MCQ Quiz", "Flashcards", "Viva Preparation",
    ]
    print("Streamlit startup and all five tabs passed in local retrieval mode.")


def isolated_check(function_name: str) -> None:
    # On Windows, Chroma can hold SQLite files open until the worker exits.
    with TemporaryDirectory(prefix="coursemate-smoke-") as folder:
        subprocess.run(
            [sys.executable, "-c", f"from scripts.smoke_test import {function_name}; {function_name}()"],
            cwd=ROOT, check=True,
            env={**os.environ, "COURSEMATE_DATA_DIR": folder, "COURSEMATE_API_KEY": ""},
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ui-only", action="store_true", help="Check Streamlit without downloading a model.")
    args = parser.parse_args()
    isolated_check("check_ui")
    if not args.ui_only:
        isolated_check("check_index")
