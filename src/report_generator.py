from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Preformatted,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors

# ============================================================
# CREATE OUTPUT DIRECTORY
# ============================================================

def create_output_directory():

    output_directory = Path("outputs/reports")

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    return output_directory


# ============================================================
# SAVE TEXT REPORT
# ============================================================

def save_text_report(
    documentation,
    filename="python_code_report.txt"
):

    output_directory = create_output_directory()

    file_path = output_directory / filename

    with open(
        file_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(documentation)

    return file_path

# ============================================================
# SAVE PDF REPORT
# ============================================================

def save_pdf_report(
    documentation,
    filename="python_code_report.pdf"
):

    output_directory = create_output_directory()

    file_path = output_directory / filename

    document = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # --------------------------------------------------------
    # TITLE STYLE
    # --------------------------------------------------------

    title_style = styles["Title"]
    title_style.alignment = TA_CENTER

    # --------------------------------------------------------
    # NORMAL TEXT STYLE
    # --------------------------------------------------------

    normal_style = styles["BodyText"]

    # --------------------------------------------------------
    # SECTION HEADING STYLE
    # --------------------------------------------------------

    heading_style = styles["Heading2"]

    # --------------------------------------------------------
    # SOURCE CODE STYLE
    # --------------------------------------------------------

    code_style = ParagraphStyle(
        "CodeStyle",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=8,
        leading=10,
        leftIndent=10,
        rightIndent=10,
        spaceBefore=5,
        spaceAfter=10,
        backColor=colors.whitesmoke
    )

    # --------------------------------------------------------
    # CREATE PDF CONTENT
    # --------------------------------------------------------

    story = []

    lines = documentation.splitlines()

    inside_source_code = False
    code_lines = []

    for line in lines:

        line = line.rstrip()

        # ----------------------------------------------------
        # SOURCE CODE SECTION
        # ----------------------------------------------------

        if line.startswith("2. SOURCE CODE"):

            # Flush any previous code
            if code_lines:

                story.append(
                    Preformatted(
                        "\n".join(code_lines),
                        code_style
                    )
                )

                code_lines = []

            inside_source_code = True

            story.append(
                Paragraph(
                    "2. SOURCE CODE",
                    heading_style
                )
            )

            story.append(
                Spacer(1, 5)
            )

            continue

        # ----------------------------------------------------
        # DETECT NEXT SECTION
        # ----------------------------------------------------

        if inside_source_code:

            first_part = line.split(". ", 1)

            if (
                len(first_part) == 2
                and first_part[0].isdigit()
            ):

                # Add collected source code
                if code_lines:

                    story.append(
                        Preformatted(
                            "\n".join(code_lines),
                            code_style
                        )
                    )

                    code_lines = []

                inside_source_code = False

                safe_line = (
                    line
                    .replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
                )

                story.append(
                    Paragraph(
                        safe_line,
                        heading_style
                    )
                )

                story.append(
                    Spacer(1, 5)
                )

                continue

            # Still inside source code
            code_lines.append(line)

            continue

        # ----------------------------------------------------
        # EMPTY LINE
        # ----------------------------------------------------

        if not line:

            story.append(
                Spacer(1, 8)
            )

            continue

        # ----------------------------------------------------
        # MAIN TITLE
        # ----------------------------------------------------

        if "PYTHON CODE INTELLIGENCE REPORT" in line:

            safe_line = (
                line
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )

            story.append(
                Paragraph(
                    safe_line,
                    title_style
                )
            )

            story.append(
                Spacer(1, 15)
            )

            continue

        # ----------------------------------------------------
        # SECTION HEADINGS
        # ----------------------------------------------------

        first_part = line.split(". ", 1)

        if (
            len(first_part) == 2
            and first_part[0].isdigit()
        ):

            safe_line = (
                line
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )

            story.append(
                Paragraph(
                    safe_line,
                    heading_style
                )
            )

            story.append(
                Spacer(1, 5)
            )

            continue

        # ----------------------------------------------------
        # SEPARATOR LINES
        # ----------------------------------------------------

        if (
            set(line) <= {"="}
            or set(line) <= {"-"}
        ):

            continue

        # ----------------------------------------------------
        # NORMAL TEXT
        # ----------------------------------------------------

        safe_line = (
            line
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

        story.append(
            Paragraph(
                safe_line,
                normal_style
            )
        )

    # --------------------------------------------------------
    # ADD REMAINING SOURCE CODE
    # --------------------------------------------------------

    if code_lines:

        story.append(
            Preformatted(
                "\n".join(code_lines),
                code_style
            )
        )

    # --------------------------------------------------------
    # BUILD PDF
    # --------------------------------------------------------

    document.build(story)

    return file_path
