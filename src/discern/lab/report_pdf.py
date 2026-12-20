"""One-page-style lab report as a PDF, made offline with ReportLab (D034, R3).

English only for now (Telugu and Hindi belong to R5, which needs its own fonts). Text is written to the PDF
uncompressed, so the file can be searched and checked in tests. Characters the built-in font cannot draw are shown
as "?" instead of failing."""
from __future__ import annotations

import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing
from reportlab.graphics.shapes import Path as DrawPath
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

WARNING_TEXT = {
    "NOVEL_VARIANT": "A variant here has not been seen in the study data, so there is no evidence to base a call on.",
    "LOW_EVIDENCE": "A variant here has fewer than 10 recorded carriers, so its evidence is thin.",
    "MINOR_ALLELE_ONLY": "Every contributing variant has read support under 90%.",
    "HETERORESISTANCE_SUBCLONAL": "A variant is present in only part of the reads (10% to under 75%), so the sample may be a mixture.",
    "MODEL_DISAGREES": "The statistical model's probability disagrees strongly with the catalogue call. Check with the laboratory test.",
    "NULL_CALL": "At least one position could not be read (a null call) and was ignored.",
    "PUMP_DAMAGE_MODIFIER": "Variants were found in both Rv0678 and the pump gene mmpL5.",
    "NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE": "No variant was found in the core genes. About 1 in 6 resistant isolates carry none, so this does not rule out resistance.",
    "LOF_EXPERT_RULE": "Resistant by rule: a frameshift or stop in Rv0678 or pepQ, not isolates that carry this exact variant. Confirm with the laboratory test.",
    "EPISTATIC_PUMP_INACTIVATION": "A pump gene (mmpL5 or mmpS5) is broken, which can cancel resistance, so the call was referred to the laboratory.",
    "VCF_VARIANT_NEEDS_REVIEW": "A variant in a target gene could not be named safely from the VCF and was not scored.",
    "AMBIGUOUS_VARIANT_REPRESENTATION": "A variant can be written in more than one way, so it was referred for review.",
    "CATALOGUE_EVALUATION_FAILED": "The catalogue could not evaluate a variant, so the call was referred to the laboratory.",
    "INVESTIGATIONAL_MODIFIER": "A change in mmpS5 was found. Its effect is investigational and is not scored.",
}
MARK_SVG = Path(__file__).resolve().parent.parent / "ui" / "static" / "discern-mark.svg"
_NUMBER = re.compile(r"-?\d*\.?\d+")


def _mark(height: float) -> Drawing | None:
    """The Discern mark as a vector drawing, read from the same SVG the web pages use.

    The SVG holds absolute M, L and C commands only, so a few lines of parsing are enough and no SVG library is needed.
    Returns None if the file is missing, so a report is never blocked by its logo."""
    try:
        svg = MARK_SVG.read_text(encoding="utf-8")
        _, _, vw, vh = (float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split())  # type: ignore[union-attr]
        scale = height / vh
        drawing = Drawing(vw * scale, height)
        for fill, d in re.findall(r'<path fill="(#[0-9A-Fa-f]{6})" d="([^"]+)"', svg):
            path = DrawPath(fillColor=colors.HexColor(fill), strokeColor=None)
            for command, args in re.findall(r"([MLC])([^MLC]*)", d):
                nums = [float(n) for n in _NUMBER.findall(args)]
                points = [(nums[i] * scale, (vh - nums[i + 1]) * scale) for i in range(0, len(nums) - 1, 2)]
                if command == "M":
                    path.moveTo(*points[0])
                    for x, y in points[1:]:
                        path.lineTo(x, y)
                elif command == "L":
                    for x, y in points:
                        path.lineTo(x, y)
                else:
                    for i in range(0, len(points) - 2, 3):
                        path.curveTo(*points[i], *points[i + 1], *points[i + 2])
            path.closePath()
            drawing.add(path)
        return drawing
    except (OSError, AttributeError, ValueError, IndexError):
        return None


DISCLAIMER = ("Research use only. This report is not a diagnosis and gives no treatment advice. "
              "Resistance calls from sequencing must be confirmed by the laboratory test.")


def clean(value: object) -> str:
    """Text safe for the built-in font and for ReportLab's markup."""
    text = "" if value is None else str(value)
    return escape(text.encode("cp1252", "replace").decode("cp1252"))


def _pct(value: float | None, digits: int = 1) -> str:
    return "n/a" if value is None else f"{100 * float(value):.{digits}f}%"


def _table(rows: list[list], widths: list[float], header: bool = True) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [("FONTSIZE", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b8c0c8")),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8edf2")), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    table.setStyle(TableStyle(style))
    return table


def build_report(view: dict, *, banner: str, generated_by: str, role: str, generated_at: str,
                 ppv: float, npv: float) -> bytes:
    """`view` is service.sample_view(...). Returns the PDF bytes."""
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9, leading=12)
    small = ParagraphStyle("small", parent=body, fontSize=7.5, leading=9.5, textColor=colors.HexColor("#444444"))
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=3)
    cell = ParagraphStyle("cell", parent=body, fontSize=8, leading=10)
    banner_style = ParagraphStyle("banner", parent=body, fontSize=8.5, backColor=colors.HexColor("#fff4d6"),
                                  borderPadding=5, spaceAfter=6)

    def P(text: object, style: ParagraphStyle = cell) -> Paragraph:
        return Paragraph(clean(text), style)

    decision = view["decision"]
    status_text = {"pending": "Not yet reviewed", "accepted": "Accepted by reviewer", "overridden": "Overridden by reviewer"}
    title = ParagraphStyle("title", parent=styles["Title"], alignment=0, spaceAfter=0)
    mark = _mark(13 * mm)
    header = (Table([[mark, Paragraph("Discern bedaquiline resistance report", title)]], colWidths=[18 * mm, 152 * mm],
                    style=TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                      ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 0)]))
              if mark else Paragraph("Discern bedaquiline resistance report", styles["Title"]))
    story: list = [
        header,
        Paragraph(clean(banner), banner_style),
        _table([
            [P("Sample ID"), P(view["sample_id"]), P("Assay"), P(view["assay"])],
            [P("Patient ID"), P(view.get("patient_id") or "not given"), P("Scored"), P(view["scored_at"])],
            [P("Stored by"), P(view["created_by"]), P("Report made"), P(generated_at)],
        ], [26 * mm, 55 * mm, 26 * mm, 63 * mm], header=False),
        Paragraph("Call", h2),
        _table([
            [P("System call (catalogue)"), P(f"{view['call_label']} ({view['call']})")],
            [P("Review status"), P(status_text[decision["status"]])],
            [P("Final call"), P(f"{decision['final_label']} ({decision['final_call']})")],
        ] + ([[P("Reviewer"), P(f"{decision['decided_by']} on {decision['decided_at']}")],
              [P("Reason given"), P(decision["reason"])]] if decision["status"] != "pending" else []),
            [48 * mm, 122 * mm], header=False),
    ]
    if view["rule_variants"]:
        story.append(Paragraph(clean("The system call is Resistant by rule (frameshift or stop in Rv0678 or pepQ): "
                                     + ", ".join(view["rule_variants"])), small))

    story.append(Paragraph("What the call is based on", h2))
    evidence = {card["variant"]: card for card in view["evidence"]}
    rows = [[P("Variant"), P("Read fraction"), P("Variant call"), P("Role in the call"), P("Carriers"), P("Resistant"), P("95% range")]]
    for v in view["variants"] or []:
        card = evidence.get(v["variant"], {})
        carriers = card.get("n_carriers") or 0
        rows.append([P(v["variant"]), P(_pct(v["frs"], 0)), P(v["call"]), P(v["role"].replace("_", " ") or "not scored"),
                     P(carriers if carriers else "none (novel)"),
                     P(f"{card.get('n_resistant', 0)} ({_pct(card.get('pct_resistant'))})" if carriers else "n/a"),
                     P(f"{_pct(card.get('ci95_low'))} to {_pct(card.get('ci95_high'))}" if carriers else "n/a")])
    if len(rows) == 1:
        rows.append([P("No variant reported in the five genes"), "", "", "", "", "", ""])
    story.append(_table(rows, [44 * mm, 18 * mm, 16 * mm, 32 * mm, 20 * mm, 22 * mm, 22 * mm]))
    story.append(Paragraph("Carriers and resistant counts come from the study data (CRyPTIC and NICD). "
                           "The NICD source is enriched for resistance, so read counts per source on the result page.", small))

    story.append(Paragraph("Probability and what it means", h2))
    story.append(Paragraph(clean(
        f"Probability of resistance at a laboratory prevalence of {_pct(view['prevalence'])}: {_pct(view['probability'])}. "
        f"At this prevalence, a Resistant call is right about {_pct(ppv, 0)} of the time and a Susceptible call about "
        f"{_pct(npv, 1)} of the time (cross-validated catalogue figures). The prevalence is a placeholder: "
        "each laboratory should use its own."), body))

    story.append(Paragraph("Warnings", h2))
    if view["warnings"]:
        for code in view["warnings"]:
            story.append(Paragraph(clean(f"- {WARNING_TEXT.get(code, code.replace('_', ' ').capitalize())}"), body))
    else:
        story.append(Paragraph("None.", body))
    if view["clinical_reflex"]:
        story.append(Paragraph("Notes for the laboratory", h2))
        for note in view["clinical_reflex"]:
            story.append(Paragraph(clean(f"- {note}"), body))

    story.append(Paragraph("Review history", h2))
    if view["reviews"]:
        rows = [[P("When"), P("Reviewer"), P("Decision"), P("Final call"), P("Reason")]]
        rows += [[P(r["ts"]), P(f"{r['reviewer']} ({r['role']})"), P(r["decision"]), P(r["final_call"]), P(r["reason"])]
                 for r in view["reviews"]]
        story.append(_table(rows, [34 * mm, 34 * mm, 18 * mm, 16 * mm, 68 * mm]))
    else:
        story.append(Paragraph("No review yet.", body))

    versions = view["versions"]
    story += [Spacer(1, 6),
              Paragraph(clean(f"Catalogue {versions.get('catalogue')} | model {versions.get('model_variant')} | "
                              f"data manifest {versions.get('data_manifest_sha256')} | made by {generated_by} ({role})"), small),
              Paragraph(clean(DISCLAIMER), small)]

    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                      title=f"Discern report {view['sample_id']}", author="Discern (research use)",
                      pageCompression=0).build(story)
    return buffer.getvalue()
