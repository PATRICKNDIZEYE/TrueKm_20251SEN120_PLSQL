#!/usr/bin/env python3
"""Builds the 10-slide TrueKm final presentation (Phase VII, Task 5): lean, one message per slide.

Name: Patrick Ndizeye | ID: 20251SEN120 | Group: C | Project: TrueKm
Usage (from any directory): python3 docs/presentation/make_presentation.py
Then render the previews: zsh docs/presentation/render_preview.sh
Needs python-pptx and Pillow (pip install python-pptx pillow, ideally inside a venv).

Design rules: docs/presentation/DESIGN_NOTES.md. In short: one message per slide, stated in a full-sentence
action title of at most two lines; one big visual or big number carries the slide; about 30 words of body
text or fewer, at most 3 short points; body text 18 pt or larger; the detail lives in the speaker notes
(60-120 words each); a minimal footer (small logo + page number). The script prints the word counts and
stops if a slide breaks the limits.
Brand and palette: assets/brand/README.md ("Presentation palette").
Every figure comes from the repository (README.md, docs/PHASE_DETAILS.md, tests/test_results.md,
screenshots/phase4_10_output.txt, docs/research/research_log.md).
"""
import os
import re
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "generated", "TrueKm_generated_deck.pptx")  # never the student's final deck
P = lambda rel: os.path.join(ROOT, rel)
IMG_ERD = P("docs/design/erd.png")
IMG_BP = P("docs/business_process/business_process_diagram.png")
IMG_PIPE = P("docs/pipeline/data_pipeline.png")
IMG_APP = P("innovation/screenshots/page1_buyer.png")
LOGO = P("assets/brand/truekm_logo.png")
GITHUB = "github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL"

# Presentation palette (assets/brand/README.md): navy is the only accent; status colours only for tiny highlights
NAVY = RGBColor(0x0B, 0x1F, 0x3A)
BODY = RGBColor(0x33, 0x41, 0x55)
SLATE = RGBColor(0x64, 0x74, 0x8B)
RULE = RGBColor(0xCB, 0xD5, 0xE1)
HAIR = RGBColor(0xE2, 0xE8, 0xF0)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xB9, 0x1C, 0x1C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Helvetica Neue"              # brand font is Inter; Helvetica Neue is the system fallback on macOS
FONT_MED = "Helvetica Neue Medium"   # semibold weight for titles and numbers

# Grid: 13.333 x 7.5 in, 0.8 in side margins, title band at the top, content band 2.1-6.55 in, footer at 6.95 in
W, H = 13.333, 7.5
LM = RM = 0.8
CW = W - LM - RM
TITLE_Y, TITLE_H, TITLE_PT = 0.62, 1.1, 28
TOP, BOTTOM = 2.1, 6.55
FOOT_Y = 6.95
COL = CW / 12                        # 12-column grid
GUT = 0.5

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
TITLE_ONLY = prs.slide_layouts[5]    # keeps a real title placeholder on every slide (accessibility, outline view)


# ----------------------------------------------------------------- helpers
def text(slide, x, y, w, h, paras, size=18, color=BODY, font=FONT, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=0, line_spacing=None, name=None):
    """paras: list of str, or list of runs [(str, {size, color, font}), ...]."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        if line_spacing:
            p.line_spacing = line_spacing
        for run in (para if isinstance(para, list) else [para]):
            t, o = (run, {}) if isinstance(run, str) else run
            r = p.add_run(); r.text = t
            f = r.font
            f.name = o.get("font", font); f.size = Pt(o.get("size", size)); f.bold = False
            f.color.rgb = o.get("color", color)
    return tb


def label(slide, x, y, w, s):
    """Small caps-style section label (slate, letter-spaced)."""
    tb = text(slide, x, y, w, 0.3, [s.upper()], size=13, color=SLATE, font=FONT_MED)
    tb.text_frame.paragraphs[0].runs[0].font._rPr.set("spc", "120")
    return tb


def hline(slide, x, y, w, color=HAIR, weight=0.75):
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x + w), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(weight)
    ln.shadow.inherit = False
    return ln


def vline(slide, x, y, h, color=HAIR, weight=0.75):
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x), Inches(y + h))
    ln.line.color.rgb = color; ln.line.width = Pt(weight)
    ln.shadow.inherit = False
    return ln


def arrow(slide, x1, y, x2, color=RULE):
    ln = hline(slide, x1, y, x2 - x1, color, 1.25)
    end = etree.SubElement(ln.line._get_or_add_ln(), qn("a:tailEnd"))
    end.set("type", "triangle"); end.set("w", "med"); end.set("len", "med")
    return ln


def circle(slide, cx, cy, r, n, size=15):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - r), Inches(cy - r), Inches(2 * r), Inches(2 * r))
    c.fill.solid(); c.fill.fore_color.rgb = NAVY
    c.line.fill.background(); c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r_ = p.add_run(); r_.text = str(n)
    r_.font.name, r_.font.size, r_.font.color.rgb = FONT_MED, Pt(size), WHITE
    return c


def picture(slide, path, x, y, w, h, align="center", valign="top", border=True, crop=(0, 0, 0, 0)):
    """Image scaled to fit the box (aspect kept), optional crop (l, t, r, b fractions), thin grey border.
    Returns (x, y, w, h) of the placed picture in inches."""
    iw, ih = Image.open(path).size
    cl, ct, cr, cb = crop
    iw_c, ih_c = iw * (1 - cl - cr), ih * (1 - ct - cb)
    s = min(w / iw_c, h / ih_c)
    pw, ph = iw_c * s, ih_c * s
    px = x + (w - pw) / 2 if align == "center" else x
    py = y if valign == "top" else y + (h - ph) / 2
    pic = slide.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph))
    pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = cl, ct, cr, cb
    if border:
        pic.line.color.rgb = HAIR; pic.line.width = Pt(0.75)
    return px, py, pw, ph


def table(slide, x, y, w, col_w, rows, size=20, head_size=13, row_h=0.62, colors=None):
    """Real PowerPoint table: slate header, navy header rule, thin grey row rules, no fills."""
    nr, nc = len(rows), len(rows[0])
    gs = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    tbl = gs.table
    tblPr = tbl._tbl.tblPr
    tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # "No Style, Table Grid"; borders set per cell below
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i in range(nr):
        tbl.rows[i].height = Inches(row_h)
        for j in range(nc):
            cell = tbl.cell(i, j)
            cell.fill.background()
            cell.margin_left = Inches(0.1 if j else 0.0); cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run(); r.text = rows[i][j]
            f = r.font
            if i == 0:
                f.name, f.size, f.color.rgb = FONT_MED, Pt(head_size), SLATE
                r.font._rPr.set("spc", "120")
            else:
                f.name, f.size = FONT, Pt(size)
                f.color.rgb = (colors or {}).get((i, j), BODY)
                if (i, j) in (colors or {}):
                    f.name = FONT_MED
            tcPr = cell._tc.get_or_add_tcPr()
            for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                old = tcPr.find(qn(tag))
                if old is not None:
                    tcPr.remove(old)
            for tag, show, clr, wpt in (("a:lnL", False, None, 0), ("a:lnR", False, None, 0),
                                       ("a:lnT", False, None, 0),
                                       ("a:lnB", True, "0B1F3A" if i == 0 else "CBD5E1", 1.0 if i == 0 else 0.75)):
                ln = etree.SubElement(tcPr, qn(tag))
                if show:
                    ln.set("w", str(int(Pt(wpt)))); ln.set("cmpd", "sng")
                    sf = etree.SubElement(ln, qn("a:solidFill")); c = etree.SubElement(sf, qn("a:srgbClr")); c.set("val", clr)
                else:
                    ln.set("w", "0"); etree.SubElement(ln, qn("a:noFill"))
            nf = tcPr.find(qn("a:noFill"))
            if nf is not None and tcPr.index(nf) < 4:
                tcPr.remove(nf); tcPr.append(nf)
    return gs


def stat(slide, x, y, w, big, small, num_size=44, color=NAVY, label_size=18):
    """Big number with a short label underneath; no box."""
    nh = num_size / 72 * 1.2
    text(slide, x, y, w, nh, [big], size=num_size, color=color, font=FONT_MED, anchor=MSO_ANCHOR.BOTTOM)
    text(slide, x, y + nh + 0.08, w, 0.8, [small], size=label_size, color=SLATE, line_spacing=1.05)


def fade(slide):
    """Subtle, fast fade (p:transition goes right after p:clrMapOvr / p:cSld)."""
    el = etree.fromstring('<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="fast"><p:fade/></p:transition>')
    anchor = slide._element.find(qn("p:clrMapOvr"))
    if anchor is None:
        anchor = slide._element.find(qn("p:cSld"))
    anchor.addnext(el)


def notes(slide, script):
    slide.notes_slide.notes_text_frame.text = script


def set_title(slide, title, x, y, w, h, size, color=NAVY):
    t = slide.shapes.title
    t.left, t.top, t.width, t.height = Inches(x), Inches(y), Inches(w), Inches(h)
    tf = t.text_frame
    tf.text = title
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT; p.line_spacing = 1.02
    f = p.runs[0].font
    f.name, f.size, f.bold, f.color.rgb = FONT_MED, Pt(size), False, color


def footer(slide, number):
    """Minimal footer: small logo bottom-left, page number bottom-right. Shape names start with 'Footer'."""
    lw = 1.0
    pic = slide.shapes.add_picture(LOGO, Inches(LM), Inches(FOOT_Y), Inches(lw))
    pic.name = "Footer Logo"
    text(slide, W - RM - 1.0, FOOT_Y + 0.06, 1.0, 0.25, [str(number)], size=12, color=SLATE,
         align=PP_ALIGN.RIGHT, name="Footer Page Number")


def new_slide(number, title):
    """White content slide: action title (max 2 lines), short navy accent rule, minimal footer."""
    s = prs.slides.add_slide(TITLE_ONLY)
    set_title(s, title, LM, TITLE_Y, CW - 0.5, TITLE_H, TITLE_PT)
    hline(s, LM, TITLE_Y + TITLE_H + 0.12, 0.6, NAVY, 2.0)
    footer(s, number)
    fade(s)
    return s


# ============================================================ 1  Title
s = prs.slides.add_slide(TITLE_ONLY)
s.shapes.add_picture(LOGO, Inches(LM), Inches(0.75), Inches(2.2))
set_title(s, "TrueKm: Vehicle Inspection History and Odometer Fraud Detection System", LM, 2.35, 10.6, 1.6, 40)
text(s, LM, 4.15, 10.6, 0.5, ["The database itself catches a rolled-back odometer."], size=22, color=SLATE)
hline(s, LM, 5.2, 0.6, NAVY, 2.0)
text(s, LM, 5.45, 11.0, 0.4, ["Patrick Ndizeye  ·  20251SEN120  ·  Group C"], size=18, color=NAVY, font=FONT_MED)
text(s, LM, 5.9, 11.0, 0.4, ["INSY 8311 Database Development with PL/SQL  ·  Instructor Eric Maniraguha  ·  December 2026"],
     size=14, color=SLATE)
fade(s)
notes(s, "Good morning. I'm Patrick Ndizeye, student 20251SEN120, Group C, in INSY 8311 Database Development with PL/SQL, "
         "taught by Eric Maniraguha. My project is TrueKm, a vehicle inspection history and odometer fraud detection system. "
         "In one sentence: a used-car buyer gets a verified mileage history, and the Oracle database itself catches a rolled-back "
         "odometer, so no person has to remember to check. Everything I show today runs live on my own pluggable database, "
         "c_20251sen120_patrick_tkm_db, and the full code, data and documentation are on GitHub. "
         "I will go through the problem, the solution, the design, the PL/SQL, a live demo and the results.")

# ============================================================ 2  Problem
s = new_slide(2, "Buyers cannot check mileage, and rollback fraud costs EU buyers at least €1.31 bn")
stat(s, LM, TOP + 0.35, 6.2, "€1.31 bn", "estimated cost to EU buyers, at least", num_size=88, label_size=20)
vline(s, LM + 7.0, TOP + 0.4, 3.3)
rx = LM + 7.6
stat(s, rx, TOP + 0.35, 4.3, "Up to 50%", "of cross-border cars possibly affected", num_size=40)
stat(s, rx, TOP + 2.25, 4.3, "≈ €3,000", "extra paid per affected car", num_size=40)
text(s, LM, BOTTOM - 0.15, CW, 0.3, ["Source: Heflich (2018), European Parliament (EPRS)"], size=12, color=SLATE)
notes(s, "A buyer looks at the dashboard and trusts the number, but nobody can check it. "
         "The European Parliamentary Research Service estimates that up to half of cross-border used cars in the EU may have a "
         "manipulated odometer, adding about three thousand euros per car and costing buyers at least 1.31 billion euros. "
         "The reading is wound back between inspections, and there is no single history to compare. "
         "In Rwanda there is no age limit on imported light-duty vehicles, and I found no public inspection dataset, "
         "so I used UK MOT data, which has the same structure. One caveat shapes the design: a lower reading can be a typing error, "
         "so TrueKm flags it for review and never deletes it.")

# ============================================================ 3  Solution
s = new_slide(3, "TrueKm flags rolled-back readings inside the database and shows buyers a verified history")
steps = [("Record", "Inspector saves reading"), ("Detect", "Lower reading FLAGGED"),
         ("Review", "Officer: typo or fraud"), ("Verify", "Buyer sees history")]
sw, gap = (CW - 3 * 0.6) / 4, 0.6
for i, (head, line) in enumerate(steps):
    x = LM + i * (sw + gap)
    circle(s, x + 0.28, TOP + 1.2, 0.28, i + 1, size=16)
    text(s, x, TOP + 1.75, sw, 0.5, [head], size=28, color=NAVY, font=FONT_MED)
    text(s, x, TOP + 2.35, sw + gap - 0.2, 0.8, [line], size=18, color=BODY, line_spacing=1.05)
    if i < 3:
        arrow(s, x + 0.7, TOP + 1.2, x + sw + gap - 0.1)
hline(s, LM, TOP + 3.45, CW)
text(s, LM, TOP + 3.7, CW, 0.5, ["Every rule lives in Oracle."], size=22, color=NAVY, font=FONT_MED)
notes(s, "TrueKm answers the problem in four steps. Record: the inspector saves every test and its odometer reading through "
         "the procedure record_inspection. Detect: if the new reading is lower than the last valid one, the database saves it as "
         "FLAGGED, opens an odometer alert and writes an audit row. Nothing is deleted. Review: a compliance officer decides "
         "whether it was a typing error or suspected fraud. Verify: the buyer types a vehicle ID and gets the full history with "
         "a risk level. The key design choice is the last line: every rule lives in Oracle, not in the app, so the app cannot skip a check. "
         "My five objectives map onto the next slides.")

# ============================================================ 4  Data and database design
s = new_slide(4, "Real UK MOT data is normalised into 14 tables in 3NF with 124 enforced constraints")
sx = CW / 3
for i, (big, small) in enumerate([("4,815", "real MOT inspections"), ("14", "tables in 3NF"), ("124", "constraints, all enforced")]):
    if i:
        vline(s, LM + i * sx - 0.3, TOP + 0.05, 1.2)
    stat(s, LM + i * sx, TOP - 0.05, sx - 0.6, big, small, num_size=44)
px, py, pw, ph = picture(s, IMG_ERD, LM, TOP + 1.55, CW, BOTTOM - TOP - 1.85)
text(s, LM, py + ph + 0.08, CW, 0.3, ["ERD generated from the live schema"], size=12, color=SLATE)
notes(s, "The data is real: the UK Department for Transport's anonymised MOT results, under the Open Government Licence. "
         "The 2023 results file alone is 1.2 gigabytes, so I loaded a vehicle-based sample: 4,815 inspections of 2,162 vehicles, "
         "and 6,939 failure items after removing 17 exact duplicates. I normalised it from UNF to third normal form, "
         "which gives 14 tables, protected by 124 constraints: 82 checks, 14 primary keys, 10 unique and 18 foreign keys, "
         "all enabled and validated. INSPECTION is the hub: a vehicle has many inspections, and an inspection has failure items "
         "and at most one alert. The ERD is generated from the live schema, so it cannot drift from the database.")

# ============================================================ 5  Business process
s = new_slide(5, "A lower reading is never silently accepted: it is flagged, audited and reviewed")
px, py, pw, ph = picture(s, IMG_BP, LM, TOP, 7.2, BOTTOM - TOP - 0.35, align="left")
text(s, LM, py + ph + 0.08, pw, 0.3, ["BPMN swimlane: inspector, database, officer, buyer"], size=12, color=SLATE)
rx = LM + pw + 0.7
rw = W - RM - rx
for i, line in enumerate(["Lower reading saved as FLAGGED", "Alert opened and audited", "Officer decides: typo or fraud"]):
    yy = TOP + 0.55 + i * 1.15
    circle(s, rx + 0.24, yy + 0.2, 0.24, i + 1, size=14)
    text(s, rx + 0.7, yy, rw - 0.7, 0.9, [line], size=20, color=BODY, line_spacing=1.05)
notes(s, "This swimlane is the whole business process, with four actors: the inspector, the database, the compliance officer "
         "and the buyer. The inspector enters the vehicle and the reading. The database compares it with the last valid reading: "
         "equal or higher is saved as VERIFIED. Lower is saved as FLAGGED, an alert is opened and the action is written to the "
         "audit log. The compliance officer then decides: a typing error, so the bad reading is archived, or suspected fraud, "
         "so the warning is confirmed. Finally the buyer sees the verified history. The point is that the first check is "
         "automatic and cannot be skipped.")

# ============================================================ 6  PL/SQL approach
s = new_slide(6, "One package, truekm_pkg, holds every business rule, and all 131 tests pass")
bx, bw_ = LM, 6.4
box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(TOP), Inches(bw_), Inches(4.2))
box.adjustments[0] = 0.03
box.fill.background(); box.line.color.rgb = RULE; box.line.width = Pt(1.0); box.shadow.inherit = False
text(s, bx + 0.45, TOP + 0.35, bw_ - 0.9, 0.5, ["truekm_pkg"], size=24, color=NAVY, font=FONT_MED)
hline(s, bx + 0.45, TOP + 0.98, bw_ - 0.9)
subs = ["record_inspection", "review_alert", "vehicle_history_report", "get_last_reading", "rollback_risk_score"]
for i, sp in enumerate(subs):
    text(s, bx + 0.45, TOP + 1.2 + i * 0.55, bw_ - 0.9, 0.45, [sp], size=19, color=BODY, font="Menlo")
rx = LM + bw_ + 1.0
stat(s, rx, TOP + 0.6, W - RM - rx, "131 / 131", "automated tests passed", num_size=72, label_size=22)
notes(s, "All the business logic lives in one package, truekm_pkg, so the app has a single entry point and no rules of its own. "
         "record_inspection saves a test and decides VERIFIED or FLAGGED. review_alert is the officer's decision. "
         "vehicle_history_report returns the buyer's report through a ref cursor. get_last_reading and rollback_risk_score do "
         "the lookup and the scoring: 25 points per open alert, 50 per confirmed fraud. Outside the package, rescan_history is "
         "the batch job with an explicit cursor, BULK COLLECT with LIMIT and FORALL, and window functions such as LAG and RANK "
         "answer the analytical questions. 131 tests cover normal, edge and invalid cases, and all pass. "
         "The procedures never commit; the caller decides.")

# ============================================================ 7  Triggers, security and auditing
s = new_slide(7, "Data changes are allowed only at weekends, and every denied attempt is still audited")
table(s, LM, TOP + 0.2, 6.6, [2.9, 1.8, 1.9], [
    ["DAY", "RESULT", "ERROR"],
    ["Monday–Friday", "Denied", "ORA-20101"],
    ["Saturday–Sunday", "Allowed", "–"],
    ["Public holiday", "Denied", "ORA-20102"],
], size=20, row_h=0.72, colors={(1, 1): RED, (2, 1): TEAL, (3, 1): RED})
rx = LM + 6.6 + 1.0
rw = W - RM - rx
for i, (head, line) in enumerate([("Compound trigger", "on INSPECTION enforces the rule"),
                                  ("Autonomous audit log", "keeps denied attempts after rollback")]):
    yy = TOP + 0.25 + i * 1.6
    text(s, rx, yy, rw, 0.45, [head], size=22, color=NAVY, font=FONT_MED)
    text(s, rx, yy + 0.5, rw, 0.8, [line], size=18, color=BODY, line_spacing=1.05)
    if i == 0:
        hline(s, rx, yy + 1.25, rw)
notes(s, "The rule: no data changes on weekdays or public holidays, only at weekends, and the table says it all. "
         "A compound trigger on INSPECTION enforces it, which also avoids the mutating-table error ORA-04091. "
         "Holidays come from a HOLIDAYS table. The audit write is an autonomous transaction, so a denied attempt stays logged even "
         "though the change itself is rolled back. Security goes further: three roles give least privilege, the buyer can read "
         "one view only, and every query uses bind variables. In the demo I set the test clock to Monday 14 December, try an "
         "insert, and it is denied with ORA-20101; the audit log shows the denied row. Saturday 19 December is accepted.")

# ============================================================ 8  Innovation (live demo)
s = new_slide(8, "The Streamlit app shows a buyer a verified history, while every rule stays in Oracle")
APP_CROP = (0, 0, 0, 0.242)  # header, verdict, risk and mileage chart; the history table is shown live
px, py, pw, ph = picture(s, IMG_APP, LM, TOP, 6.0, BOTTOM - TOP - 0.35, align="left", crop=APP_CROP)
text(s, LM, py + ph + 0.08, pw, 0.3, ["Vehicle 543620007: a 110,799-mile drop, flagged"], size=12, color=SLATE)
rx = LM + pw + 0.8
rw = W - RM - rx
label(s, rx, TOP + 0.1, rw, "Live demo")
for i, line in enumerate(["Check vehicle 543620007: risk 25 / 100", "Record a lower reading: FLAGGED",
                          "Weekday change: blocked, audited"]):
    yy = TOP + 0.75 + i * 1.15
    circle(s, rx + 0.24, yy + 0.2, 0.24, i + 1, size=14)
    text(s, rx + 0.7, yy, rw - 0.7, 0.9, [line], size=20, color=BODY, line_spacing=1.05)
notes(s, "Now the live demo; the screenshot is the backup if anything fails. The app is Streamlit with python-oracledb, "
         "connected to my PDB. It only displays data and sends input with bind variables; the rules stay in PL/SQL. "
         "First, I check vehicle 543620007, a Ford Transit: rollback suspected, risk 25 out of 100, after a drop of 110,799 miles. "
         "Second, as an inspector I record a lower reading, and it comes back FLAGGED; then, as the compliance officer, I review "
         "the alert. Third, I switch on Simulate a weekday and try a change: the database blocks it with ORA-20101, and the audit "
         "log shows the denied attempt. Rehearsal mode rolls everything back, so the demo can be repeated.")

# ============================================================ 9  Results and data pipeline
s = new_slide(9, "The pipeline loads 4,815 inspections, flags 11 for review and passes all 131 tests")
PIPE_CROP = (0.0, 0.165, 0.0, 0.06)  # drop the image's own title block and bottom margin (image stays byte-identical)
px, py, pw, ph = picture(s, IMG_PIPE, LM, TOP - 0.1, CW, 3.6, border=False, crop=PIPE_CROP)
sx = CW / 3
yy = py + ph + 0.25
for i, (big, small, col) in enumerate([("4,815", "inspections loaded", NAVY), ("11", "readings flagged for review", AMBER),
                                       ("131 / 131", "tests passed", TEAL)]):
    if i:
        vline(s, LM + i * sx - 0.3, yy + 0.05, 0.95)
    stat(s, LM + i * sx, yy - 0.05, sx - 0.6, big, small, num_size=32, label_size=16)
notes(s, "This is the whole pipeline, Phase 0 to VII, read left to right on both rows. The raw DfT MOT files; quality checks "
         "and the 3NF design; the pluggable database with its own tablespaces; then external tables, staging, cleaning and the "
         "14 final tables, with CLEAN_LOG recording every step. Then the package, the triggers and audit log, and the app on top. "
         "The band at the bottom is the short version: raw data, Oracle PDB, PL/SQL rules, app. "
         "The results: 4,815 inspections and 2,162 vehicles loaded, 6,939 failure items after removing duplicates, and 11 "
         "odometer readings flagged for review. Flagged, not proven fraud: that is the officer's decision. And 131 out of 131 tests pass.")

# ============================================================ 10  Conclusion and future work
s = new_slide(10, "TrueKm verifies mileage inside the database; the next step is real Rwandan data")
label(s, LM, TOP + 0.1, 6.5, "Next steps")
for i, line in enumerate(["Tolerance for small same-day drops", "More years of MOT data", "Pilot with a Rwandan inspection centre"]):
    yy = TOP + 0.75 + i * 0.95
    circle(s, LM + 0.24, yy + 0.2, 0.24, i + 1, size=14)
    text(s, LM + 0.7, yy, 6.0, 0.6, [line], size=20, color=BODY)
vline(s, LM + 6.5, TOP + 0.15, 3.2)
rx = LM + 7.0
text(s, rx, TOP + 0.8, W - RM - rx, 0.9, ["Questions?"], size=44, color=NAVY, font=FONT_MED)
text(s, rx, TOP + 1.8, W - RM - rx, 0.6, [GITHUB], size=12, color=SLATE)
notes(s, "To conclude: TrueKm records inspections, flags rollback inside the database, audits every denied action and shows the "
         "buyer a verified report. Four challenges, four fixes. The MOT file has no unit column, so I read 2022 and 2023 as miles. "
         "Same-day tests have no reliable order: ordering by test ID gives 52 alerts, but 43 are same-day pairs only 1 to 8 miles "
         "apart, so I kept the raw-file order, which gives 11, and the project owner confirmed it. Oracle does not run natively on "
         "Apple Silicon, so I used Oracle XE 21c in a container. "
         "Next: a tolerance for small same-day drops, more years of data, and a Rwandan pilot. Thank you; questions are welcome.")

assert len(prs.slides) == 10, len(prs.slides)


# ----------------------------------------------------------------- lean checks
def body_words(slide):
    """Words on the slide, excluding the title placeholder and the footer shapes (tables included)."""
    n = 0
    for sh in slide.shapes:
        if sh == slide.shapes.title or sh.name.startswith("Footer"):
            continue
        if sh.has_text_frame:
            n += len(sh.text_frame.text.split())
        if sh.has_table:
            n += sum(len(c.text.split()) for r in sh.table.rows for c in r.cells)
    return n


problems = []
print("slide  body-words  notes-words  title-words")
for i, sl in enumerate(prs.slides, 1):
    bw = body_words(sl)
    nw = len(sl.notes_slide.notes_text_frame.text.split())
    tw = len(sl.shapes.title.text_frame.text.split())
    print(f"{i:>5}  {bw:>10}  {nw:>11}  {tw:>11}")
    if bw > 30 and i != 1:
        problems.append(f"slide {i}: {bw} body words")
    if not 60 <= nw <= 120:
        problems.append(f"slide {i}: {nw} notes words")
assert not problems, problems
os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print("saved", OUT)
