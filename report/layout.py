"""Shared US Letter layout for the project proposal and report."""

import json
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf"
WIDTH, HEIGHT = letter
MARGIN = 51
TEXT_WIDTH = WIDTH - 2 * MARGIN
INK = colors.HexColor("#172e39")
TEAL = colors.HexColor("#126661")
MUTED = colors.HexColor("#445969")
RULE = colors.HexColor("#c4d2d5")
PALE = colors.HexColor("#f0f5f5")


def student_details():
    path = ROOT / "report" / "student.local.json"
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def link(url, label):
    return f'<a href={quoteattr(url)} color="#126661"><u>{escape(label)}</u></a>'


class Document:
    def __init__(self, filename, title, kind):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        self.path = OUTPUT / filename
        self.pdf = Canvas(str(self.path), pagesize=letter)
        self.pdf.setTitle(title)
        self.pdf.setSubject("COMP 3106 A | Fall 2026")
        members = student_details().get("members", [])
        self.pdf.setAuthor(", ".join(m["name"] for m in members) or "Student details pending")
        self.pdf.setCreator("COMP 3106 project document builder")
        self.kind = kind
        self.page_count = 0
        self.y = 0

    def begin(self, title):
        self.page_count += 1
        self.pdf.setFillColor(TEAL)
        self.pdf.setFont("Helvetica-Bold", 10)
        self.pdf.drawString(MARGIN, HEIGHT - 52, "COMP 3106 A   /   FALL 2026")
        self.pdf.drawRightString(WIDTH - MARGIN, HEIGHT - 52, self.kind.upper())
        self.pdf.setStrokeColor(RULE)
        self.pdf.line(MARGIN, HEIGHT - 63, WIDTH - MARGIN, HEIGHT - 63)
        self.y = HEIGHT - 82
        self.para(title, font="Times-Bold", size=27, leading=30, gap=13)

    def para(self, text, *, font="Helvetica", size=11, leading=15, gap=8, color=INK):
        style = ParagraphStyle("body", fontName=font, fontSize=size, leading=leading, textColor=color)
        flow = Paragraph(text, style)
        _, height = flow.wrap(TEXT_WIDTH, HEIGHT)
        self.y -= height
        flow.drawOn(self.pdf, MARGIN, self.y)
        self.y -= gap

    def heading(self, text):
        self.y -= 4
        self.para(text, font="Helvetica-Bold", size=13, leading=17, gap=4, color=TEAL)

    def caption(self, text):
        self.para(text, size=10, leading=13, color=MUTED)

    def table(self, headings, rows, widths):
        if sum(widths) != TEXT_WIDTH:
            raise ValueError("Table widths must fill the text column.")
        data = []
        for i, row in enumerate([headings, *rows]):
            style = ParagraphStyle("table", fontName="Helvetica-Bold" if i == 0 else "Helvetica",
                                   fontSize=10.5, leading=13.5, textColor=colors.white if i == 0 else INK)
            data.append([Paragraph(str(cell), style) for cell in row])
        table = Table(data, colWidths=widths)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PALE, colors.white]),
            ("LINEBELOW", (0, -1), (-1, -1), 0.6, RULE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        _, height = table.wrap(TEXT_WIDTH, HEIGHT)
        self.y -= height
        table.drawOn(self.pdf, MARGIN, self.y)
        self.y -= 9

    def end(self):
        if self.y < 58:
            raise ValueError(f"{self.kind} page {self.page_count} exceeds the text area ({self.y:.1f}).")
        self.pdf.setStrokeColor(RULE)
        self.pdf.setLineWidth(1)
        self.pdf.line(MARGIN, 54, WIDTH - MARGIN, 54)
        self.pdf.setFillColor(MUTED)
        self.pdf.setFont("Helvetica", 10)
        self.pdf.drawString(MARGIN, 40, "Risk-budgeted warehouse routing")
        self.pdf.drawRightString(WIDTH - MARGIN, 40, str(self.page_count))
        self.pdf.showPage()

    def finish(self):
        self.pdf.save()
        print(self.path)


def front_matter(doc, report=False):
    details = student_details()
    members = details.get("members", [])
    authors = ", ".join(escape(str(m["name"])) + " (" + escape(str(m["student_number"])) + ")"
                        for m in members)
    doc.para("<b>Authors and student numbers</b> &nbsp; " + (authors or "Pending student details."), size=10.5)
    if report:
        if len(members) != 1:
            doc.para("<b>Contributions</b> &nbsp; " + escape(details.get("contributions") or
                     "Group status pending. For a group, confirm each member's tasks, significance and approximate equality of contributions."), size=10.5)
        url = details.get("github_url")
        doc.para("<b>Implementation on GitHub</b> &nbsp; " +
                 (link(url, url) if url else "Repository URL pending student confirmation."), size=10.5)
