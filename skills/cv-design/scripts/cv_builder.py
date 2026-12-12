"""
CV Builder Engine
=================
Generic PDF renderer, styled after the "Simple Rental ATS" A4 template.
Never edit this file for content changes.

Usage:
    python3 cv_builder.py [--check] <content_file.json>

The content JSON schema is documented at the bottom of this file.
Output: output/<company>/<Name>_<company>.pdf (always 1 page; the builder
shrinks the type scale until the content fits).
"""

import sys
import json
import os
import shutil
import subprocess
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate,
                                 Paragraph, Spacer, HRFlowable,
                                 Table, TableStyle, KeepTogether, Flowable)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ── FONTS ─────────────────────────────────────────────────────────────────────
HERE  = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
ICONS = os.path.join(HERE, "assets", "icons")
for name in ["Montserrat-Bold", "Montserrat-SemiBold",
             "Roboto-Light", "Roboto-LightItalic", "Roboto-Regular", "Roboto-Italic",
             "Roboto-Medium", "Roboto-MediumItalic", "Roboto-Bold"]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(FONTS, name + ".ttf")))
# Lets <b>/<i> inside body text resolve to real Roboto faces
pdfmetrics.registerFontFamily("Roboto-Light", normal="Roboto-Light", bold="Roboto-Bold",
                              italic="Roboto-LightItalic", boldItalic="Roboto-Bold")
pdfmetrics.registerFontFamily("Roboto-Regular", normal="Roboto-Regular", bold="Roboto-Bold",
                              italic="Roboto-Italic", boldItalic="Roboto-Bold")

# ── DESIGN TOKENS (from the template) ─────────────────────────────────────────
BLACK   = colors.HexColor("#000000")
RULE    = colors.HexColor("#999999")
LINK    = "#000000"
W_PAGE, H_PAGE = A4
MARGIN  = 12.5 * mm          # 708.66 twips in the template
W       = W_PAGE - 2 * MARGIN
SCALES  = [1.0, 0.95, 0.9, 0.86, 0.82, 0.78, 0.75]


# ── CUSTOM FLOWABLE ───────────────────────────────────────────────────────────
# Critical: Table-based title+date rows drift past the HRFlowable edge.
# Drawing on the canvas with the frame's availW keeps them aligned.
class TitleDateLine(Flowable):
    def __init__(self, title, date, size):
        super().__init__()
        self.date = date
        self.size = size
        self.para = Paragraph(title, ParagraphStyle(
            "jobtitle", fontName="Roboto-Bold", fontSize=size, leading=size * 1.3))

    def wrap(self, availW, availH):
        self.availW = availW
        date_w = pdfmetrics.stringWidth(self.date, "Roboto-MediumItalic", self.size)
        # Long titles wrap within the space left of the date instead of colliding
        _, self.height = self.para.wrap(availW - date_w - 8, availH)
        return (availW, self.height)

    def draw(self):
        c = self.canv
        self.para.drawOn(c, 0, 0)
        c.setFillColor(BLACK)
        c.setFont("Roboto-MediumItalic", self.size)
        c.drawRightString(self.availW, self.height - self.size * 1.05, self.date)


# ── STYLES ────────────────────────────────────────────────────────────────────
def make_styles(k):
    """Type scale from the template (body 10pt, name 17pt, headings 12pt) × k."""
    def S(name, font, size, align=TA_LEFT, lead=1.15, **kw):
        return ParagraphStyle(name, fontName=font, fontSize=size * k,
                              leading=size * k * lead, textColor=BLACK,
                              alignment=align, **kw)
    body = 10
    return {
        "k":        k,
        "body_sz":  body * k,
        "name":     S("name",     "Montserrat-Bold",     17, TA_CENTER, 1.2),
        "headline": S("headline", "Roboto-Italic",       body, TA_CENTER),
        "contact":  S("contact",  "Roboto-Regular",      body - 0.5, TA_CENTER, 1.4),
        "section":  S("section",  "Montserrat-SemiBold", 12, lead=1.2),
        "body":     S("body",     "Roboto-Light",        body, TA_JUSTIFY),
        "bullet":   S("bullet",   "Roboto-Light",        body, TA_JUSTIFY,
                      # template: indent 720 twips, hanging 360
                      leftIndent=12.7 * mm, bulletIndent=6.35 * mm,
                      bulletFontName="Roboto-Regular",
                      bulletFontSize=body * k),
        "edu":      S("edu",      "Roboto-Bold",         body),
        "school":   S("school",   "Roboto-Italic",       body),
    }


# ── HELPERS ───────────────────────────────────────────────────────────────────
def _section(title, st):
    k = st["k"]
    return [
        Spacer(1, 3.5 * mm * k),
        Paragraph(title.upper(), st["section"]),
        HRFlowable(width="100%", thickness=1, color=RULE,
                   spaceBefore=1 * k, spaceAfter=2.5 * mm * k),
    ]


def _bullet(text, st):
    return Paragraph(text, st["bullet"], bulletText="•")


def _contact_line(contact, st):
    sz = st["contact"].fontSize
    items = []
    for key, icon in [("location", "location"), ("email", "email"),
                      ("phone", "phone"), ("linkedin", "linkedin")]:
        val = contact.get(key)
        if not val:
            continue
        # &nbsp; keeps each value (and its icon) together on one line
        text = val.replace("https://", "").replace("www.", "").replace(" ", "&nbsp;")
        if key == "email":
            text = f'<a href="mailto:{val}" color="{LINK}">{text}</a>'
        elif key == "linkedin":
            url = val if val.startswith("http") else "https://" + val
            text = f'<a href="{url}" color="{LINK}">{text}</a>'
        img = (f'<img src="{os.path.join(ICONS, icon + ".png")}" '
               f'width="{sz * 0.95}" height="{sz * 0.95}" valign="-1.5"/>')
        items.append(f"{img}&nbsp;&nbsp;{text}")
    return Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;".join(items), st["contact"])


def _job_block(job, st):
    k = st["k"]
    where = ", ".join(x for x in [job["company"], job.get("location")] if x)
    block = [
        TitleDateLine(f'{job["title"]} | {where}', job["dates"], st["body_sz"]),
        Spacer(1, 1 * mm * k),
    ]
    block += [_bullet(b, st) for b in job["bullets"]]
    block.append(Spacer(1, 3 * mm * k))
    return KeepTogether(block)


# ── BUILDER ───────────────────────────────────────────────────────────────────
def _story(c, st):
    k = st["k"]
    story = [
        Paragraph(c["name"].upper(), st["name"]),
        Spacer(1, 1 * mm * k),
        Paragraph(c["headline"], st["headline"]),
        Spacer(1, 3 * mm * k),
        _contact_line(c["contact"], st),
        HRFlowable(width="100%", thickness=1, color=RULE,
                   spaceBefore=2.5 * mm * k, spaceAfter=3 * mm * k),
        Paragraph(c["summary"], st["body"]),
    ]

    story += _section(c.get("section_titles", {}).get("experience", "Professional Experience"), st)
    story += [_job_block(j, st) for j in c["experience"]]

    if c.get("projects"):
        story += _section(c.get("section_titles", {}).get("projects", "Projects"), st)
        for p in c["projects"]:
            story.append(_bullet(
                (f'<a href="{p["url"]}" color="{LINK}"><b>{p["name"]}</b></a>' if p.get("url") else f'<b>{p["name"]}</b>') + f': {p["description"]}', st))

    story += _section(c.get("section_titles", {}).get("education", "Education"), st)
    for e in c["education"]:
        story.append(Paragraph(e["degree"], st["edu"]))
        story.append(Paragraph(f'{e["school"]} | {e["dates"]}', st["school"]))
        if e.get("details"):
            story.append(_bullet(e["details"], st))
        story.append(Spacer(1, 1.5 * mm * k))

    story += _section(c.get("section_titles", {}).get("skills", "Skills"), st)
    story += [_bullet(f'<b>{s["label"]}:</b> {s["value"]}', st) for s in c["skills"]]

    if c.get("certifications"):
        story += _section(c.get("section_titles", {}).get("certifications", "Certifications"), st)
        story += [_bullet(x, st) for x in c["certifications"]]

    if c.get("languages"):
        story += _section(c.get("section_titles", {}).get("languages", "Languages"), st)
        story.append(Paragraph(c["languages"], st["body"]))
    return story


def build_cv(content: dict, out_dir: str) -> str:
    company  = content["company"]
    os.makedirs(out_dir, exist_ok=True)
    stem     = content["name"].title().replace(" ", "_")
    out_path = os.path.join(out_dir, f"{stem}_{company}.pdf")

    for k in SCALES:
        # Critical: BaseDocTemplate + zero-padding Frame (SimpleDocTemplate adds 6pt)
        doc = BaseDocTemplate(out_path, pagesize=A4,
                              leftMargin=MARGIN, rightMargin=MARGIN,
                              topMargin=MARGIN, bottomMargin=MARGIN,
                              title=f'{content["name"]} - CV', author=content["name"])
        frame = Frame(MARGIN, MARGIN, W, H_PAGE - 2 * MARGIN,
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                      id="normal")
        doc.addPageTemplates([PageTemplate(id="Page", frames=[frame])])
        doc.build(_story(content, make_styles(k)))
        if doc.page == 1:
            break
    else:
        print(f"WARNING: still {doc.page} pages at smallest scale; cut content.")

    print(f"Generated: {out_path} (scale {k}, {doc.page} page)")
    return out_path


def check_pdf(pdf_path: str) -> None:
    if shutil.which("pdftotext"):
        out = subprocess.check_output(["pdftotext", "-layout", pdf_path, "-"], text=True)
        print(out)
    else:
        print("WARNING: pdftotext not found in PATH; skipping text extraction check.")
    if shutil.which("pdftoppm"):
        prefix = os.path.splitext(pdf_path)[0] + "_page"
        subprocess.run(["pdftoppm", "-png", "-r", "80", pdf_path, prefix], check=True)
        print(f"Rendered PNG check: {prefix}-*.png")
    else:
        print("WARNING: pdftoppm not found in PATH; skipping PNG render check.")


# ── ENTRYPOINT ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    args = sys.argv[1:]
    do_check = "--check" in args
    paths = [a for a in args if a != "--check"]
    if len(paths) != 1 or paths[0].startswith("-"):
        print("Usage: python3 cv_builder.py [--check] <content_file.json>")
        sys.exit(1)
    with open(paths[0], encoding="utf-8") as f:
        content = json.load(f)
    # PDF goes next to the content JSON (the user's folder, not the plugin folder)
    out_path = build_cv(content, os.path.dirname(os.path.abspath(paths[0])))
    if do_check:
        check_pdf(out_path)


# ── CONTENT JSON SCHEMA ───────────────────────────────────────────────────────
# Text fields accept ReportLab inline markup (<b>, <i>, <a>). Escape a literal
# ampersand as &amp; and "<" as &lt;.
# {
#   "company":  "Acme",                           <- output folder + filename
#   "name":     "Jordan Avery",
#   "headline": "Senior Data Engineer",
#   "contact": {                                  <- any key may be omitted
#     "location": "Lyon, France",
#     "email":    "jordan.avery@example.com",
#     "phone":    "+33 6 00 00 00 00",
#     "linkedin": "linkedin.com/in/jordan-avery-example"
#   },
#   "summary":  "3-line paragraph...",
#   "experience": [                               <- most recent first
#     { "title": "Senior Data Engineer", "company": "Northwind Consulting",
#       "location": "Lyon, France", "dates": "Jan 2025 – Present",
#       "bullets": ["Designed...", "..."] }
#   ],
#   "projects": [                                 <- optional
#     { "name": "repo", "url": "https://github.com/...", "description": "..." }
#   ],
#   "education": [
#     { "degree": "MSc Computer Science", "school": "Université Example, Lyon",
#       "dates": "2016 – 2018", "details": "optional bullet" }
#   ],
#   "skills": [ { "label": "Languages", "value": "Python, SQL" } ],
#   "certifications": ["AWS Certified Data Engineer – Associate (2024)"],   <- optional
#   "languages": "French (native) · English (C1) · Spanish (B1)"            <- optional
# }
