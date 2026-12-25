# ==========================================
# FARMVISTA - PDF REPORT GENERATOR
# ==========================================

# STEP 1: Import required libraries

from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


# STEP 2: Locate the reports folder

PROJECT_FOLDER = Path(__file__).resolve().parent

REPORTS_FOLDER = PROJECT_FOLDER / "reports"


# STEP 3: Define the PDF generation function

def create_pdf_report(farm_conditions, recommendations):

    # Create reports folder if it does not exist
    REPORTS_FOLDER.mkdir(parents=True, exist_ok=True)

    # Create a unique filename using current date and time
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    file_path = REPORTS_FOLDER / f"FarmVista_Report_{timestamp}.pdf"


    # STEP 4: Configure the PDF document

    document = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )


    # STEP 5: Define text styles

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "FarmVistaTitle",
        parent=styles["Title"],
        fontSize=24,
        textColor=colors.HexColor("#245B42"),
        alignment=TA_CENTER,
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        "FarmVistaSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=11,
        textColor=colors.grey,
        spaceAfter=18
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#245B42"),
        spaceBefore=12,
        spaceAfter=8
    )

    body_style = styles["BodyText"]

    small_style = ParagraphStyle(
        "SmallText",
        parent=body_style,
        fontSize=8,
        textColor=colors.grey
    )


    # STEP 6: Prepare PDF contents

    story = []

    story.append(
        Paragraph("FarmVista", title_style)
    )

    story.append(
        Paragraph(
            "Crop Recommendation Report",
            subtitle_style
        )
    )

    generated_time = datetime.now().strftime(
        "%d-%m-%Y %I:%M %p"
    )

    story.append(
        Paragraph(
            f"Report generated: {escape(generated_time)}",
            small_style
        )
    )

    story.append(Spacer(1, 10))


    # STEP 7: Display farm conditions

    story.append(
        Paragraph("1. Farm Conditions", heading_style)
    )

    condition_rows = [
        ["Field", "Selected value"]
    ]

    for field, value in farm_conditions.items():

        condition_rows.append([
            Paragraph(escape(str(field)), body_style),
            Paragraph(escape(str(value)), body_style)
        ])


    condition_table = Table(
        condition_rows,
        colWidths=[65 * mm, 95 * mm]
    )

    condition_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#245B42")),

            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),

            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("PADDING", (0, 0), (-1, -1), 8)
        ])
    )

    story.append(condition_table)


    # STEP 8: Display crop recommendations

    story.append(
        Paragraph(
            "2. Ranked Crop Candidates",
            heading_style
        )
    )

    for position, crop in enumerate(recommendations, start=1):

        story.append(
            Paragraph(
                f"{position}. {escape(str(crop['crop']))}",
                styles["Heading3"]
            )
        )

        story.append(
            Paragraph(
                f"<b>Category:</b> "
                f"{escape(str(crop.get('category', 'Not available')))}",
                body_style
            )
        )

        story.append(Spacer(1, 4))

        story.append(
            Paragraph(
                f"<b>Relative model score:</b> "
                f"{float(crop['score']):.2f}%",
                body_style
            )
        )

        story.append(Spacer(1, 4))

        story.append(
            Paragraph(
                f"<b>Description:</b> "
                f"{escape(str(crop.get('description', '')))}",
                body_style
            )
        )

        story.append(Spacer(1, 4))

        story.append(
            Paragraph(
                f"<b>Cultivation notes:</b> "
                f"{escape(str(crop.get('cultivation_notes', '')))}",
                body_style
            )
        )

        story.append(Spacer(1, 4))

        story.append(
            Paragraph(
                f"<b>Regional note:</b> "
                f"{escape(str(crop.get('regional_note', '')))}",
                body_style
            )
        )

        if crop.get("source_url"):

            story.append(Spacer(1, 4))

            story.append(
                Paragraph(
                    f"<b>Reference:</b> "
                    f"{escape(str(crop['source_url']))}",
                    small_style
                )
            )

        story.append(Spacer(1, 12))


    # STEP 9: Add limitations and disclaimer

    story.append(
        Paragraph(
            "3. Important Notice",
            heading_style
        )
    )

    disclaimer = (
        "FarmVista is an educational crop recommendation "
        "prototype based on a small, manually curated dataset. "
        "The displayed scores represent the Random Forest "
        "classifier's relative model scores. They do not "
        "represent calibrated probabilities of crop survival, "
        "yield or profitability. The system has not been "
        "validated through field trials. Consult local "
        "agricultural experts and verify field conditions "
        "before making actual cultivation decisions."
    )

    story.append(
        Paragraph(
            escape(disclaimer),
            body_style
        )
    )


    # STEP 10: Generate the PDF file

    document.build(story)

    return str(file_path)