from src.pdf_processor import Page
from src.text_chunker import chunk_pages


def test_stable_chunks_overlap_without_crossing_pages():
    pages = [Page(1, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"), Page(2, "123456789")]
    chunks = chunk_pages(pages, "doc", "notes.pdf", 10, 3)
    assert [chunk.page_content for chunk in chunks] == [
        "ABCDEFGHIJ", "HIJKLMNOPQ", "OPQRSTUVWX", "VWXYZ", "123456789"
    ]
    assert [chunk.metadata["page"] for chunk in chunks] == [1, 1, 1, 1, 2]
    assert chunks[1].metadata["offset"] == 7
    assert chunks == chunk_pages(pages, "doc", "notes.pdf", 10, 3)
    assert len({chunk.id for chunk in chunks}) == 5


def test_every_word_survives_chunking():
    text = "trees retain ordered keys and support range queries with a balanced index"
    chunks = chunk_pages([Page(1, text)], "doc", "notes.pdf", 20, 3)
    assert all(chunk.page_content in text for chunk in chunks)
    for offset, character in enumerate(text):
        if not character.isspace():
            assert any(
                chunk.metadata["offset"] <= offset < chunk.metadata["offset"] + 20
                and offset in range(
                    text.index(chunk.page_content, chunk.metadata["offset"]),
                    text.index(chunk.page_content, chunk.metadata["offset"]) + len(chunk.page_content),
                )
                for chunk in chunks
            )
