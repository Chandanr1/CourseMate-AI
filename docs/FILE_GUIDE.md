# File guide

Open the entire project folder in VS Code. Double-click an editable file in the Explorer or use **Ctrl+P** to find it by name. Markdown files can also be previewed with **Ctrl+Shift+V**. Run Python modules from the project root with the activated virtual environment.

| Path | Extension | Kind | Purpose and how to open |
| --- | --- | --- | --- |
| `app.py` | .py | Editable source | Streamlit entry point, library controls, session state, and tab workflow. Open in VS Code or run `streamlit run app.py`. |
| `requirements.txt` | .txt | Editable dependency list | Direct dependency pins. Open in VS Code and install with `python -m pip install -r requirements.txt`. |
| `.env.example` | .example | Editable configuration template | Copy to a private `.env` and edit in VS Code. Contains placeholders and defaults. |
| `.gitignore` | Dotfile | Editable configuration | Git exclusions for secrets and runtime outputs. Open in VS Code. |
| `pyproject.toml` | .toml | Editable configuration | Pytest discovery and import path. Open in VS Code. |
| `.streamlit/` | Directory | Configuration folder | Open in VS Code Explorer. |
| `.streamlit/config.toml` | .toml | Editable configuration | Binds the server to loopback and disables Streamlit usage statistics. Open in VS Code. |
| `README.md` | .md | Editable documentation | Installation, usage, and troubleshooting. Open or preview in VS Code. |
| `config/` | Directory | Source folder | App configuration package. Open in VS Code Explorer. |
| `config/__init__.py` | .py | Editable source | Marks the configuration package. Open in VS Code. |
| `config/settings.py` | .py | Editable source | Environment variables, validation, and persisted index signature. Open in VS Code. |
| `src/` | Directory | Source folder | Core pipeline and UI helpers. Open in VS Code Explorer. |
| `src/__init__.py` | .py | Editable source | Marks the core source package. Open in VS Code. |
| `src/pdf_processor.py` | .py | Editable source | Validates PDF bytes, sanitizes display filenames, and extracts physical pages. Open in VS Code. |
| `src/text_chunker.py` | .py | Editable source | Creates overlapping, page-local LangChain documents with stable IDs. Open in VS Code. |
| `src/embeddings.py` | .py | Editable source | Lazy local CPU embedding adapter. Open in VS Code. |
| `src/vector_store.py` | .py | Editable source | Persistent Chroma collections, indexing, filtered search, and range reads. Open in VS Code. |
| `src/document_manager.py` | .py | Editable source | Manages original PDFs, manifests, duplicate detection, recovery, and rebuilds. Open in VS Code. |
| `src/retriever.py` | .py | Editable source | Builds follow-up queries and creates an evidence map from results. Open in VS Code. |
| `src/llm_client.py` | .py | Editable source | Provider API, prompt isolation, error mapping, and bounded response repair. Open in VS Code. |
| `src/rag_pipeline.py` | .py | Editable source | Runs grounded Q&A or declines when evidence is unavailable. Open in VS Code. |
| `src/citations.py` | .py | Editable source | Checks evidence IDs and resolves them to local sources. Open in VS Code. |
| `src/schemas.py` | .py | Editable source | Pydantic models for generated answers and study materials. Open in VS Code. |
| `src/study_tools.py` | .py | Editable source | Batches passages and generates study materials with coverage. Open in VS Code. |
| `src/exports.py` | .py | Editable source | Writes JSON and formula-safe flashcard CSV. Open in VS Code. |
| `src/ui_helpers.py` | .py | Editable source | Renders citations, quiz feedback, flashcards, and downloads. Open in VS Code. |
| `tests/` | Directory | Test source folder | Open in VS Code Explorer and run `python -m pytest -q`. |
| `tests/conftest.py` | .py | Editable test source | Shared PDF fixtures, deterministic vectors, and scripted provider. Open in VS Code. |
| `tests/test_pdf_processing.py` | .py | Editable test source | PDF validation, physical page metadata, and sparse text checks. Open in VS Code. |
| `tests/test_chunking.py` | .py | Editable test source | Stable IDs, exact excerpts, overlap, and coverage. Open in VS Code. |
| `tests/test_document_management.py` | .py | Editable test source | Persistence, duplicate uploads, deletion, rebuilds, and failed-upload recovery. Open in VS Code. |
| `tests/test_retrieval.py` | .py | Editable test source | Retrieval ranking, document filtering, page ranges, and follow-ups. Open in VS Code. |
| `tests/test_citations.py` | .py | Editable test source | Evidence mapping, abstention, rejected IDs, and prompt injection handling. Open in VS Code. |
| `tests/test_study_tools.py` | .py | Editable test source | Validated study output, summary coverage, and export protection. Open in VS Code. |
| `tests/test_llm_client.py` | .py | Editable test source | Checks the provider adapter using simulated HTTP responses. Open in VS Code. |
| `tests/test_app.py` | .py | Editable test source | Drives Streamlit widgets, quiz scoring, and rerun behavior. Open in VS Code. |
| `scripts/` | Directory | Tool source folder | Open in VS Code Explorer. |
| `scripts/__init__.py` | .py | Editable source | Marks the utility package. Open in VS Code. |
| `scripts/create_sample_pdf.py` | .py | Editable source | Contains and renders the original handout. Edit in VS Code and run with `python -m scripts.create_sample_pdf`. |
| `scripts/smoke_test.py` | .py | Editable source | Runs startup and real embedding smoke checks using isolated local data. Open in VS Code and run with `python -m scripts.smoke_test`. |
| `sample_data/` | Directory | Demo fixture folder | Open in VS Code Explorer or File Explorer. |
| `sample_data/sample_computing_notes.pdf` | .pdf | Generated, included fixture | Original three-page handout. Open in a PDF viewer or upload to CourseMate. Edit the generator to change it. |
| `docs/` | Directory | Documentation folder | Open in VS Code Explorer. |
| `docs/ARCHITECTURE.md` | .md | Editable documentation | Mermaid data flow and storage, provider, and coverage details. Preview in a Mermaid-capable viewer. |
| `docs/FILE_GUIDE.md` | .md | Editable documentation | This map of files and their roles. Open or preview in VS Code. |
| `docs/PROJECT_EXPLANATION.md` | .md | Editable documentation | Concept explanations, demo script, and viva questions. Open or preview in VS Code. |
| `docs/TEST_REPORT.md` | .md | Editable documentation | Observed verification results and known gaps. Open or preview in VS Code. |
| `.env` | Dotfile | User-created private configuration | Contains local settings and API credentials. Edit in VS Code and keep out of Git. |
| `data/` | Directory | Generated private data | Default local storage created on first launch. Use the dashboard to manage it. |
| `data/library.json` | .json | Generated private data | Manifest for the library and active index. Open read-only in VS Code for inspection. |
| `data/uploads/` | Directory | Generated private data | Original uploaded PDFs named by content hash. Use the dashboard to delete them. Open files in a PDF viewer if needed. |
| `data/chroma/` | Directory | Generated private data | SQLite database and internal index files. Inspect evidence or rebuild from the dashboard. |
| `.venv/`, `.cache/`, `.pytest_cache/`, `__pycache__/` | Directories | Generated environment and caches | Used by Python, the project checks, and pytest. View in File Explorer if troubleshooting. |
| Study downloads | .json or .csv | Generated results | Open JSON in VS Code or CSV in a spreadsheet or text editor. Downloads contain excerpts and may be private. |
