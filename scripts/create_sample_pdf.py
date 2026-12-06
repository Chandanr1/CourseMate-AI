"""Generate CourseMate's original three-page sample handout."""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

OUTPUT = Path(__file__).resolve().parents[1] / "sample_data" / "sample_computing_notes.pdf"

PAGES = [
    (
        "Shortest paths",
        "Algorithms",
        [
            ("Dijkstra's algorithm",
             "Dijkstra's algorithm finds shortest paths from one source in a graph with non-negative "
             "edge weights. It repeatedly chooses the unsettled vertex with the smallest tentative "
             "distance. Relaxing an edge updates a neighbor when the new path is shorter."),
            ("Worked example",
             "The edge from A to B costs 4, the edge from A to C costs 1, and the edge from C to B "
             "costs 2. Starting at A, the cheapest route to B is A to C to B and costs 3. "
             "The direct route from A to B costs 4."),
            ("When to choose another algorithm",
             "A negative edge can invalidate Dijkstra's settling rule. Bellman-Ford can handle "
             "negative edge weights and detect a negative cycle reachable from the source."),
        ],
    ),
    (
        "TCP connections",
        "Computer networks",
        [
            ("The three-way handshake",
             "A typical TCP connection begins with three messages: SYN, SYN-ACK, then ACK. "
             "The client first sends SYN. The server replies with SYN-ACK. The client completes "
             "the handshake with ACK. This exchange synchronizes initial sequence numbers."),
            ("Reliable byte stream",
             "TCP offers an ordered byte stream. A receiver uses sequence numbers to place bytes "
             "in order, and acknowledgments tell the sender which data has arrived. A sender can "
             "retransmit data when it infers that a segment was lost."),
            ("Flow versus congestion control",
             "Flow control limits sending according to the receiver's advertised window. Congestion "
             "control adjusts sending according to signals about capacity and loss in the network."),
        ],
    ),
    (
        "Database indexes",
        "Database systems",
        [
            ("Balanced search trees",
             "A B-tree index keeps keys ordered and maintains a balanced tree. A lookup follows "
             "a path from the root toward a leaf. Ordered keys also make range scans possible."),
            ("A practical example",
             "Consider a student table indexed on enrollment_year. A query for years from 2022 "
             "through 2024 can seek to the first eligible key and scan the relevant key range."),
            ("Costs and trade-offs",
             "Indexes consume storage. Inserts, updates, and deletes can require index maintenance. "
             "An index is most useful when the queries it accelerates justify its maintenance cost."),
        ],
    ),
]


def create_sample(path: Path = OUTPUT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = canvas.Canvas(str(path), pagesize=(595, 842), invariant=True)
    document.setTitle("Foundations of Computing")
    document.setAuthor("CourseMate AI sample material")
    body = ParagraphStyle(
        "Body", fontName="Helvetica", fontSize=12, leading=18, alignment=TA_LEFT,
        textColor=HexColor("#24364B"),
    )
    for number, (title, subject, sections) in enumerate(PAGES, start=1):
        document.setFillColor(HexColor("#13314D"))
        document.rect(0, 653, 595, 189, fill=1, stroke=0)
        document.setFillColor(HexColor("#A9DEDF"))
        document.setFont("Helvetica-Bold", 11)
        document.drawString(54, 787, "COURSEMATE AI  /  ORIGINAL SAMPLE HANDOUT")
        document.setFillColor(HexColor("#FFFFFF"))
        document.setFont("Helvetica-Bold", 30)
        document.drawString(54, 733, title)
        document.setFont("Helvetica", 14)
        document.drawString(54, 694, f"Foundations of Computing  |  {subject}")
        y = 605
        for heading, text in sections:
            document.setFillColor(HexColor("#146367"))
            document.setFont("Helvetica-Bold", 15)
            document.drawString(54, y, heading)
            paragraph = Paragraph(text, body)
            _, height = paragraph.wrap(487, 500)
            paragraph.drawOn(document, 54, y - height - 13)
            y -= height + 60
        document.setStrokeColor(HexColor("#D4DEE8"))
        document.line(54, 67, 541, 67)
        document.setFillColor(HexColor("#41576D"))
        document.setFont("Helvetica", 10)
        document.drawString(54, 48, "Original project demonstration material")
        document.drawRightString(541, 48, f"Physical page {number} / {len(PAGES)}")
        document.showPage()
    document.save()


if __name__ == "__main__":
    create_sample()
    print(OUTPUT)
