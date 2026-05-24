from __future__ import annotations

from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.schemas import AnalysisResponse


def render_markdown(response: AnalysisResponse) -> str:
    analysis = response.analysis
    lines = [
        f"# ClauseVault Summary: {analysis.title}",
        "",
        "## Executive Summary",
        analysis.executive_summary,
        "",
        "## Obligations",
    ]
    for item in analysis.obligations:
        lines.append(f"- **{item.title}** ({item.type}, {item.risk_level})")
        lines.append(f"  - Responsible party: {item.responsible_party}")
        lines.append(f"  - Due date: {item.due_date}")
        lines.append(f"  - Source: {item.citation}")
    lines.append("")
    lines.append("## Payment Terms")
    for item in analysis.payment_terms:
        lines.append(f"- **{item.title}**")
        lines.append(f"  - Amount/rate: {item.amount_or_rate}")
        lines.append(f"  - Due date: {item.due_date}")
        lines.append(f"  - Trigger: {item.invoice_trigger}")
        lines.append(f"  - Source: {item.citation}")
    lines.append("")
    lines.append("## Renewal / Termination")
    for item in analysis.renewal_terms:
        lines.append(f"- **{item.title}**")
        lines.append(f"  - Notice: {item.notice_period}")
        lines.append(f"  - Source: {item.citation}")
    lines.append("")
    lines.append("## Risks")
    for item in analysis.risks:
        lines.append(f"- **{item.title}** ({item.severity})")
        lines.append(f"  - Why it matters: {item.why_it_matters}")
        lines.append(f"  - Suggested action: {item.suggested_action}")
        lines.append(f"  - Source: {item.citation}")
    lines.append("")
    lines.append("## Follow-Up Questions")
    lines.extend(f"- {question}" for question in analysis.follow_up_questions)
    lines.append("")
    lines.append("## Retrieved Context")
    lines.extend(f"- {chunk.citation} score={chunk.score}: {chunk.text[:180]}..." for chunk in response.retrieved_context)
    return "\n".join(lines).strip() + "\n"


def render_pdf(response: AnalysisResponse) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title=f"ClauseVault Summary - {response.analysis.title}")
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"ClauseVault Summary: {response.analysis.title}", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Executive Summary", styles["Heading2"]),
        Paragraph(response.analysis.executive_summary, styles["BodyText"]),
        Spacer(1, 10),
        Paragraph("Obligations", styles["Heading2"]),
    ]
    for item in response.analysis.obligations:
        story.append(Paragraph(f"{item.id}: {item.title} ({item.type}, {item.risk_level})", styles["Heading3"]))
        story.append(Paragraph(f"Responsible: {item.responsible_party} | Due: {item.due_date} | Source: {item.citation}", styles["BodyText"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Risks", styles["Heading2"]))
    for item in response.analysis.risks:
        story.append(Paragraph(f"{item.title} ({item.severity})", styles["Heading3"]))
        story.append(Paragraph(item.why_it_matters, styles["BodyText"]))
    doc.build(story)
    return buffer.getvalue()
