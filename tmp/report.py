from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
import os
os.chdir('output/pdf')
c=Canvas('CourseMate.pdf',pagesize=(640,840))
c.setTitle('CourseMate AI | Solo project submission')
navy='#122D46'
teal='#006F69'
md=[]
def txt(y,t,size=13,x=44,font='Helvetica',color=navy,w=548):
 c.setFont(font,size)
 c.setFillColor(color)
 for line in simpleSplit(t,font,size,w):
  c.drawString(x,840-y,line)
  y+=size*1.4
 return y
def bar(y,h,color='#E7F4F1'):
 c.setFillColor(color)
 c.rect(38,840-y-h,564,h,fill=1,stroke=0)
def page(section,title):
 txt(43,section.upper(),10,44,'Helvetica-Bold',teal)
 txt(88,title,25,44,'Helvetica-Bold')
 txt(812,'COURSEMATE AI     /     B.TECH CSE                                      SOLO PROJECT                                      %02d'%c.getPageNumber(),10,44,'Helvetica-Bold',teal)
 md.append('## '+section+' - '+title)
def para(y,t):
 md.append(t)
 return txt(y,t)+15
page('B.Tech Computer Science and Engineering','Solo project submission')
bar(140,255,navy)
txt(235,'CourseMate AI',48,60,'Helvetica-Bold','#FFFFFF')
txt(294,'A Citation-Aware RAG-Based Academic\nLearning Assistant',24,61,'Helvetica','#BDF1DE',490)
md.insert(0,'# CourseMate AI\n\nA Citation-Aware RAG-Based Academic Learning Assistant')
para(450,'Created by [Student name]  /  Solo developer')
para(481,'6 December 2026')
para(545,'I built a study assistant that lets students trace an answer back to the exact passage and physical page in their own course materials.')
bar(630,104)
for i,t in enumerate(['GitHub repository  /  [Insert repository URL]','Google Drive media demo  /  [Insert recording URL]']):
 txt(666+i*36,t,14,57,'Helvetica-Bold',teal)
 md.append('> '+t)
c.showPage()
slides=[
('Title and overview','I built CourseMate AI to help students study from their own PDFs.|Students can inspect the exact passage behind an answer and use it to prepare for an exam.','Pair the TCP question with its page 2 citation.'),
('Problem and motivation','A student may ask how TCP connects while the lecture calls it a three-way handshake. A keyword search can miss the connection.|I wanted students to check the original explanation without searching a whole textbook again.','Place the question beside the matching textbook passage.'),
('Proposed solution','I use retrieval-augmented generation (RAG) to find relevant passages before asking a model to answer.|Students can search selected PDFs locally and expand the supporting evidence for each answer.','Show a question, a short answer and the highlighted source.'),
('Architecture and technology','I built the interface in Python with Streamlit. LangChain connects the local index and Groq. Pydantic checks generated JSON.|PDF > PyMuPDF > page chunks > MiniLM > Chroma\nQuestion > MiniLM > Chroma > evidence IDs\nEvidence > Groq > validation > cited answer','Show local processing and the Groq request in separate lanes.'),
('Features and methodology','I split pages into chunks of up to 700 characters with a 100-character overlap. Search retrieves up to six passages by default.|Summaries process every selected chunk in batches. Quizzes, flashcards and viva questions include evidence IDs.','Use the five dashboard tabs as a feature map.'),
('Solo implementation challenges','I used SHA-256 file fingerprints to prevent duplicate indexing and staged rebuilds in a fresh collection.|I added local English OCR for sparse image pages. I also reject unknown citations and allow one repair attempt.','Show a renamed duplicate and an invalid evidence ID.'),
('Results and impact','34 automated tests passed in the recorded Windows run. The suite used controlled model responses for repeatable checks.|Real MiniLM search ranked the TCP passage on page 2 first. A separate live Groq check returned the expected answer and evidence ID.','Show the test count beside the page 2 excerpt.'),
('Future scope and conclusion','I plan to measure how often search finds the correct page and how often each citation supports its claim across multiple courses.|I would add keyword search and better diagram extraction. Today, students can already inspect the source behind a generated answer.','Close with the original PDF beside the cited response.')]
for i,(title,points,visual) in enumerate(slides):
 if i%2==0: page('01    /    Project presentation','Presentation notes')
 y=150+340*(i%2)
 heading=f'Slide {i+1}   /   {title}'
 md.append('### '+heading)
 txt(y,heading,18,44,'Helvetica-Bold',teal)
 yy=y+41
 for t in points.split('|'):
  md.append('- '+t)
  txt(yy,'-',14)
  yy=txt(yy,t,12 if '>' in t else 14,62,'Courier' if '>' in t else 'Helvetica',navy,518)+15
 bar(y+213,56)
 txt(y+236,'Visual   /   '+visual,12,53,'Helvetica-Oblique',teal,526)
 md.append('> Visual suggestion - '+visual)
 if i%2:c.showPage()
steps=[
('Open the course library','I launch Streamlit and open the dashboard. The sidebar accepts multiple PDFs. For this demonstration I use the original three-page computing handout.','The app opens its local manifest and Chroma collection. It loads the embedding model on demand, so opening an empty library requires no generation request.','The empty library and the five study tabs.'),
('Index the handout','I choose sample_computing_notes.pdf and click Process selected PDFs. I check the page and chunk counts before choosing All PDFs.','The app hashes the bytes, extracts each physical page and embeds overlapping passages locally. It publishes the document record after indexing succeeds. Uploading identical bytes again reuses that record.','The indexed handout and document scope controls.'),
('Verify a cited answer','I ask which three messages establish a TCP connection. I expand the retrieved evidence and look for SYN, SYN-ACK and ACK on physical page 2.','Chroma ranks passages by cosine similarity. Groq receives the question and labeled excerpts. I validate the returned IDs and resolve them to local page records. A valid ID still requires a check against the actual words.','The TCP search with the evidence panel open.'),
('Generate a practice quiz','I open MCQ Quiz, set the page range and difficulty, and click Generate. I read each question and select one of four choices.','CourseMate reads chunks in page order. Pydantic checks four distinct options, a correct index from zero to three and a cited explanation. The form stores choices until submission.','The quiz form before scoring.'),
('Review the score','I submit the form and compare my selections with the intended answers. In this demonstration I answer the first item and leave the rest blank to show how unanswered questions are scored.','The app scores choices locally and displays explanations and source references. I can download the result as JSON or clear the chat for a new discussion.','The submitted quiz and local scoring feedback.')]
for i,(title,a,b,cap) in enumerate(steps,1):
 if not Path(f'fig{i}.png').exists():continue
 page(f'02    /    Working demo    /    Step {i}',title)
 para(126,a)
 c.drawImage(f'fig{i}.png',40,263,560,372)
 txt(601,f'Figure {i}    /    '+cap,11,44,'Helvetica-Oblique',teal)
 md.append(f'![{cap}](fig{i}.png)')
 para(654,b)
 c.showPage()
page('02    /    Working demo','Study tools and recording guide')
y=140
for title,t in [('Summaries','I select pages 1 through 3 and choose Revision bullets. The app processes all indexed passages in range and reports how many chunks and pages it covered. I compare one point with the cited excerpt.'),('Flashcards','I select page 2 and generate cards. I answer a question from memory, reveal the back and check its source. The CSV download includes the front, back and source.'),('Viva preparation','I choose a difficulty and item count. I explain each answer aloud before reading the suggested response. When evidence is limited, the app may return fewer distinct items.')]:
 txt(y,title,17,44,'Helvetica-Bold',teal)
 md.append('### '+title)
 y=para(y+32,t)+22
bar(550,208)
txt(584,'Google Drive demo  /  Proposed narration',16,55,'Helvetica-Bold',teal)
md.append('### Google Drive demo - proposed timing')
for i,t in enumerate(['00:00   Introduce the question and upload the sample handout.','00:30   Explain the local index and choose the document scope.','01:00   Ask about TCP and read the matching passage on page 2.','01:45   Submit a quiz and explain how the score is calculated.','02:15   Reveal a card, review a viva answer and export the results.']):
 txt(618+27*i,t,12,55)
 md.append('- '+t)
c.showPage()
page('03    /    Technical appendix','Codebase and installation')
para(130,'GitHub repository  /  [Insert repository URL]')
tree='''CourseMate/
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
+-- tests/  scripts/  sample_data/  docs/'''
cmd='''git clone <repository-url> CourseMate
cd CourseMate
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m streamlit run app.py'''
for y,t in [(169,tree),(518,cmd)]:
 txt(y,t,10.5,46,'Courier')
 md.append('~~~\n'+t+'\n~~~')
txt(476,'Windows PowerShell  /  Python 3.13',17,44,'Helvetica-Bold',teal)
para(653,'For generation, edit .env before starting. Set COURSEMATE_API_KEY to a private Groq key, COURSEMATE_API_BASE to https://api.groq.com/openai/v1 and COURSEMATE_LLM_MODEL to openai/gpt-oss-20b.')
para(735,'Allow the first MiniLM download. Run python -m pytest -q to verify the project. Local retrieval works with an empty key.')
c.save()
Path('CourseMate.md').write_text('\n\n'.join(md),encoding='utf8')

