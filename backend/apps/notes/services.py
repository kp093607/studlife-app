import re
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def html_to_plain_text(html_content: str) -> str:
    if not html_content:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", html_content, flags=re.IGNORECASE)
    text = re.sub(r"</(p|div|li|h[1-6]|tr)>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def export_note_to_pdf_bytes(note) -> bytes:
    """Render a Smart Note cleanly into a PDF document using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=note.title)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(note.title or "Untitled Note", styles["Title"]),
        Spacer(1, 8),
    ]
    if note.subject_name:
        story.append(Paragraph(f"Subject: {note.subject_name}", styles["Italic"]))
        story.append(Spacer(1, 12))

    plain = note.plain_text or html_to_plain_text(note.content_html)
    for line in plain.splitlines():
        safe_line = (
            line.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        if safe_line.strip():
            story.append(Paragraph(safe_line, styles["Normal"]))
            story.append(Spacer(1, 6))

    doc.build(story)
    return buffer.getvalue()
