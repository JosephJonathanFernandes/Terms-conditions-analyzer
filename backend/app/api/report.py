"""Report export endpoints (PDF, TXT, JSON).

The PDF is a self-contained Decision Brief: grade, top concerns, action plan,
deadlines, money terms, rights, and the evidence clause table.
"""

import io
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.api.deps import get_optional_user
from app.models.user import User
from app.services import analysis_service

router = APIRouter()


def _load_report(analysis_id: int, current_user: Optional[User]) -> dict:
    try:
        return analysis_service.get_report(
            analysis_id, owner_id=current_user.id if current_user else None
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/report/{analysis_id}/pdf", tags=["report"])
async def report_pdf(
    analysis_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    report = _load_report(analysis_id, current_user)
    pdf = _build_pdf(report, analysis_id)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=clauseclear_brief_{analysis_id}.pdf"
        },
    )


@router.get("/report/{analysis_id}/txt", tags=["report"])
async def report_txt(
    analysis_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    report = _load_report(analysis_id, current_user)
    text = _build_text(report)
    return Response(
        content=text.encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename=clauseclear_brief_{analysis_id}.txt"
        },
    )


@router.get("/report/{analysis_id}/json", tags=["report"])
async def report_json(
    analysis_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    report = _load_report(analysis_id, current_user)
    return Response(
        content=json.dumps(report, indent=2, ensure_ascii=False).encode("utf-8"),
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=clauseclear_brief_{analysis_id}.json"
        },
    )


def _build_text(report: dict) -> str:
    brief = report.get("brief") or {}
    document = report.get("document") or {}
    lines = [
        "ClauseClear Decision Brief",
        "=" * 64,
        f"Document: {document.get('filename', 'Unknown')}",
        f"Source: {document.get('source_type', 'unknown')}",
        f"Grade: {brief.get('grade', '-')} ({brief.get('score', '-')}/100)",
        f"Verdict: {brief.get('verdict', '-')}",
        "",
        brief.get("headline", ""),
        "",
        "Top concerns",
        "-" * 64,
    ]
    for concern in brief.get("top_concerns") or []:
        lines.append(f"[{concern.get('risk_level')}] {concern.get('label')}")
        lines.append(f"  Quote: {concern.get('quote')}")
        lines.append(f"  Why: {concern.get('why_it_matters')}")
        lines.append(f"  Do: {concern.get('recommended_action')}")
        lines.append("")

    lines.extend(["Action plan", "-" * 64])
    for action in brief.get("actions") or []:
        deadline = action.get("deadline")
        suffix = f" (deadline: {deadline.get('label')} - {deadline.get('value')})" if deadline else ""
        lines.append(f"[{action.get('priority', '').upper()}] {action.get('title')}: {action.get('detail')}{suffix}")
    lines.append("")

    if brief.get("deadlines"):
        lines.extend(["Dates and deadlines", "-" * 64])
        for deadline in brief["deadlines"]:
            lines.append(f"{deadline.get('label')}: {deadline.get('value')} - {deadline.get('context')}")
        lines.append("")

    if brief.get("money_terms"):
        lines.extend(["Money terms", "-" * 64])
        for term in brief["money_terms"]:
            lines.append(f"{term.get('value')}: {term.get('context')}")
        lines.append("")

    if brief.get("questions_to_ask"):
        lines.extend(["Questions to ask", "-" * 64])
        for question in brief["questions_to_ask"]:
            lines.append(f"- {question}")
        lines.append("")

    if brief.get("rights", {}).get("items"):
        lines.extend(["Your data rights", "-" * 64])
        for item in brief["rights"]["items"]:
            lines.append(f"- {item.get('right')} ({item.get('basis')})")
        lines.append("")

    if brief.get("positives"):
        lines.extend(["What looks reasonable", "-" * 64])
        for positive in brief["positives"]:
            lines.append(f"- {positive}")
        lines.append("")

    lines.extend(
        [
            "Evidence table",
            "-" * 64,
        ]
    )
    for clause in report.get("clauses") or []:
        lines.append(f"[{clause.get('risk_level')}] {clause.get('category')} — {clause.get('source_location')}")
        lines.append(f"  {clause.get('original_text')}")
        lines.append("")

    lines.extend(
        [
            "-" * 64,
            report.get("disclaimer", ""),
            "",
        ]
    )
    return "\n".join(lines)


def _build_pdf(report: dict, analysis_id: int) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            PageBreak,
            Table,
            TableStyle,
        )
        from reportlab.lib import colors
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="PDF generation requires reportlab. Install with: pip install reportlab",
        )

    brief = report.get("brief") or {}
    document = report.get("document") or {}
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title=f"ClauseClear Decision Brief {analysis_id}",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Tiny", parent=styles["Normal"], fontSize=7, leading=9, textColor=colors.grey))
    styles.add(ParagraphStyle(name="Quote", parent=styles["Normal"], fontSize=8, leading=11, leftIndent=10, textColor=colors.HexColor("#334155")))
    styles.add(ParagraphStyle(name="Meta", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#475569")))

    story = []
    story.append(Paragraph("ClauseClear Decision Brief", styles["Title"]))
    story.append(Paragraph(f"Document: {_esc(document.get('filename', 'Unknown'))}", styles["Meta"]))
    story.append(Paragraph(f"Source: {_esc(document.get('source_type', 'unknown'))}", styles["Meta"]))
    story.append(Spacer(1, 10))

    grade = brief.get("grade", "-")
    score = brief.get("score", "-")
    verdict = _esc(brief.get("verdict", ""))
    story.append(Paragraph(f"Grade {grade} &nbsp;&nbsp; {score}/100 &nbsp;&nbsp; {verdict}", styles["Heading2"]))
    story.append(Paragraph(_esc(brief.get("headline", "")), styles["Normal"]))
    story.append(Spacer(1, 12))

    if brief.get("top_concerns"):
        story.append(Paragraph("Top concerns", styles["Heading2"]))
        for concern in brief["top_concerns"]:
            story.append(Paragraph(f"<b>{_esc(concern.get('label'))}</b> — {_esc(concern.get('risk_level'))}", styles["Normal"]))
            story.append(Paragraph(f"“{_esc(concern.get('quote'))}”", styles["Quote"]))
            story.append(Paragraph(_esc(concern.get("why_it_matters", "")), styles["Normal"]))
            story.append(Paragraph(f"<b>What to do:</b> {_esc(concern.get('recommended_action', ''))}", styles["Normal"]))
            story.append(Spacer(1, 7))

    if brief.get("actions"):
        story.append(PageBreak())
        story.append(Paragraph("Action plan", styles["Heading2"]))
        for action in brief["actions"]:
            deadline = action.get("deadline")
            suffix = f" <i>({_esc(deadline.get('label'))}: {_esc(deadline.get('value'))})</i>" if deadline else ""
            story.append(Paragraph(f"<b>[{_esc(action.get('priority', '').upper())}] {_esc(action.get('title'))}</b>{suffix}", styles["Normal"]))
            story.append(Paragraph(_esc(action.get("detail", "")), styles["Meta"]))
            story.append(Spacer(1, 6))

    if brief.get("deadlines"):
        story.append(Paragraph("Dates and deadlines", styles["Heading2"]))
        for deadline in brief["deadlines"]:
            story.append(Paragraph(f"<b>{_esc(deadline.get('label'))}:</b> {_esc(deadline.get('value'))} — {_esc(deadline.get('context'))}", styles["Meta"]))
        story.append(Spacer(1, 8))

    if brief.get("money_terms"):
        story.append(Paragraph("Money terms", styles["Heading2"]))
        for term in brief["money_terms"]:
            story.append(Paragraph(f"<b>{_esc(term.get('value'))}</b> — {_esc(term.get('context'))}", styles["Meta"]))
        story.append(Spacer(1, 8))

    if brief.get("questions_to_ask"):
        story.append(Paragraph("Questions to ask the company", styles["Heading2"]))
        for question in brief["questions_to_ask"]:
            story.append(Paragraph(f"• {_esc(question)}", styles["Normal"]))
        story.append(Spacer(1, 8))

    if brief.get("rights", {}).get("items"):
        story.append(Paragraph("Your data rights", styles["Heading2"]))
        for item in brief["rights"]["items"]:
            story.append(Paragraph(f"• <b>{_esc(item.get('right'))}</b> — {_esc(item.get('basis'))}", styles["Normal"]))
        story.append(Spacer(1, 8))

    if brief.get("positives"):
        story.append(Paragraph("What looks reasonable", styles["Heading2"]))
        for positive in brief["positives"]:
            story.append(Paragraph(f"• {_esc(positive)}", styles["Normal"]))

    story.append(PageBreak())
    story.append(Paragraph("Evidence table", styles["Heading2"]))
    data = [["Risk", "Category", "Clause (excerpt)"]]
    for clause in report.get("clauses") or []:
        data.append(
            [
                Paragraph(_esc(clause.get("risk_level", "")), styles["Tiny"]),
                Paragraph(_esc(clause.get("category", "").replace("_", " ")), styles["Tiny"]),
                Paragraph(_esc(_clip(clause.get("original_text", ""), 260)), styles["Tiny"]),
            ]
        )
    table = Table(data, colWidths=[0.55 * inch, 1.2 * inch, 5.2 * inch], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 12))
    story.append(Paragraph(_esc(report.get("disclaimer", "")), styles["Meta"]))

    doc.build(story)
    return buf.getvalue()


def _esc(value) -> str:
    if value is None:
        return ""
    text = str(value)
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _clip(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"
