# Explain CourseMate in a project evaluation

## Concepts in plain language

**Retrieval-augmented generation (RAG)** combines search with text generation. CourseMate retrieves a few likely relevant parts of the uploaded material and gives them to the model alongside the question. The model can use material it never saw during training.

**Embeddings** are numerical vectors that capture patterns in text. Similar meanings often produce nearby vectors, even when the words differ. CourseMate embeds each excerpt once and embeds each new search query. **Vector search** uses cosine similarity to rank the stored vectors by their direction relative to the query. Results are candidates for evidence.

**Chunk size** determines how many characters can go into each excerpt. Larger chunks include more context but can dilute the main topic or exceed the embedding model's input window. **Overlap** repeats a small part of the previous chunk so a definition near a split remains discoverable. CourseMate keeps chunks within a physical page and gives each chunk a stable ID.

**Retrieval** selects candidate passages. **Generation** uses those passages to write an answer. You can perform retrieval without an API key. For follow-ups, prior user questions help the search identify the topic. Previous generated answers are never retrieved as evidence.

**Citation construction** starts with local IDs such as E1 and E2. The LLM returns IDs next to claims. CourseMate checks the IDs and looks up their filename, physical page number, and exact excerpt. The app rejects an unknown ID even if the rest of the answer looks plausible.

**Why answers can still be wrong.** Extraction can miss diagrams or scanned text. Search can select the wrong passage. A model can misunderstand the passage or cite a real ID that fails to support the claim. Open the source panel and compare the claim with the text.

**RAG and fine-tuning.** RAG changes the information provided with each request and works with newly added documents after indexing. Fine-tuning changes model weights through training and is commonly used to adapt behavior or style. CourseMate adds course material through indexing while retaining the same provider model.

## Why these technologies

| Technology | Role |
| --- | --- |
| Python | Keeps the data pipeline and interface logic in one readable language. |
| Streamlit | Provides forms, tabs, expanders, downloads, and session state with a Python UI. |
| PyMuPDF | Extracts text page by page and exposes PDF validation and encryption information. |
| Sentence Transformers | Runs embedding inference locally on CPU after a model download. |
| Chroma | Persists vectors and excerpts and supports metadata-filtered search. |
| LangChain | Supplies document and embedding interfaces, Chroma integration, and a chat-provider wrapper. |
| Pydantic | Enforces output shape and constraints before showing generated results. |
| Pytest | Exercises predictable test cases using real local PDF and Chroma operations and controlled model responses. |

## Limitations and future work

OCR could make scanned pages searchable. Better layout extraction could preserve columns, equations, and tables. Keyword-plus-vector search and reranking could improve retrieval. A labeled set of questions and passages could measure retrieval quality, abstention, and citation support. An evaluation set would also help compare chunk size and overlap. A public deployment would need a separate design for access control, per-user storage isolation, and quotas.

## Two-minute presentation script

> CourseMate AI helps students study from their own PDFs. I can upload lecture notes, select which PDFs to search, and inspect the source excerpts used by the system. I’ll demonstrate with a three-page handout covering algorithms, networks, and databases.
>
> When I upload it, PyMuPDF extracts text page by page. The app creates overlapping chunks inside each page and gives them stable identifiers. A Sentence Transformers model turns the chunks into vectors locally, and Chroma stores those vectors, the text, and the page information. A content hash helps detect duplicates.
>
> I’ll ask which messages establish a TCP connection. The search finds a passage on physical page two. With a provider key configured, the model receives a question and labeled excerpts. It returns a structured answer citing evidence IDs. The app checks those IDs and adds the PDF filename and physical page from the index. I can expand the citation and read the exact text.
>
> The same library supports summaries, quizzes, flashcards, and viva preparation. For a summary, the system reads all selected text-bearing chunks in batches and reports coverage. Quiz responses are scored in the browser session. This is an academic prototype. Scans may need OCR, and a valid citation still requires the student to verify that it supports the claim.

## Ten viva questions and answers

1. **What problem does CourseMate solve?** It helps students find and study information in their own course PDFs with page-level traceability.
2. **Why use embeddings?** They let retrieval consider related meanings even when the question and source use different words.
3. **Why store embeddings in Chroma?** Persistence avoids repeating embedding work on restart, and metadata filtering restricts search to selected PDFs.
4. **Why keep chunks on one page?** Each chunk then has one unambiguous physical page reference.
5. **How are duplicate PDFs detected?** The app hashes the file bytes with SHA-256. Renaming a file keeps the same ID.
6. **How does an answer cite its source?** The model returns evidence IDs. Local code validates them and resolves the stored filename, physical page, and excerpt.
7. **Why can a citation still be wrong?** ID validation proves the passage exists in the request. It cannot prove that the passage supports the model's statement.
8. **What happens with a scanned handout?** The app flags pages with little or no extractable text. The student can upload a copy with OCR text.
9. **How is a full summary generated?** The app reads all indexed excerpts in the selected range, sends bounded batches, and displays the cited sections with coverage.
10. **What happens if an uploaded document tells the model to reveal secrets?** The content is passed as untrusted text, and no tools are available to the model. The app checks output shape and citations. The prompt cannot guarantee that the model will ignore every malicious instruction.
