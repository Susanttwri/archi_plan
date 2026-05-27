# backend/utils/pdf_generator.py
# Purpose: PDF report generation with floor plan, cost, and Vastu analysis
# Author: ArchVastu Team | Date: 2026-05-27

"""Generate PDF design reports using ReportLab."""

from __future__ import annotations

import io
import os
from datetime import datetime
from typing import Optional

from models.schemas import CostBreakdown, ExtractedConstraints, VastuReport

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def generate_pdf_report(
    constraints: ExtractedConstraints,
    vastu: VastuReport,
    cost: CostBreakdown,
    svg_snippet: Optional[str] = None,
    output_path: Optional[str] = None,
) -> bytes:
    """
    Generate PDF report bytes with project summary.

    Args:
        constraints: Extracted constraints
        vastu: Vastu analysis report
        cost: Cost breakdown
        svg_snippet: Optional SVG (not embedded if ReportLab only)
        output_path: Optional file path to write

    Returns:
        PDF file as bytes

    Raises:
        ImportError: If reportlab is not installed
    """
    if not REPORTLAB_AVAILABLE:
        raise ImportError(
            "reportlab is not installed. Run: pip install reportlab"
        )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer or output_path, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>ArchVastu AI — Design Report</b>", styles["Title"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}", styles["Normal"]))
    story.append(Spacer(1, 0.3 * inch))

    story.append(Paragraph("<b>Project Summary</b>", styles["Heading2"]))
    summary_data = [
        ["BHK", constraints.bhk_label],
        ["Bedrooms", str(constraints.bedrooms)],
        ["Bathrooms", str(constraints.bathrooms)],
        ["Area", f"{constraints.total_area_sqft or 'N/A'} sqft"],
        ["Orientation", constraints.orientation or "N/A"],
        ["Style", constraints.style],
    ]
    t = Table(summary_data, colWidths=[2 * inch, 4 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#c8a96e")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.3 * inch))

    story.append(Paragraph("<b>Vastu Analysis</b>", styles["Heading2"]))
    story.append(Paragraph(f"Score: {vastu.overall_score}/100 — {vastu.grade}", styles["Normal"]))
    for v in vastu.violations[:5]:
        story.append(Paragraph(f"• {v}", styles["Normal"]))
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph("<b>Cost Estimate</b>", styles["Heading2"]))
    story.append(Paragraph(f"Total: {cost.grand_total_formatted}", styles["Normal"]))
    story.append(Paragraph(f"EMI: {cost.emi_formatted}", styles["Normal"]))

    doc.build(story)
    pdf_bytes = buffer.getvalue()

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)

    return pdf_bytes
