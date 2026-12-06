"""Exercise the dashboard's widgets using real PDF/Chroma storage and a scripted provider."""

from streamlit.testing.v1 import AppTest

from config.settings import ROOT
from conftest import TestEmbeddings, pdf_bytes


def by_label(elements, label):
    return next(element for element in elements if element.label == label)


def test_upload_ask_quiz_rerun_and_reset(tmp_path, monkeypatch, provider):
    mock = provider(
        '{"status":"answered","claims":[{"text":"The client sends SYN.","evidence_ids":["E1"]}]}',
        '{"items":[{"question":"Which message starts setup?","options":["SYN","ACK","FIN","RST"],'
        '"correct_index":0,"explanation":"SYN starts setup.","evidence_ids":["E1"]}]}',
    )
    monkeypatch.setenv("COURSEMATE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("COURSEMATE_API_KEY", "test-only-placeholder")
    monkeypatch.setattr("src.document_manager.LocalEmbeddings", lambda *args: TestEmbeddings())
    monkeypatch.setattr("src.llm_client.OpenAIProvider", lambda settings: mock)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception and not app.error

    app.file_uploader[0].upload(
        "networks.pdf", pdf_bytes("A TCP connection starts with a SYN from the client."), "application/pdf",
    ).run()
    by_label(app.button, "Process selected PDFs").click().run()
    assert not app.exception and not app.error
    assert app.dataframe[0].value.iloc[0]["Pages"] == 1

    by_label(app.text_area, "Question").set_value("How does TCP start?")
    by_label(app.button, "Search course material").click().run()
    assert not app.exception and not app.error
    assert any("networks.pdf, p. 1 [E1]" in text.value for text in app.text)
    assert len(mock.calls) == 1

    app.number_input(key="count-quiz").set_value(1)
    by_label(app.tabs[2].button, "Generate").click().run()
    assert not app.exception and not app.error
    by_label(app.radio, "Answer for question 1").set_value(0)
    by_label(app.button, "Submit answers").click().run()
    assert any(message.value == "Score: 1/1" for message in app.success)
    app.run()
    assert not app.exception and not app.error and len(mock.calls) == 2

    by_label(app.button, "Clear chat").click().run()
    assert not app.chat_message
    assert by_label(app.button, "Reset library").disabled
    by_label(app.checkbox, "I confirm removal of all uploaded PDFs and their index").check().run()
    by_label(app.button, "Reset library").click().run()
    assert not app.exception and not app.error and not app.dataframe
