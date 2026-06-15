"""
SteelMind AI — Report Generator
Produces professional PDF safety and incident reports using FPDF2.

Fix: All text passed to FPDF is sanitized to replace Unicode characters
(bullets •, em-dashes —, smart quotes, etc.) that Helvetica cannot render.
"""

import re
import uuid
from datetime import datetime
from pathlib import Path

from fpdf import FPDF, XPos, YPos

# ─── Constants ────────────────────────────────────────────────────────────────

REPORTS_DIR = Path("logs/reports")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

COLOR_PRIMARY   = (26,  26,  46)
COLOR_SECONDARY = (22,  33,  62)
COLOR_ACCENT    = (255, 107, 53)
COLOR_TEXT      = (245, 245, 245)
COLOR_WHITE     = (255, 255, 255)
COLOR_DARK_TEXT = (30,  30,  50)

RISK_COLORS = {
    "Critical": (220, 38,  38),
    "High":     (234, 88,  12),
    "Medium":   (202, 138,  4),
    "Low":      (22,  163, 74),
    "Unknown":  (100, 100, 100),
}

FONT_TITLE = ("Helvetica", "B", 22)
FONT_H1    = ("Helvetica", "B", 14)
FONT_H2    = ("Helvetica", "B", 11)
FONT_BODY  = ("Helvetica", "",  10)
FONT_SMALL = ("Helvetica", "",   8)
FONT_LABEL = ("Helvetica", "B",  9)


# ─── Text sanitizer ───────────────────────────────────────────────────────────

def _safe(text: str) -> str:
    """
    Replace all characters outside Latin-1 (ISO-8859-1) with ASCII equivalents.

    Helvetica in FPDF2 is a built-in Type1 font limited to the Latin-1 charset.
    LLM output frequently contains Unicode bullets, dashes, and smart quotes
    that crash FPDF. This function normalises them before any text hits the PDF.
    """
    if not text:
        return ""

    replacements = {
        # Bullets & list markers
        "\u2022": "-",   # •  bullet
        "\u2023": "-",   # ‣  triangular bullet
        "\u25e6": "-",   # ◦  white bullet
        "\u2043": "-",   # ⁃  hyphen bullet
        "\u2219": "-",   # ∙  bullet operator
        # Dashes
        "\u2013": "-",   # –  en-dash
        "\u2014": "-",   # —  em-dash
        "\u2015": "-",   # ―  horizontal bar
        # Quotes
        "\u2018": "'",   # '  left single quote
        "\u2019": "'",   # '  right single quote
        "\u201c": '"',   # "  left double quote
        "\u201d": '"',   # "  right double quote
        "\u201e": '"',   # „  double low-9 quote
        # Ellipsis & misc
        "\u2026": "...", # …  ellipsis
        "\u00b7": "-",   # ·  middle dot
        "\u2010": "-",   # ‐  hyphen
        "\u2011": "-",   # ‑  non-breaking hyphen
        "\u2012": "-",   # ‒  figure dash
    }

    for char, replacement in replacements.items():
        text = text.replace(char, replacement)

    # Strip any remaining non-Latin-1 characters rather than crash
    text = text.encode("latin-1", errors="replace").decode("latin-1")
    return text


def _safe_list(items) -> list:
    """Sanitize every string in a list."""
    if isinstance(items, str):
        items = [items]
    return [_safe(str(i)) for i in (items or [])]


# ─── Base PDF class ───────────────────────────────────────────────────────────

class SteelMindPDF(FPDF):

    def __init__(self, report_title: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.report_title = _safe(report_title)
        self.set_auto_page_break(auto=True, margin=20)
        self.set_margins(15, 15, 15)

    def header(self):
        self.set_fill_color(*COLOR_PRIMARY)
        self.rect(0, 0, 210, 18, style="F")

        self.set_font("Helvetica", "B", 11)
        self.set_text_color(*COLOR_ACCENT)
        self.set_xy(10, 4)
        self.cell(60, 10, "STEELMIND AI", new_x=XPos.RIGHT, new_y=YPos.TOP)

        self.set_font("Helvetica", "", 9)
        self.set_text_color(*COLOR_TEXT)
        self.set_xy(70, 5)
        self.cell(130, 8, self.report_title, align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(22)

    def footer(self):
        self.set_y(-12)
        self.set_fill_color(*COLOR_PRIMARY)
        self.rect(0, self.get_y() - 2, 210, 14, style="F")
        self.set_font(*FONT_SMALL)
        self.set_text_color(*COLOR_TEXT)
        self.cell(
            0, 10,
            f"SteelMind AI  |  Industrial Safety Intelligence Platform  "
            f"|  Page {self.page_no()} of {{nb}}",
            align="C",
        )

    def section_header(self, title: str):
        self.set_fill_color(*COLOR_SECONDARY)
        self.set_text_color(*COLOR_ACCENT)
        self.set_font(*FONT_H1)
        self.set_x(15)
        self.cell(0, 9, f"  {_safe(title)}", fill=True,
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)

    def key_value(self, key: str, value: str, accent: bool = False):
        self.set_font(*FONT_LABEL)
        self.set_text_color(*COLOR_ACCENT if accent else COLOR_SECONDARY)
        self.cell(50, 6, _safe(key.upper()), new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_font(*FONT_BODY)
        self.set_text_color(*COLOR_DARK_TEXT)
        self.multi_cell(0, 6, _safe(str(value)))
        self.ln(1)

    def risk_badge(self, level: str):
        color = RISK_COLORS.get(level, RISK_COLORS["Unknown"])
        self.set_fill_color(*color)
        self.set_text_color(*COLOR_WHITE)
        self.set_font("Helvetica", "B", 12)
        self.set_x(15)
        self.cell(60, 9, f"  RISK LEVEL: {_safe(level.upper())}  ",
                  fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)

    def body_text(self, text: str):
        """Render a block of LLM-generated text, stripping inline bullet markers."""
        self.set_font(*FONT_BODY)
        self.set_text_color(*COLOR_DARK_TEXT)
        # If LLM put bullets inline in a text block, split into lines and render
        lines = _safe(text).splitlines()
        for line in lines:
            line = line.strip()
            if not line:
                self.ln(2)
                continue
            # If line starts with a bullet-like marker, indent it
            if line.startswith(("- ", "* ", "+ ")):
                self.set_x(22)
                self.cell(4, 6, "-", new_x=XPos.RIGHT, new_y=YPos.TOP)
                self.multi_cell(0, 6, line[2:].strip())
            else:
                self.multi_cell(0, 6, line)
        self.ln(2)

    def bullet_list(self, items: list):
        self.set_font(*FONT_BODY)
        self.set_text_color(*COLOR_DARK_TEXT)
        for item in _safe_list(items):
            # Strip any leading bullet the LLM may have embedded
            item = re.sub(r"^[\-\*\+\u2022\u2023\u25e6]\s*", "", item).strip()
            if not item:
                continue
            self.set_x(20)
            self.cell(5, 6, "-", new_x=XPos.RIGHT, new_y=YPos.TOP)
            self.multi_cell(0, 6, item)
        self.ln(2)

    def divider(self):
        self.set_draw_color(*COLOR_ACCENT)
        self.set_line_width(0.5)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(4)


# ─── Report builders ─────────────────────────────────────────────────────────

def _build_incident_report(pdf: SteelMindPDF, data: dict):
    pdf.add_page()

    pdf.set_font(*FONT_TITLE)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 12, "Incident Analysis Report",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.divider()

    pdf.key_value("Generated", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"))
    pdf.key_value("Incident Date", data.get("analyzed_at", "N/A")[:10])
    pdf.ln(2)

    pdf.risk_badge(data.get("risk_level", "Unknown"))

    pdf.section_header("Incident Description")
    pdf.body_text(data.get("description", ""))

    if data.get("executive_summary"):
        pdf.section_header("Executive Summary")
        pdf.body_text(data["executive_summary"])

    if data.get("root_cause"):
        pdf.section_header("Root Cause Analysis")
        pdf.body_text(data["root_cause"])

    corrective = data.get("corrective_actions", [])
    if corrective:
        pdf.section_header("Corrective Actions")
        pdf.bullet_list(corrective if isinstance(corrective, list) else [corrective])

    preventive = data.get("preventive_measures", [])
    if preventive:
        pdf.section_header("Preventive Measures")
        pdf.bullet_list(preventive if isinstance(preventive, list) else [preventive])

    pdf.ln(6)
    pdf.set_font(*FONT_SMALL)
    pdf.set_text_color(130, 130, 130)
    pdf.multi_cell(
        0, 5,
        "This report was generated by SteelMind AI and is intended to assist "
        "safety personnel. It does not replace official investigation procedures "
        "or certified safety assessments.",
    )


def _build_safety_report(pdf: SteelMindPDF, data: dict):
    pdf.add_page()

    pdf.set_font(*FONT_TITLE)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 12, "Safety Risk Detection Report",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.divider()

    pdf.key_value("Generated", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"))
    pdf.key_value("Assessed At", data.get("analyzed_at", "N/A")[:10])
    pdf.ln(2)

    pdf.risk_badge(data.get("risk_level", "Unknown"))

    pdf.section_header("Situation Description")
    pdf.body_text(data.get("situation", ""))

    violations = data.get("violations", [])
    if violations:
        pdf.section_header("Identified Violations")
        pdf.bullet_list(violations if isinstance(violations, list) else [violations])

    hazards = data.get("hazards", [])
    if hazards:
        pdf.section_header("Identified Hazards")
        pdf.bullet_list(hazards if isinstance(hazards, list) else [hazards])

    ppe = data.get("recommended_ppe", [])
    if ppe:
        pdf.section_header("Recommended Personal Protective Equipment")
        pdf.bullet_list(ppe if isinstance(ppe, list) else [ppe])

    corrective = data.get("corrective_actions", [])
    if corrective:
        pdf.section_header("Corrective Actions")
        pdf.bullet_list(corrective if isinstance(corrective, list) else [corrective])

    pdf.ln(6)
    pdf.set_font(*FONT_SMALL)
    pdf.set_text_color(130, 130, 130)
    pdf.multi_cell(
        0, 5,
        "This report was generated by SteelMind AI. All recommendations "
        "should be reviewed by a qualified safety officer before implementation.",
    )


# ─── Public interface ─────────────────────────────────────────────────────────

def generate_pdf_report(report_type: str, data: dict) -> str:
    if report_type not in ("incident", "safety"):
        raise ValueError(f"Unsupported report type: {report_type!r}")

    titles = {
        "incident": "Incident Analysis Report",
        "safety":   "Safety Risk Detection Report",
    }

    try:
        pdf = SteelMindPDF(report_title=titles[report_type])
        pdf.alias_nb_pages()

        if report_type == "incident":
            _build_incident_report(pdf, data)
        else:
            _build_safety_report(pdf, data)

        filename = f"{report_type}_report_{uuid.uuid4().hex[:8]}.pdf"
        output_path = REPORTS_DIR / filename
        pdf.output(str(output_path))
        return str(output_path)

    except Exception as exc:
        raise RuntimeError(f"PDF generation failed: {exc}") from exc


if __name__ == "__main__":
    test = {
        "description": "Worker slipped near furnace bay \u2014 oil spill not reported.",
        "analyzed_at": datetime.utcnow().isoformat(),
        "risk_level": "High",
        "executive_summary": "An oil spill \u2022 in furnace bay 3 caused a worker to slip.",
        "root_cause": "Hydraulic line leak not reported during last shift handover.",
        "corrective_actions": ["\u2022 Clean spill immediately", "Inspect hydraulic lines"],
        "preventive_measures": ["Daily hydraulic checks", "Anti-slip mats in high-risk zones"],
    }
    path = generate_pdf_report("incident", test)
    print(f"Report saved to: {path}")