# CourseMate AI

A Citation-Aware RAG-Based Academic Learning Assistant

## B.Tech Computer Science and Engineering - Solo project submission

Created by [Student name]  /  Solo developer

6 December 2026

I built a study assistant that lets students trace an answer back to the exact passage and physical page in their own course materials.

> GitHub repository  /  [Insert repository URL]

> Google Drive media demo  /  [Insert recording URL]

## 01    /    Project presentation - Presentation notes

### Slide 1   /   Title and overview

- I built CourseMate AI to help students study from their own PDFs.

- Students can inspect the exact passage behind an answer and use it to prepare for an exam.

> Visual suggestion - Pair the TCP question with its page 2 citation.

### Slide 2   /   Problem and motivation

- A student may ask how TCP connects while the lecture calls it a three-way handshake. A keyword search can miss the connection.

- I wanted students to check the original explanation without searching a whole textbook again.

> Visual suggestion - Place the question beside the matching textbook passage.

## 01    /    Project presentation - Presentation notes

### Slide 3   /   Proposed solution

- I use retrieval-augmented generation (RAG) to find relevant passages before asking a model to answer.

- Students can search selected PDFs locally and expand the supporting evidence for each answer.

> Visual suggestion - Show a question, a short answer and the highlighted source.

### Slide 4   /   Architecture and technology

- I built the interface in Python with Streamlit. LangChain connects the local index and Groq. Pydantic checks generated JSON.

- PDF > PyMuPDF > page chunks > MiniLM > Chroma
Question > MiniLM > Chroma > evidence IDs
Evidence > Groq > validation > cited answer

> Visual suggestion - Show local processing and the Groq request in separate lanes.

## 01    /    Project presentation - Presentation notes

### Slide 5   /   Features and methodology

- I split pages into chunks of up to 700 characters with a 100-character overlap. Search retrieves up to six passages by default.

- Summaries process every selected chunk in batches. Quizzes, flashcards and viva questions include evidence IDs.

> Visual suggestion - Use the five dashboard tabs as a feature map.

### Slide 6   /   Solo implementation challenges

- I used SHA-256 file fingerprints to prevent duplicate indexing and staged rebuilds in a fresh collection.

- I added local English OCR for sparse image pages. I also reject unknown citations and allow one repair attempt.

> Visual suggestion - Show a renamed duplicate and an invalid evidence ID.

## 01    /    Project presentation - Presentation notes

### Slide 7   /   Results and impact

- 34 automated tests passed in the recorded Windows run. The suite used controlled model responses for repeatable checks.

- Real MiniLM search ranked the TCP passage on page 2 first. A separate live Groq check returned the expected answer and evidence ID.

> Visual suggestion - Show the test count beside the page 2 excerpt.

### Slide 8   /   Future scope and conclusion

- I plan to measure how often search finds the correct page and how often each citation supports its claim across multiple courses.

- I would add keyword search and better diagram extraction. Today, students can already inspect the source behind a generated answer.

> Visual suggestion - Close with the original PDF beside the cited response.

## 02    /    Working demo    /    Step 1 - Open the course library

I launch Streamlit and open the dashboard. The sidebar accepts multiple PDFs. For this demonstration I use the original three-page computing handout.

![The empty library and the five study tabs.](fig1.png)

The app opens its local manifest and Chroma collection. It loads the embedding model on demand, so opening an empty library requires no generation request.

## 02    /    Working demo    /    Step 2 - Index the handout

I choose sample_computing_notes.pdf and click Process selected PDFs. I check the page and chunk counts before choosing All PDFs.

![The indexed handout and document scope controls.](fig2.png)

The app hashes the bytes, extracts each physical page and embeds overlapping passages locally. It publishes the document record after indexing succeeds. Uploading identical bytes again reuses that record.

## 02    /    Working demo    /    Step 3 - Verify a cited answer

I ask which three messages establish a TCP connection. I expand the retrieved evidence and look for SYN, SYN-ACK and ACK on physical page 2.

![The TCP search with the evidence panel open.](fig3.png)

Chroma ranks passages by cosine similarity. Groq receives the question and labeled excerpts. I validate the returned IDs and resolve them to local page records. A valid ID still requires a check against the actual words.

## 02    /    Working demo    /    Step 4 - Generate a practice quiz

I open MCQ Quiz, set the page range and difficulty, and click Generate. I read each question and select one of four choices.

![The quiz form before scoring.](fig4.png)

CourseMate reads chunks in page order. Pydantic checks four distinct options, a correct index from zero to three and a cited explanation. The form stores choices until submission.

## 02    /    Working demo    /    Step 5 - Review the score

I submit the form and compare my selections with the intended answers. In this demonstration I answer the first item and leave the rest blank to show how unanswered questions are scored.

![The submitted quiz and local scoring feedback.](fig5.png)

The app scores choices locally and displays explanations and source references. I can download the result as JSON or clear the chat for a new discussion.

## 02    /    Working demo - Study tools and recording guide

### Summaries

I select pages 1 through 3 and choose Revision bullets. The app processes all indexed passages in range and reports how many chunks and pages it covered. I compare one point with the cited excerpt.

### Flashcards

I select page 2 and generate cards. I answer a question from memory, reveal the back and check its source. The CSV download includes the front, back and source.

### Viva preparation

I choose a difficulty and item count. I explain each answer aloud before reading the suggested response. When evidence is limited, the app may return fewer distinct items.

### Google Drive demo - proposed timing

- 00:00   Introduce the question and upload the sample handout.

- 00:30   Explain the local index and choose the document scope.

- 01:00   Ask about TCP and read the matching passage on page 2.

- 01:45   Submit a quiz and explain how the score is calculated.

- 02:15   Reveal a card, review a viva answer and export the results.

## 03    /    Technical appendix - Codebase and installation

GitHub repository  /  [Insert repository URL]

~~~
CourseMate/
|-- app.py                    Streamlit dashboard
|-- .env.example              Provider settings template
|-- requirements.txt          Python dependencies
|-- config/settings.py        Defaults and validation
|-- src/
|   |-- pdf_processor.py      Extraction and OCR
|   |-- text_chunker.py       Page boundaries and overlap
|   |-- embeddings.py         Local MiniLM vectors
|   |-- vector_store.py       Chroma storage and search
|   |-- document_manager.py   Upload, delete and rebuild
|   |-- retriever.py          Follow-up search queries
|   |-- rag_pipeline.py       Grounded question answering
|   |-- citations.py          Evidence mapping
|   |-- llm_client.py         Provider requests
|   |-- schemas.py            Output checks
|   |-- study_tools.py        Study generation
|   |-- exports.py            JSON and CSV
|   +-- ui_helpers.py         Evidence and quiz display
+-- tests/  scripts/  sample_data/  docs/
~~~

~~~
git clone <repository-url> CourseMate
cd CourseMate
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m streamlit run app.py
~~~

For generation, edit .env before starting. Set COURSEMATE_API_KEY to a private Groq key, COURSEMATE_API_BASE to https://api.groq.com/openai/v1 and COURSEMATE_LLM_MODEL to openai/gpt-oss-20b.

Allow the first MiniLM download. Run python -m pytest -q to verify the project. Local retrieval works with an empty key.