"""ReportLab PDF exporter for Monday Morning Executive Intelligence Briefs."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def export_brief_to_pdf(structured_payload: Dict[str, Any], output_path: Path) -> Path:
    """Render a structured Monday Morning Brief dictionary into a clean PDF report."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BriefTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#1E1B4B"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "BriefSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12.5,
        textColor=colors.HexColor("#6D28D9"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BriefBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        "MetaText",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=4,
    )

    story: List[Any] = []
    story.append(Paragraph(escape(f"{structured_payload['company_name']} — Monday Morning Executive Brief"), title_style))
    story.append(
        Paragraph(
            escape(
                f"Industry: {structured_payload['industry']} | Period: {structured_payload['period_label']} | Website: {structured_payload['website']}"
            ),
            subtitle_style,
        )
    )

    sec = structured_payload["sections"]

    story.append(Paragraph("1. Executive Summary", h2_style))
    story.append(Paragraph(escape(sec["1_executive_summary"]), body_style))

    def _add_signal_section(heading: str, items: List[Dict[str, Any]], empty_msg: str) -> None:
        story.append(Paragraph(heading, h2_style))
        if not items:
            story.append(Paragraph(escape(empty_msg), meta_style))
            return
        for item in items[:5]:
            story.append(
                Paragraph(
                    f"<b>{escape(item['title'])}</b> ({escape(item['priority_tier'])} • {item['total_score']}/100)",
                    body_style,
                )
            )
            story.append(
                Paragraph(
                    escape(
                        f"Source: {item['original_source']} | URL: {item['direct_url']} | "
                        f"Published: {item['publication_date']} | Discovered: {item['discovery_date']} | "
                        f"Verification: {item['verification_status']}"
                    ),
                    meta_style,
                )
            )
            story.append(Paragraph(f"<b>Evidence:</b> \"{escape(item['evidence_snippet'])}\"", body_style))
            story.append(Paragraph(f"<b>Impact:</b> {escape(item['business_impact'])}", body_style))
            story.append(Paragraph(f"<b>Recommended Action:</b> {escape(item['recommended_action'])}", body_style))
            story.append(Spacer(1, 4))

    _add_signal_section("2. Customer Signals", sec["2_customer_signals"], "No meaningful customer signals collected.")
    _add_signal_section("3. Competitor Intelligence", sec["3_competitor_intelligence"], "No meaningful competitor signals collected.")
    _add_signal_section("4. Market Intelligence", sec["4_market_intelligence"], "No meaningful market signals collected.")
    _add_signal_section("5. Internal Business Intelligence", sec["5_internal_intelligence"], "No internal documents analyzed.")

    story.append(Paragraph("6. Opportunities Identified", h2_style))
    story.append(Paragraph(escape(sec["6_opportunities"]["note"]), meta_style))
    for item in sec["6_opportunities"]["items"]:
        story.append(Paragraph(f"• <b>{escape(item['title'])}</b> — {escape(item['recommended_action'])} ({escape(item['direct_url'])})", body_style))

    _add_signal_section("7. Risks & Threats", sec["7_risks_and_threats"], "No active threat signals observed.")

    story.append(Paragraph("8. Recommended Actions for This Week", h2_style))
    if sec["8_recommended_actions"]:
        rows = [["Priority", "Recommended Action", "Source URL"]]
        for act in sec["8_recommended_actions"]:
            rows.append([
                Paragraph(escape(act["priority"]), meta_style),
                Paragraph(escape(act["action_title"]), meta_style),
                Paragraph(escape(act["source_url"][:60]), meta_style),
            ])
        table = Table(rows, colWidths=[0.9 * inch, 3.8 * inch, 2.3 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F5F3FF")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#5B21B6")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(table)
    else:
        story.append(Paragraph("No recommended actions generated yet.", meta_style))

    story.append(Paragraph("9. What We Should Watch", h2_style))
    for w in sec["9_watchlist"]:
        story.append(Paragraph(f"• {escape(w)}", body_style))

    story.append(Paragraph("10. Source Appendix", h2_style))
    if sec["10_source_appendix"]:
        for src in sec["10_source_appendix"]:
            story.append(
                Paragraph(
                    escape(f"[{src['category']}] {src['source_name']} — {src['url']} ({src['verification_status']})"),
                    meta_style,
                )
            )
    else:
        story.append(Paragraph("No sources referenced in this brief.", meta_style))

    doc.build(story)
    return output_path
