#!/usr/bin/env python3
"""Builds the 10-slide TrueKm final presentation (Phase VII, Task 5) in the TrueKm brand.

Name: Patrick Ndizeye | ID: 20251SEN120 | Group: C | Project: TrueKm
Usage (from any directory): python3 docs/presentation/make_presentation.py
Needs python-pptx and Pillow (pip install python-pptx pillow, ideally inside a venv).
Brand (logo files, palette): assets/brand/README.md
"""
import os
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt, Emu
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "C_20251SEN120_Patrick_TrueKm_presentation.pptx")
P = lambda rel: os.path.join(ROOT, rel)
IMG_ERD = P("docs/design/erd.png")
IMG_BP = P("docs/business_process/business_process_diagram.png")
IMG_PIPE = P("docs/pipeline/data_pipeline.png")
LOGO_WHITE = P("assets/brand/truekm_logo_white.png")
SHOTS = P("innovation/screenshots")
GITHUB = "github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL"

# Brand palette (assets/brand/README.md), used exactly
NAVY = RGBColor(0x0B, 0x1F, 0x3A)
TEAL = RGBColor(0x14, 0xB8, 0xA6)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
RED = RGBColor(0xEF, 0x44, 0x44)
SLATE = RGBColor(0x64, 0x74, 0x8B)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Helvetica Neue"  # brand font is Inter; this is the system sans-serif fallback (always present on macOS)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
TITLE_ONLY = prs.slide_layouts[5]  # keeps a real title placeholder on every slide


# ----------------------------------------------------------------- helpers
def _fill(shape, color, alpha=None):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if alpha is not None:  # 0-100 (% opacity)
        clr = shape.fill._xPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
        a = etree.SubElement(clr, qn("a:alpha")); a.set("val", str(int(alpha * 1000)))


def box(slide, x, y, w, h, color=LIGHT, shape=MSO_SHAPE.RECTANGLE, line=None, radius=None, alpha=None):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    _fill(sh, color, alpha)
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(1.25)
    if radius is not None:
        sh.adjustments[0] = radius
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


def text(slide, x, y, w, h, paras, size=18, color=NAVY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=6, line_spacing=None):
    """paras: list of str or (str, {size, color, bold}) or list of runs [(str, {...}), ...]."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        if line_spacing:
            p.line_spacing = line_spacing
        runs = para if isinstance(para, list) else [para]
        for run in runs:
            t, o = (run, {}) if isinstance(run, str) else run
            r = p.add_run(); r.text = t
            f = r.font
            f.name = o.get("font", FONT)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = o.get("color", color)
    return tb


def picture(slide, path, x, y, w, h, align="center"):
    """Add the image scaled to fit inside the box (centred); returns (shape, x, y, w, h) in inches."""
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    px = x + (w - pw) / 2 if align == "center" else x
    py = y + (h - ph) / 2
    pic = slide.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph))
    return pic, px, py, pw, ph


def stroke_icon(slide, cx, cy, d, kind, bg, fg=WHITE):
    """Circle icon with a simple vector glyph drawn as round-capped strokes (no emoji, no font needed)."""
    c = box(slide, cx - d / 2, cy - d / 2, d, d, bg, MSO_SHAPE.OVAL)
    u = d / 100.0  # glyph units: 0..100 inside the circle
    glyphs = {
        "check": [[(28, 52), (44, 67), (72, 36)]],
        "plus": [[(50, 28), (50, 72)], [(28, 50), (72, 50)]],
        "alert": [[(50, 26), (50, 58)], [(50, 73), (50, 74)]],
        "gauge": [[(30, 68), (26, 52), (34, 34), (50, 27), (66, 34), (74, 52), (70, 68)], [(50, 58), (64, 40)]],
        "user": [[(30, 74), (34, 62), (50, 56), (66, 62), (70, 74)], [(44, 34), (50, 30), (56, 34), (56, 44), (50, 48), (44, 44), (44, 34)]],
        "code": [[(38, 32), (24, 50), (38, 68)], [(62, 32), (76, 50), (62, 68)]],
        "log": [[(30, 34), (70, 34)], [(30, 50), (70, 50)], [(30, 66), (56, 66)]],
        "x": [[(34, 34), (66, 66)], [(66, 34), (34, 66)]],
        "play": [[(40, 30), (68, 50), (40, 70), (40, 30)]],
        "db": [[(30, 32), (30, 68)], [(70, 32), (70, 68)], [(30, 32), (50, 26), (70, 32), (50, 38), (30, 32)], [(30, 50), (50, 56), (70, 50)], [(30, 68), (50, 74), (70, 68)]],
    }
    for pts in glyphs[kind]:
        x0, y0 = cx - d / 2, cy - d / 2
        fb = slide.shapes.build_freeform(Inches(x0 + pts[0][0] * u), Inches(y0 + pts[0][1] * u), scale=1.0)
        fb.add_line_segments([(Inches(x0 + px * u), Inches(y0 + py * u)) for px, py in pts[1:]], close=False)
        sh = fb.convert_to_shape()
        sh.fill.background()
        sh.line.color.rgb = fg
        sh.line.width = Pt(max(2.0, d * 7.5))
        ln = sh.line._get_or_add_ln(); ln.set("cap", "rnd")
        etree.SubElement(ln, qn("a:round"))
        sh.shadow.inherit = False
    return c


def fade(slide):
    """Subtle fade transition (p:transition goes right after p:clrMapOvr / p:cSld)."""
    el = etree.fromstring('<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="med"><p:fade/></p:transition>')
    anchor = slide._element.find(qn("p:clrMapOvr"))
    if anchor is None:
        anchor = slide._element.find(qn("p:cSld"))
    anchor.addnext(el)


def notes(slide, script):
    slide.notes_slide.notes_text_frame.text = script


def set_title(slide, title, x, y, w, h, size, color):
    t = slide.shapes.title
    t.left, t.top, t.width, t.height = Inches(x), Inches(y), Inches(w), Inches(h)
    tf = t.text_frame
    tf.text = title
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.04)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    f = p.runs[0].font
    f.name, f.size, f.bold, f.color.rgb = FONT, Pt(size), True, color


def new_slide(title, number):
    s = prs.slides.add_slide(TITLE_ONLY)
    band = box(s, 0, 0, 13.333, 1.0, NAVY)
    s.shapes._spTree.remove(band._element); s.shapes._spTree.insert(2, band._element)  # behind the title
    box(s, 0, 1.0, 13.333, 0.06, TEAL)
    set_title(s, title, 0.55, 0.08, 9.9, 0.84, 34, WHITE)
    picture(s, LOGO_WHITE, 11.0, 0.24, 1.85, 0.52)
    text(s, 0.55, 7.05, 8.0, 0.32, ["TrueKm  ·  Patrick Ndizeye  ·  20251SEN120  ·  Group C"], size=11, color=SLATE)
    text(s, 11.3, 7.05, 1.5, 0.32, [[(f"{number:02d}", {"bold": True, "color": NAVY}), (" / 10", {"color": SLATE})]],
         size=12, align=PP_ALIGN.RIGHT)
    fade(s)
    return s


def card(slide, x, y, w, h, accent=TEAL, fill=LIGHT):
    """Light card with a coloured left accent strip."""
    box(slide, x, y, w, h, fill, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    box(slide, x, y + 0.12, 0.09, h - 0.24, accent, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)


def arrow(slide, x, y, w, h, color=SLATE):
    return box(slide, x, y, w, h, color, MSO_SHAPE.CHEVRON)


def kpi(slide, x, y, w, h, big, small, color):
    box(slide, x, y, w, h, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, line=RGBColor(0xE2, 0xE8, 0xF0), radius=0.1)
    box(slide, x, y, w, 0.09, color)
    text(slide, x + 0.1, y + 0.16, w - 0.2, h * 0.52, [big], size=38, color=color, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.1, y + 0.16 + h * 0.52, w - 0.2, h * 0.36, [small], size=16, color=SLATE,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.TOP)


def browser(slide, path, x, y, w, h, url="localhost:8501"):
    """Screenshot inside a simple browser frame; the frame is sized to the image."""
    bar = 0.34
    iw, ih = Image.open(path).size
    s = min((w - 0.12) / iw, (h - bar - 0.06) / ih)
    pw, ph = iw * s, ih * s
    fw, fh = pw + 0.12, ph + bar + 0.06
    fx, fy = x + (w - fw) / 2, y + (h - fh) / 2
    box(slide, fx, fy, fw, fh, RGBColor(0xE2, 0xE8, 0xF0), MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.03)
    for i, col in enumerate((RED, AMBER, TEAL)):
        box(slide, fx + 0.14 + i * 0.17, fy + 0.11, 0.12, 0.12, col, MSO_SHAPE.OVAL)
    if fw > 3:
        pill = box(slide, fx + 0.75, fy + 0.07, min(3.0, fw - 1.0), 0.2, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
        text(slide, fx + 0.85, fy + 0.055, 2.8, 0.22, [url], size=9, color=SLATE, anchor=MSO_ANCHOR.MIDDLE)
    slide.shapes.add_picture(path, Inches(fx + 0.06), Inches(fy + bar), Inches(pw), Inches(ph))
    return fx, fy, fw, fh


# ============================================================ 1  Title
s = prs.slides.add_slide(TITLE_ONLY)
bg = box(s, 0, 0, 13.333, 7.5, NAVY)
s.shapes._spTree.remove(bg._element); s.shapes._spTree.insert(2, bg._element)
box(s, 0, 0, 0.22, 7.5, TEAL)  # teal accent bar (left edge)
picture(s, LOGO_WHITE, 0.75, 0.7, 6.4, 2.05, align="left")
text(s, 0.85, 2.95, 7.0, 0.4, ["INSY 8311  ·  FINAL PROJECT PRESENTATION"], size=14, color=TEAL, bold=True)
set_title(s, "Vehicle Inspection History and Odometer Fraud Detection System", 0.8, 3.35, 7.2, 1.65, 34, WHITE)
box(s, 0.85, 5.15, 1.8, 0.09, TEAL)
text(s, 0.8, 5.4, 7.2, 0.9, ["Oracle PL/SQL catches rolled-back odometers inside the database. A buyer sees a verified history."],
     size=18, color=LIGHT)
# info block
box(s, 8.55, 1.0, 4.25, 5.35, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05, alpha=8)
box(s, 8.55, 1.0, 4.25, 0.09, TEAL)
rows = [("PRESENTER", "Patrick Ndizeye"), ("STUDENT ID  ·  GROUP", "20251SEN120  ·  Group C"),
        ("COURSE", "INSY 8311: Database Development with PL/SQL"), ("INSTRUCTOR", "Eric Maniraguha"),
        ("GITHUB", GITHUB.replace("/TrueKm", "/\nTrueKm"))]
ys = [1.3, 2.17, 3.04, 4.16, 5.03]
for (lab, val), yy in zip(rows, ys):
    text(s, 8.85, yy, 3.8, 0.3, [lab], size=11, color=TEAL, bold=True)
    text(s, 8.85, yy + 0.28, 3.8, 0.85, val.split("\n"), size=17, color=WHITE, bold=(lab == "PRESENTER"), spacing=0)
fade(s)
notes(s, "Good morning. I'm Patrick Ndizeye, student 20251SEN120, Group C, INSY 8311 with Eric Maniraguha. "
         "My project is TrueKm. In one sentence: TrueKm lets a used-car buyer see a verified mileage history, "
         "and the Oracle database itself catches a rolled-back odometer. Everything I show today runs live on my own PDB, "
         "and the full code is on GitHub at the link on the slide.")

# ============================================================ 2  Problem
s = new_slide("Problem", 2)
text(s, 0.55, 1.35, 7.4, 0.5, ["Up to"], size=28, color=SLATE, bold=True)
text(s, 0.45, 1.7, 7.4, 2.0, ["50%"], size=140, color=RED, bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.55, 3.75, 7.2, 1.0, ["of cross-border used cars in the EU may have a manipulated odometer"], size=26, color=NAVY, bold=True)
text(s, 0.55, 4.72, 7.2, 0.35, ["Heflich (2018), European Parliamentary Research Service"], size=14, color=SLATE)
for i, (big, small, col) in enumerate([("≈ €3,000", "extra paid per affected car", AMBER),
                                        ("≥ €1.31 bn", "estimated cost in the EU", RED)]):
    yy = 1.4 + i * 1.75
    card(s, 8.3, yy, 4.5, 1.55, accent=col)
    text(s, 8.6, yy + 0.12, 4.1, 0.8, [big], size=40, color=col, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 8.6, yy + 0.92, 4.1, 0.5, [small], size=18, color=SLATE)
pains = [("x", RED, "Rolled back", "Sellers wind the odometer back between two inspections"),
         ("log", NAVY, "No single history", "Buyers, garages and insurers cannot check the figure"),
         ("alert", AMBER, "Rwanda context", "No age limit on imported light-duty vehicles (UNEP, 2020)")]
for i, (ic, col, head, body) in enumerate(pains):
    xx = 0.55 + i * 4.12
    card(s, xx, 5.25, 3.95, 1.65, accent=col)
    stroke_icon(s, xx + 0.62, 5.72, 0.62, ic, col)
    text(s, xx + 1.05, 5.45, 2.8, 0.45, [head], size=20, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, xx + 0.3, 6.08, 3.55, 0.8, [body], size=16, color=NAVY, spacing=0)
notes(s, "Here is the problem. A buyer looks at the dashboard and trusts the number, but nobody can check it. "
         "Up to half of cross-border used cars in the EU may have a manipulated odometer. That's about three thousand euros "
         "extra per car and at least 1.31 billion euros in total, according to Heflich, 2018. "
         "It works because the seller rolls the odometer back between two inspections, and there is no single history to compare. "
         "In Rwanda, UNEP found no age limit on imported light-duty vehicles. I found no public Rwandan inspection dataset, "
         "so I used UK MOT data, which has the same structure. One honest point: a lower reading can also be a typing error, "
         "so TrueKm flags it for review. It never deletes it.")

# ============================================================ 3  Solution
s = new_slide("Solution", 3)
text(s, 0.55, 1.3, 12.2, 0.95, [[("A buyer enters a vehicle ID and gets a ", {}),
                                  ("verified history report", {"color": TEAL}),
                                  (": tests, readings, alerts and a risk level.", {})]],
     size=26, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
steps = [("plus", NAVY, "RECORD", "Inspector saves each test and odometer reading", "truekm_pkg.record_inspection"),
         ("alert", AMBER, "DETECT", "Lower reading? Saved as FLAGGED + alert", "compound trigger + package"),
         ("check", TEAL, "VERIFY", "Buyer sees history, alerts and a risk level", "Streamlit app on the PDB")]
for i, (ic, col, head, body, tech) in enumerate(steps):
    xx = 0.55 + i * 4.3
    box(s, xx, 2.45, 3.7, 3.25, LIGHT, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    box(s, xx, 2.45, 3.7, 0.1, col)
    stroke_icon(s, xx + 1.85, 3.25, 1.0, ic, col)
    text(s, xx + 0.2, 3.85, 3.3, 0.45, [head], size=22, color=col if col != AMBER else RGBColor(0xB4, 0x53, 0x09), bold=True,
         align=PP_ALIGN.CENTER)
    text(s, xx + 0.2, 4.32, 3.3, 0.9, [body], size=18, color=NAVY, align=PP_ALIGN.CENTER, spacing=0)
    text(s, xx + 0.2, 5.22, 3.3, 0.35, [tech], size=13, color=SLATE, align=PP_ALIGN.CENTER)
    if i < 2:
        arrow(s, xx + 3.82, 3.95, 0.36, 0.5, SLATE)
text(s, 0.55, 5.95, 2.2, 0.4, ["OBJECTIVES"], size=13, color=SLATE, bold=True)
for i, ob in enumerate(["3NF MOT data", "Rollback flags", "PL/SQL package", "Audit log", "Streamlit app"]):
    xx = 0.55 + i * 2.48
    pill = box(s, xx, 6.3, 2.32, 0.55, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, line=TEAL, radius=0.5)
    text(s, xx, 6.3, 2.32, 0.55, [[(f"{i + 1}  ", {"color": TEAL}), (ob, {})]], size=17, color=NAVY, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "TrueKm is the answer, and it works in three steps. Record: the inspector saves every test and odometer reading per vehicle "
         "through the package procedure record_inspection. Detect: if a new reading is lower than the last one, "
         "the database saves it as FLAGGED, opens an alert and writes an audit row. Nothing is deleted. "
         "Verify: the buyer types a vehicle ID into the Streamlit app and gets the full history with a risk level. "
         "The five objectives along the bottom are what the next slides prove, one by one.")

# ============================================================ 4  Data and database design
s = new_slide("Data and database design", 4)
for i, (big, small, col) in enumerate([("4,815", "inspections", NAVY), ("2,162", "vehicles", NAVY),
                                       ("14", "tables in 3NF", TEAL), ("11", "rollback alerts", AMBER)]):
    kpi(s, 0.55 + i * 3.1, 1.3, 2.9, 1.45, big, small, col)
_, ex, ey, ew, eh = picture(s, IMG_ERD, 0.55, 2.95, 12.25, 3.45)
box(s, 0.55, 2.95, 12.25, 3.45, WHITE, line=RGBColor(0xE2, 0xE8, 0xF0)).fill.background()
text(s, 0.55, 6.5, 12.25, 0.45, [[("Source: ", {"bold": True}),
                                  ("UK DfT anonymised MOT data (OGL), 2022–23 sample  ·  UNF → 3NF  ·  ERD from the live schema", {})]],
     size=14, color=SLATE)
notes(s, "The data is real: the UK Department for Transport's anonymised MOT data, under the Open Government Licence. "
         "The 2023 results file alone is 1.2 gigabytes, so I loaded a vehicle-based sample of 2022 and 2023: "
         "4,815 inspections, 6,956 failure items and 2,162 vehicles. I normalised from UNF to third normal form and ended with 14 tables. "
         "The load found 11 consecutive readings that go down: those are the 11 rollback alerts. "
         "In the ERD, INSPECTION is the centre, with VEHICLE, ODOMETER_ALERT, FAILURE_ITEM and AUDIT_LOG around it. "
         "I generated the diagram from the live schema, so it matches the database exactly.")

# ============================================================ 5  Business process
s = new_slide("Business process", 5)
box(s, 0.45, 1.25, 8.4, 5.7, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, line=RGBColor(0xE2, 0xE8, 0xF0), radius=0.02)
picture(s, IMG_BP, 0.55, 1.32, 8.2, 5.56)
flow = [(NAVY, "Inspector records the reading"), (NAVY, "System compares it with the last reading"),
        (AMBER, "Lower → FLAGGED + alert + audit row"), (RED, "Officer decides: typo or fraud"),
        (TEAL, "Buyer sees the verified history")]
for i, (col, t) in enumerate(flow):
    yy = 1.35 + i * 1.12
    c = box(s, 9.15, yy + 0.08, 0.62, 0.62, col, MSO_SHAPE.OVAL)
    text(s, 9.15, yy + 0.08, 0.62, 0.62, [str(i + 1)], size=20, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 9.9, yy, 2.95, 0.8, [t], size=18, color=NAVY, bold=(i in (2, 4)), anchor=MSO_ANCHOR.MIDDLE, spacing=0)
    if i < 4:
        box(s, 9.44, yy + 0.74, 0.04, 0.42, RGBColor(0xCB, 0xD5, 0xE1))
notes(s, "This swimlane is the whole business process. Follow it left to right. The inspector enters the vehicle and the reading. "
         "The system compares it with the last reading: higher or equal is saved as VERIFIED. Lower is saved as FLAGGED, "
         "an alert is opened and the action goes into the audit log. Then the compliance officer decides: a typing error, "
         "so the bad reading is archived and the correct one entered, or suspected fraud, so a warning is confirmed. "
         "Finally the buyer sees the verified history and any confirmed warning. I drew it in diagrams.net.")

# ============================================================ 6  PL/SQL approach
s = new_slide("PL/SQL approach", 6)
box(s, 0.5, 1.3, 8.65, 5.6, LIGHT, MSO_SHAPE.ROUNDED_RECTANGLE, line=RGBColor(0xCB, 0xD5, 0xE1), radius=0.03)
tag = box(s, 0.75, 1.48, 3.4, 0.5, NAVY, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
text(s, 0.75, 1.48, 3.4, 0.5, [[("PACKAGE  ", {"color": TEAL}), ("truekm_pkg", {})]], size=18, color=WHITE, bold=True,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 4.35, 1.48, 4.6, 0.5, ["one entry point for the app"], size=16, color=SLATE, anchor=MSO_ANCHOR.MIDDLE)
procs = [("PROCEDURE", "record_inspection", "Saves a test: VERIFIED or FLAGGED"),
         ("PROCEDURE", "review_alert", "Officer closes a typo or confirms fraud"),
         ("PROCEDURE", "vehicle_history_report", "Buyer report + risk level (ref cursor)")]
funcs = [("FUNCTION", "get_last_reading", "Latest earlier reading of a vehicle"),
         ("FUNCTION", "rollback_risk_score", "Risk level from the reading history")]
for col_i, group in enumerate((procs, funcs)):
    for j, (kind, name, desc) in enumerate(group):
        xx, yy = 0.75 + col_i * 4.2, 2.2 + j * 1.52
        box(s, xx, yy, 3.95, 1.36, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, line=RGBColor(0xE2, 0xE8, 0xF0), radius=0.07)
        acc = TEAL if kind == "PROCEDURE" else AMBER
        box(s, xx, yy + 0.12, 0.08, 1.12, acc, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
        text(s, xx + 0.22, yy + 0.08, 3.6, 0.3, [kind], size=11, color=SLATE, bold=True)
        text(s, xx + 0.22, yy + 0.34, 3.65, 0.4, [name], size=18, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        text(s, xx + 0.22, yy + 0.78, 3.65, 0.5, [desc], size=15, color=SLATE)
# right column: outside the package
side = [("db", NAVY, "rescan_history", "Batch job: explicit cursor, BULK COLLECT LIMIT + FORALL"),
        ("gauge", NAVY, "Window functions", "LAG drops · RANK makes · NTILE mileage · LEAD gaps")]
for j, (ic, col, head, body) in enumerate(side):
    yy = 1.3 + j * 1.95
    box(s, 9.45, yy, 3.4, 1.8, LIGHT, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    stroke_icon(s, 9.9, yy + 0.45, 0.55, ic, col)
    text(s, 10.3, yy + 0.2, 2.5, 0.5, [head], size=18, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 9.65, yy + 0.8, 3.1, 0.95, [body], size=15, color=SLATE, spacing=0)
box(s, 9.45, 5.2, 3.4, 1.7, TEAL, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
text(s, 9.45, 5.28, 3.4, 0.85, ["131 / 131"], size=38, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 9.45, 6.08, 3.4, 0.75, ["tests passed", "normal · edge · invalid"], size=15, color=WHITE, align=PP_ALIGN.CENTER, spacing=0)
notes(s, "All the logic lives in one package, truekm_pkg, so the app has a single entry point. "
         "record_inspection saves a test and decides VERIFIED or FLAGGED. review_alert is the compliance decision: typo or fraud, protected by a SAVEPOINT. "
         "vehicle_history_report returns the buyer's report with its risk level as a ref cursor. "
         "Behind them, get_last_reading and rollback_risk_score do the lookups and the scoring. "
         "Outside the package, rescan_history is the batch job: an explicit cursor with BULK COLLECT LIMIT and FORALL. "
         "Window functions like LAG and RANK answer the business questions. 131 tests covering normal, edge and invalid cases: all passed. "
         "If asked: the procedures never commit; the caller does.")

# ============================================================ 7  Triggers, security and auditing
s = new_slide("Triggers, security and auditing", 7)
text(s, 0.55, 1.25, 9.0, 0.45, ["Data changes on INSPECTION: when are they allowed?"], size=20, color=NAVY, bold=True)
days = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
for i, d in enumerate(days):
    ok = i >= 5
    col = TEAL if ok else RED
    xx = 0.55 + i * 1.5
    box(s, xx, 1.8, 1.4, 1.2, col, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
    text(s, xx, 1.88, 1.4, 0.5, [d], size=20, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, xx, 2.42, 1.4, 0.45, ["ALLOWED" if ok else "DENIED"], size=14, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
box(s, 11.15, 1.8, 1.65, 1.2, AMBER, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
text(s, 11.15, 1.88, 1.65, 0.5, ["HOLIDAY"], size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 11.15, 2.42, 1.65, 0.45, ["DENIED"], size=14, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.55, 3.1, 12.3, 0.4, ["Compound trigger (no mutating-table error)  ·  weekday ORA-20101  ·  holiday ORA-20102  ·  clear message to the user"],
     size=14, color=SLATE)
badges = [("user", NAVY, "Roles", "Three roles. The buyer reads one view only."),
          ("code", TEAL, "Bind variables", "Injection input stays data, never SQL text."),
          ("log", AMBER, "Audit log", "Autonomous: DENIED attempts stay logged after rollback.")]
for i, (ic, col, head, body) in enumerate(badges):
    xx = 0.55 + i * 4.12
    card(s, xx, 3.7, 3.95, 1.9, accent=col)
    stroke_icon(s, xx + 0.7, 4.25, 0.7, ic, col)
    text(s, xx + 1.15, 3.95, 2.75, 0.6, [head], size=19, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, xx + 0.3, 4.72, 3.55, 0.85, [body], size=16, color=NAVY, spacing=0)
box(s, 0.55, 5.85, 12.25, 1.05, NAVY, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
stroke_icon(s, 1.05, 6.375, 0.6, "play", TEAL)
text(s, 1.5, 5.85, 11.2, 1.05, [[("Demo:  ", {"color": TEAL}),
                                ("test clock → Mon 14 Dec: DENIED → row in AUDIT_LOG → Sat 19 Dec: accepted", {})]],
     size=18, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Here the rule is: no data changes on weekdays or public holidays, only at weekends. The coloured row says it at a glance. "
         "A compound trigger on INSPECTION enforces it, which also avoids the mutating-table error. "
         "Let me show it rather than tell it. As the admin I set the test clock to Monday 14 December, try an insert, and it is DENIED with a clear message. "
         "Then I open the audit log: the DENIED row is there with user, time, table and operation, because the audit write is an autonomous transaction that survives the rollback. "
         "Boxing Day, 26 December, is denied as a holiday. Saturday 19 December is accepted. "
         "Security goes further: roles mean a buyer can only read one view, and every query uses bind variables, so an injection string is just data. "
         "Only the admin can move the clock; normal users cannot fake the date.")

# ============================================================ 8  Innovation (live demo)
s = new_slide("Innovation (live demo)", 8)
browser(s, os.path.join(SHOTS, "page1_buyer.png"), 0.45, 1.25, 6.6, 5.7)
text(s, 7.35, 1.25, 5.5, 0.5, [[("Streamlit", {"color": TEAL}), (" + python-oracledb → truekm_pkg", {})]], size=18, color=NAVY, bold=True,
     anchor=MSO_ANCHOR.MIDDLE)
demo = [("Check 543620007: ROLLBACK SUSPECTED, risk 25", RED),
        ("Record a lower reading: FLAGGED", AMBER),
        ("Review the alert", NAVY),
        ("Simulate a weekday: Blocked by TrueKm rule (ORA-20101)", RED),
        ("Show the Audit log", TEAL)]
for i, (t, col) in enumerate(demo):
    yy = 1.88 + i * 0.58
    box(s, 7.4, yy + 0.06, 0.42, 0.42, col, MSO_SHAPE.OVAL)
    text(s, 7.4, yy + 0.06, 0.42, 0.42, [str(i + 1)], size=15, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 7.95, yy, 4.9, 0.54, [t], size=15, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
browser(s, os.path.join(SHOTS, "page2c_inspector_denied.png"), 7.35, 4.85, 3.4, 1.75)
text(s, 7.35, 6.6, 3.4, 0.35, ["Denied change (ORA-20101)"], size=13, color=SLATE, bold=True, align=PP_ALIGN.CENTER)
text(s, 10.85, 5.0, 2.0, 1.5, ["Demo options: Rehearsal rolls back; Simulate a weekday sets the clock to Mon 14 Dec"], size=11, color=SLATE)
notes(s, "Now the live demo. I'll switch to the app; this slide is the map, and the screenshots are the backup if the network fails. "
         "The app is Streamlit with python-oracledb, connected to my PDB. It only shows data and sends input. The rules stay in PL/SQL. "
         "In the sidebar there are two Demo options. The Rehearsal toggle rolls back the result, so I can repeat the demo without changing data. "
         "The Simulate-a-weekday toggle sets the test clock to Monday 14 December. "
         "One: check vehicle 543620007. It shows ROLLBACK SUSPECTED, risk 25, with a drop of 110,799 miles. "
         "Two: as an inspector, record a lower reading. It comes back FLAGGED. "
         "Three: review the alert as the compliance officer. "
         "Four: switch on Simulate a weekday and try a change again. It is blocked by the TrueKm rule, ORA-20101. "
         "Five: show the Audit log, where the denied attempt is recorded.")

# ============================================================ 9  Results and data pipeline
s = new_slide("Results and data pipeline", 9)
box(s, 0.55, 1.25, 12.25, 4.05, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, line=RGBColor(0xE2, 0xE8, 0xF0), radius=0.02)
picture(s, IMG_PIPE, 0.65, 1.32, 12.05, 3.9)
for i, (big, small, col) in enumerate([("4,815", "inspections loaded", NAVY), ("2,162", "vehicles", NAVY),
                                       ("11", "alerts flagged for review", AMBER), ("131 / 131", "tests passed", TEAL)]):
    kpi(s, 0.55 + i * 3.1, 5.5, 2.9, 1.42, big, small, col)
notes(s, "This is the whole pipeline, left to right, top row then bottom row. Raw DfT MOT data; quality checks and the 3NF design; "
         "the PDB with its own tablespaces; external tables, then staging, clean and final tables, with CLEAN_LOG recording every step; "
         "then the PL/SQL package, the triggers and audit log, and the Streamlit app on top. "
         "The results: 4,815 inspections and 2,162 vehicles loaded, 11 odometer alerts flagged for review. "
         "Flagged, not proven fraud: that's the officer's decision. And 131 out of 131 tests passed.")

# ============================================================ 10  Conclusion and future work
s = new_slide("Conclusion and future work", 10)
text(s, 0.55, 1.25, 3.45, 0.4, ["CHALLENGE"], size=13, color=AMBER, bold=True)
text(s, 4.55, 1.25, 3.85, 0.4, ["HOW I SOLVED IT"], size=13, color=TEAL, bold=True)
pairs = [("No km / miles unit column", "Read 2022–23 as miles, documented"),
         ("Same-day tests: 52 vs 11 alerts", "Raw-file order (11), confirmed with owner"),
         ("Oracle on Apple Silicon", "Oracle XE 21c in a container"),
         ("Keeping the ERD in sync", "ERD generated from the live schema")]
for i, (ch, so) in enumerate(pairs):
    yy = 1.68 + i * 1.08
    card(s, 0.55, yy, 3.5, 0.92, accent=AMBER)
    text(s, 0.8, yy, 3.15, 0.92, [ch], size=16, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE, spacing=0)
    arrow(s, 4.13, yy + 0.27, 0.3, 0.38, SLATE)
    card(s, 4.55, yy, 3.85, 0.92, accent=TEAL)
    text(s, 4.8, yy, 3.5, 0.92, [so], size=16, color=NAVY, anchor=MSO_ANCHOR.MIDDLE, spacing=0)
text(s, 0.55, 6.1, 7.85, 0.85, [[("TrueKm records, flags, audits and verifies, ", {}), ("inside the database.", {"color": TEAL})]],
     size=20, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
# future work
box(s, 8.75, 1.25, 4.05, 2.35, LIGHT, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
text(s, 8.95, 1.35, 3.7, 0.4, ["FUTURE WORK"], size=13, color=SLATE, bold=True)
for j, fw in enumerate(["Tolerance for small same-day drops", "More years of MOT data", "Rwanda inspection-centre data"]):
    yy = 1.8 + j * 0.58
    box(s, 8.98, yy + 0.17, 0.16, 0.16, TEAL, MSO_SHAPE.OVAL)
    text(s, 9.25, yy, 3.45, 0.5, [fw], size=16, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
# thank you
box(s, 8.75, 3.8, 4.05, 3.1, NAVY, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
picture(s, LOGO_WHITE, 9.05, 4.0, 3.45, 1.05)
text(s, 8.85, 5.05, 3.85, 0.8, ["Thank you"], size=36, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 8.85, 5.8, 3.85, 0.55, ["Questions?"], size=24, color=TEAL, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 8.85, 6.38, 3.85, 0.4, ["PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL"], size=11, color=LIGHT, align=PP_ALIGN.CENTER)
notes(s, "To conclude: TrueKm records inspections, flags rollback inside the database, audits every denied action and shows the buyer a verified report. "
         "Four challenges, four fixes. The MOT file has no unit column, so I read 2022 and 2023 as miles and documented it. "
         "Same-day tests have no reliable order: ordering by test ID gives 52 alerts, but 43 are same-day pairs only 1 to 8 miles apart, "
         "so I kept the raw-file order, which gives 11, and the project owner confirmed it. "
         "Oracle doesn't run natively on Apple Silicon, so I ran Oracle XE 21c in a container with colima and docker. "
         "And I generate the ERD from the live schema, so it never drifts. "
         "Next: a tolerance for small same-day drops, more years of data, and a real Rwandan inspection centre. "
         "Thank you. I'm happy to take your questions.")

assert len(prs.slides) == 10, len(prs.slides)
prs.save(OUT)
print("saved", OUT)
