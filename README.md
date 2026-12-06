# CourseMate AI

CourseMate AI is a citation-aware retrieval-augmented generation (RAG) prototype for students. Upload lecture notes, textbooks, lab manuals, or exam papers. Search the passages locally, ask grounded questions, or generate study material with page-level evidence.

## Features

- Upload multiple PDFs, identify duplicates by file content, and manage a persistent local library. The sidebar reports extracted-text status and identifies low-text pages.
- Ask questions across the whole library or selected PDFs. Inspect exact retrieved excerpts, even without an API key. Recent user questions provide context for follow-ups.
- Generate short, detailed, or revision-bullet summaries for a chosen page range. For long selections, read a sequence of cited sections with a coverage report.
- Practice with scored four-option quizzes, revealable flashcards, and viva questions. Export study results as JSON or flashcards as CSV.

Citations use **physical PDF page positions**, starting at 1. These can differ from page numbers printed inside a book. Citations make answers traceable. Read the excerpts to verify the model's interpretation.

## How the data flows

PyMuPDF extracts text per page. CourseMate splits each page into overlapping excerpts and stores them with locally computed MiniLM vectors in Chroma. For Q&A, it searches those vectors within your document selection. If generation is enabled, LangChain sends the question and the retrieved excerpts to the configured LLM. CourseMate validates the response and resolves the model's evidence IDs to local metadata. Study tools read indexed passages from an explicit page range. See [Architecture](docs/ARCHITECTURE.md).

## Prerequisites

Use 64-bit Python 3.13 on Windows for the configuration verified here. The macOS and Linux commands assume a platform with wheels for the pinned dependencies. Allow disk space for PyTorch and the initial Sentence Transformers model download. VS Code with the Python extension is helpful for browsing and debugging. Internet access is needed for dependency setup and the first model download. Generation additionally needs an API account and access to the chosen model.

### Windows PowerShell

Open the project folder in PowerShell. In this workspace, the commands are:

```powershell
Set-Location -LiteralPath 'C:\Users\umr81\OneDrive\Desktop\CourseMate AI A Citation-Aware RAG-Based Academic Learning Assistant'
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

Copy `.env.example` only when creating your first `.env`. If PowerShell blocks activation, use `& .\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `& .\.venv\Scripts\python.exe -m streamlit run app.py`. The activation script is optional.

### macOS or Linux

From the folder containing `app.py`:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
streamlit run app.py
```

Open [the local dashboard](http://127.0.0.1:8501) if Streamlit does not open a browser. Stop it with **Ctrl+C**.

### Configure generation

Edit `.env` and restart Streamlit. Put your API key in `COURSEMATE_API_KEY`. The default model is `gpt-4.1-mini` on OpenAI. Create a key in the [OpenAI API dashboard](https://platform.openai.com/api-keys) and check your account's model access and billing. You may change `COURSEMATE_LLM_MODEL` and set `COURSEMATE_API_BASE` to an OpenAI-compatible endpoint that accepts Chat Completions and JSON-object output. If `COURSEMATE_API_KEY` is absent, the app also reads `OPENAI_API_KEY` from the environment.

With an empty key, you can upload, index, delete, rebuild, and inspect evidence. Generation controls require a configured key. The first text-bearing upload downloads the embedding model from Hugging Face, unless it is already cached. Indexing and search then run on CPU using the local model. `.env.example` lists the upload, retrieval, batching, output, and timeout settings.

## Try the included handout

1. Upload `sample_data/sample_computing_notes.pdf` and select **Process selected PDFs**.
2. On **Ask Questions**, try “Which messages establish a TCP connection?” Expect evidence containing SYN, SYN-ACK, and ACK on physical page 2.
3. Ask “What is the cheapest route from A to B in the worked example?” The handout gives A → C → B at cost 3 on page 1. Follow up with “How does it compare with the direct route?”
4. Ask about a topic absent from the handout to see how evidence review works. With generation enabled, the model is instructed to decline questions without adequate support.
5. In **Summaries**, select pages 1 through 3. In **MCQ Quiz**, select page 2, generate a small quiz, answer it, and submit to reveal the score and explanations.

## Inspect, test, and maintain

In VS Code choose **File → Open Folder** and select the folder containing `app.py`. Use **Python: Select Interpreter** to select `.venv`. Start with `app.py` for screen behavior and `src/document_manager.py` for ingestion. The [File Guide](docs/FILE_GUIDE.md) maps every project file to its purpose. The [Project Explanation](docs/PROJECT_EXPLANATION.md) covers the fundamentals and includes a presentation script and viva practice.

```text
python -m pytest -q
python -m scripts.smoke_test --ui-only
python -m scripts.smoke_test
python -m scripts.create_sample_pdf
```

The full smoke test uses the real local embedding model and the included handout. It does not make a generation API call. See the [Test Report](docs/TEST_REPORT.md) for observed results.

Under **Manage local data**, choose **Rebuild index** after changing the embedding model, model revision, chunk size, or chunk overlap. Restart the app after editing `.env`. Rebuilding reuses the retained PDFs and recomputes embeddings. **Reset library** requires confirmation and removes the app's retained uploads and active index. **Delete selected PDF** removes one document and its vectors. These are application-level deletions. Disk backups, Chroma's internal storage, and prior downloads can retain copies.

### Troubleshooting

| Symptom | Check |
| --- | --- |
| `streamlit` is missing | Activate the environment or use `python -m streamlit run app.py` from it. |
| Upload reports low text or no text | A short slide can already be searchable. CourseMate attempts English OCR locally on low-text pages containing images. Install the English data file as described below and rebuild previously indexed scans. |
| First embedding fails | Check Hugging Face access and available disk space. On Windows, try a short writable cache with `$env:HF_HOME = Join-Path $env:TEMP 'coursemate-hf'` before running Streamlit. |
| Chroma cannot open its directory | Check that the app has write access. Use a writable local path in `COURSEMATE_DATA_DIR` and run one server process per library. |
| Index settings changed | Restart and use **Rebuild index**. Back up uploads first if the PDFs exist only in CourseMate. |
| API key or model error | Check `.env`, model access, endpoint, and billing, then restart. For custom endpoints, verify JSON mode. |
| Rate or context limit | Retry after the rate window, use a smaller page range, or reduce `COURSEMATE_TOP_K`, `COURSEMATE_BATCH_CHARS`, or output size as appropriate. |
| Full selection exceeds the batch cap | Narrow the page range or explicitly raise `COURSEMATE_MAX_STUDY_BATCHES`. The app reports the cap before submitting any batch. |

## Privacy, cost, and limits

Local OCR uses PyMuPDF and the English Tesseract language file. This workspace has the file installed. For another installation, download [eng.traineddata](https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata) into `data/tessdata/` in the project, or point `TESSDATA_PREFIX` to a folder containing it. Inspect the original page if OCR yields little text.

The prototype is designed for one trusted local user and binds to loopback. PDFs and index data live in `data/` by default. This workspace is under OneDrive, so that directory may sync depending on your settings. Set `COURSEMATE_DATA_DIR` to a non-synced local path if you need local-only storage. Keep custom storage outside tracked source or add your own ignore rule. Use **Retrieve evidence only** to keep questions and excerpts out of provider requests. Generation sends task data and selected excerpts to the configured provider, which may have its own logging and retention policy. Avoid uploading or sending sensitive material unless you are allowed to share it with that provider.

Embedding inference is local. Provider charges depend on input and output tokens. Multi-batch study generation and retries can make several calls per click. Study selections that exceed the configured batch cap fail before any requests. Ordinary reruns, answer selection, and downloads do not request generation.

The app ranks passages by vector similarity and uses no universal cutoff or confidence percentage. Even top-ranked excerpts can be irrelevant. The embedding model may truncate long inputs at its token limit, especially dense or non-English text, so choose chunk sizes appropriate for your model. Chunk text itself remains available in the index and the study pipeline. OCR, diagrams, and complex PDF layouts can require additional processing. Prompt isolation and schema checks reduce risk, but a model can still cite a valid ID while misreading the evidence. Large summaries are section-wise digests and may repeat points across batches. Practice tools may return fewer items when the selection offers limited material.
