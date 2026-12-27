import os
import re
import logging
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Image,
    Preformatted,
    HRFlowable,
    KeepTogether,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def get_value(obj, key, default=None):
    """Read a field from either a dictionary or an object."""
    if isinstance(obj, dict):
        return obj.get(key, default)

    return getattr(obj, key, default)


def resolve_image_path(path):
    """Resolve CFG image paths relative to the project root."""
    if not path:
        return None

    image_path = Path(str(path))

    if not image_path.is_absolute():
        image_path = PROJECT_ROOT / image_path

    if image_path.exists() and image_path.is_file():
        return image_path

    return None


def create_styles():
    """Create consistent PDF styles."""
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=29,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#5425A8"),
        spaceAfter=12,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading1"],
        fontSize=15,
        leading=20,
        textColor=colors.HexColor("#5425A8"),
        spaceBefore=15,
        spaceAfter=9,
        keepWithNext=True,
    ))

    styles.add(ParagraphStyle(
        name="SubHeading",
        parent=styles["Heading2"],
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#333333"),
        spaceBefore=9,
        spaceAfter=5,
        keepWithNext=True,
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=15,
        spaceAfter=7,
    ))

    styles.add(ParagraphStyle(
        name="CodeBlock",
        fontName="Courier",
        fontSize=7.5,
        leading=10,
        leftIndent=8,
        rightIndent=8,
        backColor=colors.HexColor("#F1EFF8"),
        borderPadding=8,
        spaceBefore=5,
        spaceAfter=10,
    ))

    styles.add(ParagraphStyle(
        name="ImageCaption",
        parent=styles["Normal"],
        fontSize=9,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#666666"),
        spaceAfter=8,
    ))

    return styles


def add_header_footer(canvas, doc):
    """Add page numbers and document branding."""
    canvas.saveState()

    width, height = A4

    if doc.page > 1:
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.drawString(
            20 * mm,
            height - 12 * mm,
            "D*CODE | Python Code Analysis"
        )

        canvas.setStrokeColor(colors.HexColor("#DDD6EF"))
        canvas.line(
            20 * mm,
            height - 15 * mm,
            width - 20 * mm,
            height - 15 * mm,
        )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawCentredString(
        width / 2,
        10 * mm,
        f"Page {doc.page}"
    )

    canvas.restoreState()


def add_image(story, item, styles):
    """Add an image to the PDF if its file exists."""
    image_path = resolve_image_path(get_value(item, "path"))

    if image_path is None:
        story.append(Paragraph(
            "CFG image could not be located.",
            styles["ReportBody"]
        ))
        return

    try:
        image = Image(str(image_path))

        max_width = 165 * mm
        max_height = 190 * mm

        scale = min(
            max_width / image.imageWidth,
            max_height / image.imageHeight,
            1.0,
        )

        image.drawWidth = image.imageWidth * scale
        image.drawHeight = image.imageHeight * scale

        name = get_value(item, "name", "Control Flow Graph")

        story.append(Spacer(1, 5))
        story.append(KeepTogether([
            Paragraph(escape(str(name)), styles["ImageCaption"]),
            image,
            Spacer(1, 10),
        ]))

    except Exception:
        logger.exception("Unable to add CFG image: %s", image_path)


def add_content_item(story, item, styles):
    """Render one report content item."""
    item_type = str(get_value(item, "type", "paragraph")).lower()

    text = get_value(item, "text")

    if text is None:
        text = get_value(item, "content", "")

    text = str(text) if text is not None else ""

    if item_type == "image":
        add_image(story, item, styles)
        return

    if item_type in ("code", "source_code"):
        story.append(Preformatted(text, styles["CodeBlock"]))
        return

    if item_type in ("heading", "subheading"):
        story.append(Paragraph(
            escape(text),
            styles["SubHeading"]
        ))
        return

    if item_type == "list":
        story.append(Paragraph(
            escape(text),
            styles["ReportBody"],
            bulletText="•",
        ))
        return

    if item_type == "paragraph":
        story.append(Paragraph(
            escape(text).replace("\n", "<br/>"),
            styles["ReportBody"]
        ))
        return

    # Generic fallback for unknown content types.
    if text.strip():
        story.append(Paragraph(
            escape(text),
            styles["ReportBody"]
        ))


def generate_pdf(report, source_code="", output_path=None):
    """
    Generate a PDF from a D*CODE report.

    Parameters
    ----------
    report:
        Report dictionary or report object returned by generate_report().

    source_code:
        Original Python source code. Optional.

    output_path:
        Destination PDF path. Defaults to outputs/reports/.

    Returns
    -------
    str:
        Absolute path of the generated PDF.
    """

    if report is None:
        raise ValueError("Report cannot be empty.")

    title = get_value(
        report,
        "title",
        "D*CODE Python Code Analysis Report"
    )

    sections = get_value(report, "sections", [])

    if not isinstance(sections, (list, tuple)):
        raise ValueError("Report sections must be a list.")

    if output_path is None:
        output_dir = PROJECT_ROOT / "outputs" / "reports"
        output_dir.mkdir(parents=True, exist_ok=True)

        output_path = output_dir / "dcode_analysis_report.pdf"

    else:
        output_path = Path(output_path)

        if not output_path.is_absolute():
            output_path = PROJECT_ROOT / output_path

        output_path.parent.mkdir(parents=True, exist_ok=True)

    styles = create_styles()
    story = []

    # Report title.
    story.append(Spacer(1, 15 * mm))
    story.append(Paragraph(
        escape(str(title)),
        styles["ReportTitle"]
    ))

    story.append(Paragraph(
        "Generated by D*CODE Python Code Intelligence",
        styles["ImageCaption"]
    ))

    story.append(HRFlowable(
        width="100%",
        thickness=1,
        color=colors.HexColor("#B9A5E5"),
        spaceBefore=8,
        spaceAfter=15,
    ))

    # Original source code, if provided.
    if source_code:
        story.append(Paragraph(
            "Submitted Python Source Code",
            styles["SectionHeading"]
        ))

        story.append(Preformatted(
            source_code,
            styles["CodeBlock"]
        ))

        story.append(Spacer(1, 8))

    # All report sections.
    for section in sections:

        number = get_value(section, "number", "")
        section_title = get_value(section, "title", "Untitled Section")
        content = get_value(section, "content", [])

        heading = f"{number}. {section_title}" if number else section_title

        story.append(Paragraph(
            escape(str(heading)),
            styles["SectionHeading"]
        ))

        if isinstance(content, (list, tuple)):
            for item in content:
                add_content_item(story, item, styles)

        elif isinstance(content, str):
            story.append(Paragraph(
                escape(content),
                styles["ReportBody"]
            ))

        elif content is not None:
            add_content_item(story, content, styles)

        story.append(Spacer(1, 5))

    # Generate PDF.
    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=22 * mm,
        bottomMargin=20 * mm,
        title=str(title),
        author="D*CODE",
    )

    document.build(
        story,
        onFirstPage=add_header_footer,
        onLaterPages=add_header_footer,
    )

    logger.info("PDF generated successfully: %s", output_path)

    return str(output_path.resolve())