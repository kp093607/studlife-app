import csv
import html
import io
import re
from docx import Document as DocxDocument
from openpyxl import Workbook, load_workbook
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4, LETTER, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

from apps.common.sanitization import sanitize_html


WORD_TEMPLATES = [
    {
        "id": "college_assignment",
        "name": "College Assignment",
        "html": "<h1>Assignment Title</h1><p><strong>Student Name:</strong> [Your Name]</p><p><strong>Course &amp; Subject:</strong> [Course Code]</p><h2>1. Introduction</h2><p>Write your introduction here.</p><h2>2. Analysis</h2><p>Provide detailed analysis and derivations.</p><h2>3. Conclusion</h2><p>Summarize key takeaways.</p>",
    },
    {
        "id": "seminar_report",
        "name": "Seminar Report",
        "html": "<h1>Seminar Report</h1><h2>Abstract</h2><p>Concise overview of the seminar topic.</p><h2>1. Background</h2><p>Technical context and motivation.</p><h2>2. Architecture / Concepts</h2><p>Core principles discussed.</p><h2>3. References</h2><ul><li>Reference 1</li></ul>",
    },
    {
        "id": "project_report",
        "name": "Project Report",
        "html": "<h1>Academic Project Report</h1><h2>Abstract</h2><p>Project summary.</p><h2>1. Problem Statement</h2><p>Define the problem addressed.</p><h2>2. Objectives</h2><ul><li>Objective 1</li><li>Objective 2</li></ul><h2>3. Methodology</h2><p>Describe implementation and validation.</p><h2>4. Results &amp; Conclusion</h2><p>Findings and future scope.</p>",
    },
    {
        "id": "lab_record",
        "name": "Lab Record",
        "html": "<h1>Experiment No: __</h1><p><strong>Aim:</strong> State the objective of the experiment.</p><h2>Apparatus / Tools Required</h2><ul><li>Item 1</li></ul><h2>Procedure</h2><ol><li>Step 1</li></ol><h2>Observation &amp; Result</h2><p>Record measured values and final result.</p>",
    },
    {
        "id": "meeting_notes",
        "name": "Meeting Notes",
        "html": "<h1>Meeting Notes</h1><p><strong>Date:</strong> [YYYY-MM-DD] | <strong>Attendees:</strong> [Names]</p><h2>Agenda</h2><ul><li>Topic 1</li></ul><h2>Action Items</h2><ul><li>[Owner] — Task &amp; Deadline</li></ul>",
    },
    {
        "id": "resume_doc",
        "name": "Resume Document",
        "html": "<h1>Full Name</h1><p>Email | Phone | Location</p><h2>Education</h2><p>Degree, Institution (Year)</p><h2>Skills</h2><p>Python, JavaScript, SQL, Data Structures</p><h2>Projects</h2><p>Project Name — Description and impact.</p>",
    },
    {
        "id": "formal_letter",
        "name": "Formal Letter",
        "html": "<p>From,<br/>[Your Name]<br/>[Department]</p><p>To,<br/>The Head of Department<br/>[Institution]</p><p><strong>Subject:</strong> Request for Permission</p><p>Respected Sir/Madam,</p><p>Write your formal request clearly here.</p><p>Yours sincerely,<br/>[Your Name]</p>",
    },
]

PPT_TEMPLATES = {
    "seminar": [
        {"layout": "title", "title": "Seminar Topic Title", "body": "Presented by Student Name | Department", "notes": "Introduce the topic and motivation."},
        {"layout": "title_content", "title": "Agenda & Objectives", "body": "• Problem context\n• Core concepts\n• Case study\n• Key takeaways", "notes": "Outline the flow."},
        {"layout": "title_content", "title": "Core Architecture", "body": "• Component 1\n• Component 2\n• Data & workflow", "notes": "Explain system structure."},
        {"layout": "title_content", "title": "Conclusion & Q&A", "body": "Summary of findings and open questions.", "notes": "Thank the audience."},
    ],
    "college_project": [
        {"layout": "title", "title": "College Project Presentation", "body": "Team Members | Guide | Semester", "notes": ""},
        {"layout": "title_content", "title": "Problem Statement", "body": "• Existing limitations\n• Target users\n• Measurable goals", "notes": ""},
        {"layout": "title_content", "title": "Proposed Methodology", "body": "• Tech stack\n• System design\n• Testing strategy", "notes": ""},
        {"layout": "title_content", "title": "Results & Future Scope", "body": "• Verified outcomes\n• Next milestones", "notes": ""},
    ],
    "business": [
        {"layout": "title", "title": "Executive Pitch", "body": "Value Proposition & Strategy", "notes": ""},
        {"layout": "title_content", "title": "Market Opportunity", "body": "• Target segment\n• Growth drivers", "notes": ""},
        {"layout": "title_content", "title": "Execution Roadmap", "body": "• Phase 1\n• Phase 2\n• KPIs", "notes": ""},
    ],
    "educational_lesson": [
        {"layout": "title", "title": "Lesson Title", "body": "Learning Outcomes & Prerequisites", "notes": ""},
        {"layout": "title_content", "title": "Key Concept Explained", "body": "• Definition\n• Worked example\n• Common pitfalls", "notes": ""},
        {"layout": "title_content", "title": "Practice Check", "body": "• Quick recap question\n• Summary", "notes": ""},
    ],
    "research": [
        {"layout": "title", "title": "Research Study Title", "body": "Authors & Affiliation", "notes": ""},
        {"layout": "title_content", "title": "Literature & Hypothesis", "body": "• Prior work\n• Research gap", "notes": ""},
        {"layout": "title_content", "title": "Empirical Findings", "body": "• Dataset & method\n• Observed metrics", "notes": ""},
    ],
    "portfolio": [
        {"layout": "title", "title": "Student Portfolio", "body": "Skills, Projects & Achievements", "notes": ""},
        {"layout": "title_content", "title": "Featured Work", "body": "• Project A — Architecture & outcomes\n• Project B — Key contributions", "notes": ""},
    ],
}


def _strip_tags(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def export_word_to_docx_bytes(doc_obj) -> bytes:
    docx = DocxDocument()
    if doc_obj.header_text:
        docx.sections[0].header.paragraphs[0].text = doc_obj.header_text
    if doc_obj.footer_text:
        docx.sections[0].footer.paragraphs[0].text = doc_obj.footer_text

    # Convert headings, list items, and paragraphs faithfully
    blocks = re.findall(r"<(h[1-6]|p|li|blockquote)[^>]*>(.*?)</\1>", doc_obj.content_html or "", flags=re.IGNORECASE | re.DOTALL)
    if not blocks:
        docx.add_heading(doc_obj.title or "Document", level=1)
        plain = _strip_tags(doc_obj.content_html)
        for line in plain.splitlines():
            if line.strip():
                docx.add_paragraph(line.strip())
    else:
        for tag, inner in blocks:
            tag_l = tag.lower()
            text = _strip_tags(re.sub(r"<br\s*/?>", "\n", inner, flags=re.IGNORECASE))
            if not text:
                continue
            if tag_l.startswith("h"):
                level = min(int(tag_l[1]), 4)
                docx.add_heading(text, level=level)
            elif tag_l == "li":
                docx.add_paragraph(text, style="List Bullet")
            else:
                docx.add_paragraph(text)

    buf = io.BytesIO()
    docx.save(buf)
    return buf.getvalue()


def import_docx_to_html(uploaded_file) -> tuple[str, list[str]]:
    """Import basic DOCX structure into sanitized HTML and report any unsupported element notices."""
    docx = DocxDocument(uploaded_file)
    parts = []
    warnings = []
    for para in docx.paragraphs:
        txt = html.escape(para.text or "").strip()
        if not txt:
            continue
        style_name = (para.style.name or "").lower()
        if "heading 1" in style_name:
            parts.append(f"<h1>{txt}</h1>")
        elif "heading 2" in style_name:
            parts.append(f"<h2>{txt}</h2>")
        elif "heading 3" in style_name:
            parts.append(f"<h3>{txt}</h3>")
        elif "list" in style_name:
            parts.append(f"<ul><li>{txt}</li></ul>")
        else:
            parts.append(f"<p>{txt}</p>")

    if docx.tables:
        for tbl in docx.tables:
            rows_html = []
            for row in tbl.rows:
                cells = "".join(f"<td>{html.escape(c.text.strip())}</td>" for c in row.cells)
                rows_html.append(f"<tr>{cells}</tr>")
            parts.append(f"<table><tbody>{''.join(rows_html)}</tbody></table>")
        warnings.append("Complex table borders/widths are simplified to standard HTML tables.")

    if docx.inline_shapes:
        warnings.append("Embedded shapes/charts inside DOCX are not imported into the rich text editor.")

    return sanitize_html("".join(parts)), warnings


def export_word_to_pdf_bytes(doc_obj) -> bytes:
    page_size = LETTER if doc_obj.page_size == "LETTER" else A4
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(buf, pagesize=page_size, title=doc_obj.title)
    styles = getSampleStyleSheet()
    story = [Paragraph(html.escape(doc_obj.title or "Document"), styles["Title"]), Spacer(1, 10)]

    blocks = re.findall(r"<(h[1-6]|p|li|blockquote)[^>]*>(.*?)</\1>", doc_obj.content_html or "", flags=re.IGNORECASE | re.DOTALL)
    if not blocks:
        for line in _strip_tags(doc_obj.content_html).splitlines():
            if line.strip():
                story.append(Paragraph(html.escape(line.strip()), styles["Normal"]))
                story.append(Spacer(1, 6))
    else:
        for tag, inner in blocks:
            txt = html.escape(_strip_tags(inner))
            if not txt:
                continue
            tag_l = tag.lower()
            if tag_l == "h1":
                story.append(Paragraph(txt, styles["Heading1"]))
            elif tag_l in ("h2", "h3", "h4"):
                story.append(Paragraph(txt, styles["Heading2"]))
            elif tag_l == "li":
                story.append(Paragraph(f"• {txt}", styles["Normal"]))
            else:
                story.append(Paragraph(txt, styles["Normal"]))
            story.append(Spacer(1, 6))

    pdf.build(story)
    return buf.getvalue()


def export_workbook_to_xlsx_bytes(workbook_obj) -> bytes:
    from .formula_engine import parse_cell_ref

    wb = Workbook()
    # remove default sheet if we have sheets
    sheets = workbook_obj.sheets or [{"name": "Sheet1", "cells": {}}]
    default_ws = wb.active
    for idx, sheet in enumerate(sheets):
        ws = default_ws if idx == 0 else wb.create_sheet()
        ws.title = (sheet.get("name") or f"Sheet{idx + 1}")[:31]
        cells = sheet.get("cells") or {}
        for ref, cell_data in cells.items():
            try:
                r, c = parse_cell_ref(ref)
            except Exception:
                continue
            raw = cell_data.get("raw", "") if isinstance(cell_data, dict) else str(cell_data)
            if raw != "" and not str(raw).startswith("="):
                try:
                    num = float(raw)
                    raw = int(num) if num.is_integer() else num
                except (TypeError, ValueError):
                    pass
            ws.cell(row=r + 1, column=c + 1, value=raw)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_sheet_to_csv_bytes(sheet_data: dict) -> bytes:
    from .formula_engine import evaluate_sheet, index_to_col_letters, parse_cell_ref

    cells = sheet_data.get("cells") or {}
    evaluated = evaluate_sheet(cells)
    max_r, max_c = 0, 0
    coords = {}
    for ref, val in evaluated.items():
        try:
            r, c = parse_cell_ref(ref)
            max_r = max(max_r, r)
            max_c = max(max_c, c)
            coords[(r, c)] = val
        except Exception:
            continue

    buf = io.StringIO()
    writer = csv.writer(buf)
    for r in range(max_r + 1):
        row = [coords.get((r, c), "") for c in range(max_c + 1)]
        writer.writerow(row)
    return buf.getvalue().encode("utf-8")


def import_spreadsheet_file(uploaded_file) -> list[dict]:
    from .formula_engine import index_to_col_letters

    name = (uploaded_file.name or "").lower()
    if name.endswith(".csv"):
        text = uploaded_file.read().decode("utf-8", errors="replace")
        reader = csv.reader(io.StringIO(text))
        cells = {}
        for r_idx, row in enumerate(reader):
            if r_idx >= 200:
                break
            for c_idx, val in enumerate(row[:40]):
                if val != "":
                    ref = f"{index_to_col_letters(c_idx)}{r_idx + 1}"
                    cells[ref] = {"raw": val}
        return [{"name": "Sheet1", "cells": cells}]

    wb = load_workbook(uploaded_file, data_only=False)
    sheets = []
    for ws in wb.worksheets[:10]:
        cells = {}
        for r_idx, row in enumerate(ws.iter_rows(max_row=200, max_col=40, values_only=True)):
            for c_idx, val in enumerate(row):
                if val is not None and str(val) != "":
                    ref = f"{index_to_col_letters(c_idx)}{r_idx + 1}"
                    cells[ref] = {"raw": str(val)}
        sheets.append({"name": ws.title, "cells": cells})
    return sheets or [{"name": "Sheet1", "cells": {}}]


def export_presentation_to_pptx_bytes(deck_obj) -> bytes:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    for slide_data in deck_obj.slides or []:
        layout_idx = 0 if slide_data.get("layout") == "title" else 1
        slide = prs.slides.add_slide(prs.slide_layouts[layout_idx])
        if slide.shapes.title:
            slide.shapes.title.text = slide_data.get("title", "")
        if len(slide.placeholders) > 1:
            slide.placeholders[1].text = slide_data.get("body", "")
        if slide_data.get("notes"):
            slide.notes_slide.notes_text_frame.text = slide_data["notes"]

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def export_presentation_to_pdf_bytes(deck_obj) -> bytes:
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(buf, pagesize=landscape(A4), title=deck_obj.title)
    styles = getSampleStyleSheet()
    story = []
    slides = deck_obj.slides or []
    for idx, s in enumerate(slides):
        story.append(Paragraph(html.escape(s.get("title", f"Slide {idx + 1}")), styles["Title"]))
        story.append(Spacer(1, 14))
        for line in (s.get("body") or "").splitlines():
            if line.strip():
                story.append(Paragraph(html.escape(line.strip()), styles["Normal"]))
                story.append(Spacer(1, 8))
        if s.get("notes"):
            story.append(Spacer(1, 16))
            story.append(Paragraph(f"<i>Speaker Notes: {html.escape(s['notes'])}</i>", styles["Normal"]))
        if idx < len(slides) - 1:
            story.append(PageBreak())
    pdf.build(story)
    return buf.getvalue()


def merge_pdfs(files) -> bytes:
    writer = PdfWriter()
    for f in files:
        reader = PdfReader(f)
        for page in reader.pages:
            writer.add_page(page)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def extract_or_rotate_pdf(uploaded_file, pages_spec: str = "", rotate_deg: int = 0) -> bytes:
    reader = PdfReader(uploaded_file)
    total = len(reader.pages)
    if pages_spec.strip():
        indices = []
        for token in pages_spec.split(","):
            token = token.strip()
            if "-" in token:
                a, b = token.split("-", 1)
                start, end = max(1, int(a)), min(total, int(b))
                indices.extend(range(start - 1, end))
            elif token.isdigit():
                p = int(token)
                if 1 <= p <= total:
                    indices.append(p - 1)
    else:
        indices = list(range(total))

    writer = PdfWriter()
    for idx in indices:
        page = reader.pages[idx]
        if rotate_deg in (90, 180, 270):
            page.rotate(rotate_deg)
        writer.add_page(page)

    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def images_to_pdf_bytes(image_files) -> bytes:
    pil_images = []
    for f in image_files:
        img = Image.open(f)
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        pil_images.append(img)
    buf = io.BytesIO()
    if pil_images:
        pil_images[0].save(buf, format="PDF", save_all=True, append_images=pil_images[1:])
    return buf.getvalue()
