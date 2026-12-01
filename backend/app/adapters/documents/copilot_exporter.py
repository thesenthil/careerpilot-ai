"""DOCX and selectable-text PDF exporter for AI Application Copilot drafts."""
# mypy: disable-error-code="no-untyped-call"

from __future__ import annotations

import html
import io

import docx
import pymupdf
from docx.shared import Inches, Pt, RGBColor


def render_copilot_docx(*, title: str, subject_line: str, body_text: str) -> bytes:
    """Render a clean single-column DOCX document from an application draft."""
    document = docx.Document()
    for section in document.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)

    title_p = document.add_paragraph()
    title_p.paragraph_format.space_after = Pt(4)
    title_run = title_p.add_run(title.strip() or "Application Draft")
    title_run.bold = True
    title_run.font.name = "Calibri"
    title_run.font.size = Pt(14)
    title_run.font.color.rgb = RGBColor(30, 58, 138)

    if subject_line.strip():
        subj_p = document.add_paragraph()
        subj_p.paragraph_format.space_after = Pt(10)
        subj_lbl = subj_p.add_run("Subject: ")
        subj_lbl.bold = True
        subj_lbl.font.name = "Calibri"
        subj_lbl.font.size = Pt(10.5)
        subj_val = subj_p.add_run(subject_line.strip())
        subj_val.font.name = "Calibri"
        subj_val.font.size = Pt(10.5)

    for block in body_text.strip().split("\n\n"):
        clean = block.strip()
        if not clean:
            continue
        p = document.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(clean)
        run.font.name = "Calibri"
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(17, 24, 39)

    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def render_copilot_pdf(*, title: str, subject_line: str, body_text: str) -> bytes:
    """Render an application draft into selectable-text PDF via PyMuPDF Story."""
    paragraphs_html: list[str] = []
    for block in body_text.strip().split("\n\n"):
        clean = block.strip()
        if not clean:
            continue
        escaped = "<br/>".join(html.escape(line) for line in clean.splitlines())
        paragraphs_html.append(f"<p>{escaped}</p>")

    subj_html = (
        f"<p class='subj'><strong>Subject:</strong> {html.escape(subject_line.strip())}</p>"
        if subject_line.strip()
        else ""
    )
    html_src = f"""<!DOCTYPE html><html><head><style>
    body {{ font-family: sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111827; }}
    h1 {{ font-size: 13pt; color: #1E3A8A; margin: 0 0 6pt 0; }}
    .subj {{ color: #334155; margin: 0 0 12pt 0; padding-bottom: 6pt;
             border-bottom: 0.6pt solid #D1D5DB; }}
    p {{ margin: 0 0 9pt 0; }}
    </style></head><body>
    <h1>{html.escape(title.strip() or "Application Draft")}</h1>
    {subj_html}
    {"".join(paragraphs_html)}
    </body></html>"""

    buf = io.BytesIO()
    story = pymupdf.Story(html_src)
    writer = pymupdf.DocumentWriter(buf)
    mediabox = pymupdf.paper_rect("letter")
    where = mediabox + (54, 54, -54, -54)

    more = True
    pages = 0
    while more and pages < 10:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
        pages += 1
    writer.close()

    pdf_doc = pymupdf.open(stream=buf.getvalue(), filetype="pdf")
    try:
        pdf_doc.set_metadata(
            {
                "title": title[:160],
                "creator": "CareerPilot AI Copilot",
                "producer": "CareerPilot AI",
            }
        )
        return bytes(pdf_doc.tobytes(deflate=True))
    finally:
        pdf_doc.close()
