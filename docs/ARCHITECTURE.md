# Architecture

CourseMate runs as one Streamlit process on the student's computer. Its provider adapter is the only generation path that sends excerpts outside that process.

```mermaid
flowchart TD
    Student["Student · Streamlit dashboard"]
    Manager["Document manager · hash, validate, publish"]
    PDF["PyMuPDF · one-based physical pages"]
    Chunk["Page-local chunker · offsets and overlap"]
    Embed["Sentence Transformers · local CPU"]
    Chroma[("Chroma · vectors, metadata and excerpts")]
    Library[("Local PDFs and library.json")]
    Retrieve["Filtered cosine retrieval"]
    Study["Read selected page ranges and make batches"]
    Policy["Evidence IDs, prompt policy and JSON schema"]
    Model["Configured LLM API"]
    Validate["Pydantic validation and local citation resolution"]

    Student -->|Upload or rebuild| Manager
    Manager --> PDF --> Chunk --> Embed --> Chroma
    Manager --> Library
    Student -->|Question and document scope| Retrieve
    Retrieve -->|Embed query| Embed
    Chroma -->|Ranked passages| Retrieve
    Student -->|Study mode and page range| Study
    Chroma -->|All selected excerpts in order| Study
    Retrieve -->|Local evidence view| Student
    Retrieve --> Policy
    Study --> Policy
    Policy -->|Question or task and excerpts| Model
    Model -->|Structured response| Validate
    Validate -->|Answers, citations and study material| Student
```

## Library state and failure recovery

- `library.json` holds the active collection, index compatibility signature and immutable per-document metadata. The SHA-256 of the uploaded bytes is the document ID and stored PDF basename. User filenames are sanitized display labels.
- Chunk IDs combine document hash, physical page number and character offset. Chroma stores the IDs, excerpts, metadata, and normalized vectors. The same document and index settings yield the same IDs.
- The manager saves the PDF and indexes the chunks before atomically publishing a new library manifest. Queries are restricted to published IDs. A failed upload can be retried. Deletion updates the manifest and removes the PDF and chunks. Startup retries cleanup of unreferenced files and collections. This assumes the app owns its data directory.
- Rebuild indexes the retained PDFs into a fresh collection. It changes the active collection only after all PDFs succeed, then removes the old collection. Reset uses the same collection switch with an empty manifest. Collection operations are serialized within the Streamlit process. Use one running server per data directory.

## Retrieval and the provider boundary

The retriever searches only the chosen document IDs and ranks by cosine similarity. It uses up to two recent user questions to enrich likely follow-ups. Recent questions can clarify references in the generation request. Previous answers stay in session state and have no role as evidence.

The provider receives a fixed system policy and a JSON user message with task data and excerpts. The excerpt field is untrusted and there are no tools bound to the model. The model gets evidence IDs, while the application retains filenames, page numbers and exact excerpts. An unknown ID or malformed response triggers one repair attempt. For valid IDs, the application displays locally resolved metadata next to the claim. Semantic support still requires review. An empty retrieval skips generation. For irrelevant nonempty retrieval, the prompt explicitly allows the model to decline.

## Study coverage

The range selector applies physical page positions to each chosen PDF. The study pipeline reads the selected chunks in stable document, page, and offset order. Summaries visit every batch within the configured budget and show the resulting sections and coverage. Sections can repeat themes across batches. The batch cap is checked before calling the provider. Practice tools stop after they collect enough distinct items or exhaust the batches, and their coverage describes how far they read. Batches use an approximate character budget. Token limits ultimately depend on the configured model and its tokenizer.

## Official interfaces consulted

- [LangChain Chroma integration](https://docs.langchain.com/oss/python/integrations/vectorstores/chroma)
- [Chroma collection configuration](https://docs.trychroma.com/docs/collections/configure)
- [LangChain Sentence Transformers integration](https://docs.langchain.com/oss/python/integrations/embeddings/sentence_transformers)
- [LangChain ChatOpenAI integration](https://docs.langchain.com/oss/python/integrations/chat/openai)
- [OpenAI model capabilities](https://developers.openai.com/api/docs/models/gpt-4.1-mini)
- [Streamlit file uploader](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader)
- [PyMuPDF page text API](https://pymupdf.readthedocs.io/en/latest/page.html#Page.get_text)
