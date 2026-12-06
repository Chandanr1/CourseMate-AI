from src.retriever import retrieve, retrieval_query
from conftest import pdf_bytes


def test_expected_page_and_subset_filter(library):
    notes, _ = library.upload("computing.pdf", pdf_bytes(
        "Dijkstra finds shortest paths in nonnegative graphs.",
        "TCP starts a connection with SYN, SYN-ACK and ACK.",
    ))
    other, _ = library.upload("database.pdf", pdf_bytes("A database index supports range queries."))
    _, found = retrieve(library, "TCP SYN", [notes.document_id, other.document_id], [])
    assert (found["E1"].filename, found["E1"].page) == ("computing.pdf", 2)
    assert "SYN-ACK" in found["E1"].excerpt
    _, restricted = retrieve(library, "TCP SYN", [other.document_id], [])
    assert {source.filename for source in restricted.values()} == {"database.pdf"}
    assert retrieve(library, "TCP SYN", [], [])[1] == {}
    selected, pages = library.selected_content([notes.document_id], 2, 2)
    assert pages == 1 and {chunk.metadata["page"] for chunk in selected} == {2}


def test_followup_uses_previous_user_question():
    previous = ["How does Dijkstra find shortest paths?"]
    assert previous[0] in retrieval_query("Why does it need nonnegative weights?", previous)
    assert retrieval_query("What is a TCP handshake?", previous) == "What is a TCP handshake?"
