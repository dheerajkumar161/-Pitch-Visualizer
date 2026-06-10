import io
import os
from reportlab.platypus import SimpleDocTemplate, Paragraph, Image, Spacer
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch


def build_json_payload(storyboard_data: dict) -> dict:
    return storyboard_data


def build_pdf_bytes(storyboard_data: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    story = []

    header = storyboard_data.get("summary", {}).get("summary_sentence", "Storyboard Summary")
    story.append(Paragraph(header, styles["Heading1"]))
    story.append(Spacer(1, 12))

    takeaways = storyboard_data.get("summary", {}).get("takeaways", [])
    for takeaway in takeaways:
        story.append(Paragraph(f"• {takeaway}", styles["Normal"]))
    story.append(Spacer(1, 18))

    for scene in storyboard_data.get("scenes", []):
        story.append(Paragraph(scene.get("title", "Scene"), styles["Heading2"]))
        story.append(Paragraph(scene.get("text", ""), styles["Normal"]))
        story.append(Spacer(1, 8))
        image_path = scene.get("image_path", "")
        if image_path:
            stripped = image_path.lstrip("/")
            local_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", stripped))
            if os.path.exists(local_path):
                story.append(Image(local_path, width=6.5 * inch, height=3.5 * inch))
                story.append(Spacer(1, 12))

        director = scene.get("director_notes", {})
        if director:
            story.append(Paragraph("Director Notes:", styles["Heading3"]))
            for label, value in director.items():
                story.append(Paragraph(f"{label}: {value}", styles["Normal"]))
            story.append(Spacer(1, 12))

    summary = storyboard_data.get("summary", {})
    story.append(Paragraph("Executive Summary", styles["Heading2"]))
    story.append(Paragraph(summary.get("summary_sentence", ""), styles["Normal"]))
    story.append(Spacer(1, 12))

    scores = storyboard_data.get("scores", [])
    for score in scores:
        story.append(Paragraph(f"{score['label']}: {score['score']} - {score['explanation']}", styles["Normal"]))
        story.append(Spacer(1, 6))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
