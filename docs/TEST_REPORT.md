# Verification report

Verified on November 6, 2026 using Windows and 64-bit Python **3.13.1**. The workspace virtual environment inherited preinstalled packages and installed the missing dependencies locally. The direct package versions present during verification are pinned in [requirements.txt](../requirements.txt). A clean macOS or Linux environment was outside this run.

## Commands and observed results

| Command | Result |
| --- | --- |
| `python --version` | Python 3.13.1. |
| `python -m pip install --dry-run -q -r requirements.txt` | The verified environment satisfied the pinned requirements. |
| `python -m pip check` | No broken requirements found. Pip reported an unrelated invalid-distribution warning for an inherited system package. |
| `python -m pytest -q --tb=short` | **34 passed in 9.42 seconds.** |
| `python -m scripts.create_sample_pdf` | Generated the original three-page handout under `sample_data/`. |
| `pdftoppm -scale-to 750 -png sample_data/sample_computing_notes.pdf .cache/pdf-review/page` | Rendered all three pages. Visual inspection confirmed readable text, footer numbering, and unclipped content. |
| `python -m scripts.smoke_test` | Passed Streamlit startup and real PDF → MiniLM → Chroma retrieval. The top TCP result contained SYN-ACK on physical page 2. Duplicate detection, stored metadata, and deletion also passed. |
| `python -m streamlit run app.py --server.headless=true --server.port=63293` | Temporary loopback server returned **HTTP 200** and `ok` from `/_stcore/health`. The server was stopped after the check. |
| UTF-8 decode and `compile()` on project Python files | All 29 editable Python files compiled successfully. |

Commands used the workspace virtual environment's interpreter. The real embedding smoke used a previously downloaded cache with `HF_HUB_OFFLINE=1`. The original public-model download succeeded after moving the Hugging Face cache to a shorter Windows temporary path. The built-in default pins the verified MiniLM revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. An isolated model check observed 384 dimensions.

## What used real components

- The tests exercised actual PyMuPDF parsing and Chroma persistence, filtering, collection rebuilds, and deletion. A fresh Python process reopened the same index and retrieved an existing passage without recomputing document embeddings.
- Streamlit AppTest drove a PDF upload, a cited answer, a quiz submission, clear-chat, and the confirmed reset action. The quiz scored the chosen correct answer, and a routine rerun made zero extra provider calls.
- The local embedding smoke exercised the actual Sentence Transformers model on the original handout. It did not send text to a generation provider.

## What used test doubles

- The automated suite uses deterministic word-presence embeddings for predictable, offline retrieval tests. Those tests establish that filters, ranking, and metadata plumbing work for their fixtures.
- Scripted model responses cover missing evidence, invalid JSON, invented citation IDs, injection text from an uploaded PDF, study schemas, and complete summary batching.
- The real ChatOpenAI adapter was exercised with a simulated HTTP transport. The request used Chat Completions, JSON-object mode, separate system and user messages, and no tools.

## Unverified behavior

No live LLM call was made because a provider API key was unavailable. Provider account access, billing behavior, real response quality, and citation support under live prompt injection remain unverified. The app validates that a cited ID exists and resolves to the supplied excerpt. These checks do not establish that the excerpt semantically supports the model's claim. The single handout smoke check is a reproducible demonstration and provides no accuracy estimate.
