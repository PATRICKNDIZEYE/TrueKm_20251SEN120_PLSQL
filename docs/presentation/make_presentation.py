#!/usr/bin/env python3
"""Builds the 10-slide TrueKm final presentation (Phase VII, Task 5): calm, typographic, evidence-led.

Name: Patrick Ndizeye | ID: 20251SEN120 | Group: C | Project: TrueKm
Usage (from any directory): python3 docs/presentation/make_presentation.py
Then render the previews: zsh docs/presentation/render_preview.sh
Needs python-pptx and Pillow (pip install python-pptx pillow, ideally inside a venv).
Style: white content slides, one navy accent, action titles (full-sentence takeaways), real tables and metric rows,
status colours only for small data highlights. Brand and palette: assets/brand/README.md ("Presentation palette").
Every figure on the slides comes from the repository (README.md, tests/test_results.md, screenshots/phase4_10_output.txt).
"""
import os
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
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
IMG_APP = P("innovation/screenshots/page1_buyer.png")
LOGO = P("assets/brand/truekm_logo.png")
GITHUB = "github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL"
FOOTER = "TrueKm  ·  Patrick Ndizeye  ·  20251SEN120  ·  Group C"

# Presentation palette (assets/brand/README.md): one navy accent, greys, dark status colours for tiny highlights only
NAVY = RGBColor(0x0B, 0x1F, 0x3A)
BODY = RGBColor(0x33, 0x41, 0x55)
SLATE = RGBColor(0x64, 0x74, 0x8B)
RULE = RGBColor(0xCB, 0xD5, 0xE1)
HAIR = RGBColor(0xE2, 0xE8, 0xF0)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xB9, 0x1C, 0x1C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Helvetica Neue"          # brand font is Inter; Helvetica Neue is the system fallback on macOS
FONT_MED = "Helvetica Neue Medium"  # "semibold" weight for titles and numbers

W, H = 13.333, 7.5
LM, RM = 0.65, 0.65              # generous left / right margins
CW = W - LM - RM                 # content width
TOP = 2.0                        # content starts below the title rule

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
TITLE_ONLY = prs.slide_layouts[5]  # keeps a real title placeholder on every slide (accessibility, outline view)


# ----------------------------------------------------------------- helpers
def text(slide, x, y, w, h, paras, size=16, color=BODY, bold=False, font=FONT, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=6, line_spacing=None):
    """paras: list of str, or list of runs [(str, {size, color, bold, font}), ...]."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0)
    tf.margin_top = tf.margin_bottom = Inches(0)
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
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = o.get("color", color)
    return tb


def bullets(slide, x, y, w, h, items, size=17, gap=12, marker="–"):
    """Plain hanging-indent bullets: a slate dash, then the text (first words may be emphasised)."""
    tb = text(slide, x, y, w, h, [""], size=size)
    tf = tb.text_frame
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.08
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.28))); pPr.set("indent", str(-Inches(0.28)))
        # schema order after lnSpc / spcBef / spcAft: buClr, buFont, buChar
        bc = etree.SubElement(pPr, qn("a:buClr")); c = etree.SubElement(bc, qn("a:srgbClr")); c.set("val", "64748B")
        bu = etree.SubElement(pPr, qn("a:buFont")); bu.set("typeface", FONT)
        b = etree.SubElement(pPr, qn("a:buChar")); b.set("char", marker)
        runs = item if isinstance(item, list) else [item]
        for run in runs:
            t, o = (run, {}) if isinstance(run, str) else run
            r = p.add_run(); r.text = t
            r.font.name = o.get("font", FONT); r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", False); r.font.color.rgb = o.get("color", BODY)
    return tb


def hline(slide, x, y, w, color=RULE, weight=0.75):
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x + w), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(weight)
    ln.shadow.inherit = False
    return ln


def vline(slide, x, y, h, color=HAIR, weight=0.75):
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x), Inches(y + h))
    ln.line.color.rgb = color; ln.line.width = Pt(weight)
    ln.shadow.inherit = False
    return ln


def picture(slide, path, x, y, w, h, align="center", valign="top", border=True, crop=(0, 0, 0, 0)):
    """Image scaled to fit the box (aspect kept), optional crop (l, t, r, b fractions) and a thin grey border.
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
        pic.line.color.rgb = RULE; pic.line.width = Pt(0.75)
    return px, py, pw, ph


def table(slide, x, y, w, col_w, rows, size=14, head_size=11, row_h=0.42, colors=None, bold_first=False):
    """Real PowerPoint table: small-caps slate header, navy header rule, thin grey row rules, no fills.
    colors: {(r, c): RGBColor} for small status highlights."""
    nr, nc = len(rows), len(rows[0])
    gs = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    tbl = gs.table
    tblPr = tbl._tbl.tblPr
    tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # "No Style, Table Grid"; borders are set per cell below
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i in range(nr):
        tbl.rows[i].height = Inches(row_h)
        for j in range(nc):
            cell = tbl.cell(i, j)
            cell.fill.background()
            cell.margin_left = Inches(0.08 if j else 0.02); cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.word_wrap = True
            val = rows[i][j]
            runs = val if isinstance(val, list) else [val]
            p = tf.paragraphs[0]
            for run in runs:
                t, o = (run, {}) if isinstance(run, str) else run
                r = p.add_run(); r.text = t
                f = r.font
                if i == 0:
                    f.name, f.size, f.bold, f.color.rgb = FONT_MED, Pt(head_size), False, SLATE
                else:
                    f.name = o.get("font", FONT_MED if (bold_first and j == 0) else FONT)
                    f.size = Pt(o.get("size", size)); f.bold = False
                    f.color.rgb = o.get("color", (colors or {}).get((i, j), NAVY if (bold_first and j == 0) else BODY))
            # borders: only horizontal rules
            tcPr = cell._tc.get_or_add_tcPr()
            for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                old = tcPr.find(qn(tag))
                if old is not None:
                    tcPr.remove(old)
            for tag, show, clr, wpt in (("a:lnL", False, None, 0), ("a:lnR", False, None, 0),
                                       ("a:lnT", i == 0, "0B1F3A", 1.0),
                                       ("a:lnB", True, "0B1F3A" if i == 0 else "CBD5E1", 1.0 if i == 0 else 0.75)):
                ln = etree.SubElement(tcPr, qn(tag))
                if show:
                    ln.set("w", str(int(Pt(wpt)))); ln.set("cmpd", "sng")
                    sf = etree.SubElement(ln, qn("a:solidFill")); c = etree.SubElement(sf, qn("a:srgbClr")); c.set("val", clr)
                else:
                    ln.set("w", "0"); etree.SubElement(ln, qn("a:noFill"))
            # schema order: lnL lnR lnT lnB ... then fill; move the noFill cell fill after the borders
            nf = tcPr.find(qn("a:noFill"))
            if nf is not None and tcPr.index(nf) < 4:
                tcPr.remove(nf); tcPr.append(nf)
    return gs


def metrics(slide, x, y, w, items, num_size=28, label_size=11, gap=0.0):
    """Clean metric row: big navy number, small grey label, no boxes; thin vertical separators."""
    n = len(items)
    cw = w / n
    for i, it in enumerate(items):
        big, small = it[0], it[1]
        col = it[2] if len(it) > 2 else NAVY
        xx = x + i * cw
        pad = 0 if i == 0 else 0.22
        text(slide, xx + pad, y, cw - pad - 0.1, 0.5, [big], size=num_size, color=col, font=FONT_MED, anchor=MSO_ANCHOR.BOTTOM)
        text(slide, xx + pad, y + 0.56, cw - pad - 0.1, 0.45, [small], size=label_size, color=SLATE, spacing=0)
        if i:
            vline(slide, xx, y + 0.05, 0.92)


def fade(slide):
    """Subtle, fast fade (p:transition goes right after p:clrMapOvr / p:cSld)."""
    el = etree.fromstring('<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="fast"><p:fade/></p:transition>')
    anchor = slide._element.find(qn("p:clrMapOvr"))
    if anchor is None:
        anchor = slide._element.find(qn("p:cSld"))
    anchor.addnext(el)


def notes(slide, script):
    slide.notes_slide.notes_text_frame.text = script


def set_title(slide, title, x, y, w, h, size, color=NAVY, anchor=MSO_ANCHOR.TOP):
    t = slide.shapes.title
    t.left, t.top, t.width, t.height = Inches(x), Inches(y), Inches(w), Inches(h)
    tf = t.text_frame
    tf.text = title
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT; p.line_spacing = 1.0
    f = p.runs[0].font
    f.name, f.size, f.bold, f.color.rgb = FONT_MED, Pt(size), False, color


def footnote(slide, s, y=6.62):
    text(slide, LM, y, CW, 0.3, [s], size=9, color=SLATE)


def new_slide(number, kicker, title):
    """White content slide: grey kicker, action title, thin navy rule, logo top-right, footer and slide number."""
    s = prs.slides.add_slide(TITLE_ONLY)
    text(s, LM, 0.42, 8.0, 0.25, [f"{number:02d}  ·  {kicker.upper()}"], size=10.5, color=SLATE, font=FONT_MED)
    set_title(s, title, LM, 0.72, 10.6, 1.0, 26)
    hline(s, LM, 1.78, CW, NAVY, 1.0)
    lw = 1.25
    s.shapes.add_picture(LOGO, Inches(W - RM - lw), Inches(0.36), Inches(lw))
    hline(s, LM, 6.98, CW, HAIR, 0.75)
    text(s, LM, 7.06, 8.0, 0.25, [FOOTER], size=9, color=SLATE)
    text(s, W - RM - 1.5, 7.06, 1.5, 0.25, [[(f"{number}", {"color": NAVY, "font": FONT_MED}), (" / 10", {})]],
         size=9, color=SLATE, align=PP_ALIGN.RIGHT)
    fade(s)
    return s


# ============================================================ 1  Title
s = prs.slides.add_slide(TITLE_ONLY)
s.shapes.add_picture(LOGO, Inches(LM), Inches(0.62), Inches(2.1))
text(s, LM, 2.05, 9.0, 0.3, ["INSY 8311  ·  DATABASE DEVELOPMENT WITH PL/SQL  ·  FINAL PROJECT"], size=11, color=SLATE, font=FONT_MED)
set_title(s, "TrueKm: Vehicle Inspection History and Odometer Fraud Detection System", LM, 2.45, 10.2, 1.4, 34)
text(s, LM, 3.95, 10.2, 0.5, ["An Oracle PL/SQL system that records inspections, flags rolled-back odometer readings "
                              "inside the database and gives a used-car buyer a verified mileage history."],
     size=17, color=BODY, line_spacing=1.1)
hline(s, LM, 5.05, 1.1, NAVY, 2.0)
info_l = [("Presenter", "Patrick Ndizeye"), ("Student ID  ·  Group", "20251SEN120  ·  Group C"), ("Course", "INSY 8311 Database Development with PL/SQL")]
info_r = [("Instructor", "Eric Maniraguha"), ("Code", GITHUB), ("Date", "December 2026")]
for col, items in enumerate((info_l, info_r)):
    for i, (lab, val) in enumerate(items):
        xx, yy = LM + col * 6.2, 5.32 + i * 0.5
        text(s, xx, yy, 1.6, 0.3, [lab.upper()], size=9, color=SLATE, font=FONT_MED)
        text(s, xx + (1.65 if col == 0 else 1.2), yy - 0.03, 4.9, 0.3, [val], size=12.5 if lab != "Code" else 10.5, color=NAVY if i == 0 and col == 0 else BODY,
             font=FONT_MED if (i == 0 and col == 0) else FONT)
fade(s)
notes(s, "Good morning. I'm Patrick Ndizeye, student 20251SEN120, Group C, in INSY 8311 with Eric Maniraguha. "
         "My project is TrueKm. In one sentence: a used-car buyer gets a verified mileage history, and the Oracle database itself "
         "catches a rolled-back odometer. Everything I show today runs live on my own pluggable database, and the full code is on GitHub.")

# ============================================================ 2  Problem
s = new_slide(2, "Problem", "Buyers cannot verify mileage, and odometer rollback costs EU buyers at least €1.31 bn")
metrics(s, LM, TOP + 0.05, 9.0, [("Up to 50%", "of cross-border used cars in the EU\nmay have a manipulated odometer"),
                                  ("≈ €3,000", "extra paid by the buyer\nper affected car"),
                                  ("≥ €1.31 bn", "estimated total cost\nto buyers in the EU")])
hline(s, LM, 3.35, CW, HAIR)
bullets(s, LM, 3.65, 11.4, 2.8, [
    [("Fraud is cheap and invisible. ", {"color": NAVY, "font": FONT_MED}),
     ("A seller winds the odometer back between two inspections; the dashboard still looks normal.", {})],
    [("No single history. ", {"color": NAVY, "font": FONT_MED}),
     ("Buyers, garages and insurers cannot compare today’s reading with earlier ones.", {})],
    [("Relevant in Rwanda. ", {"color": NAVY, "font": FONT_MED}),
     ("There is no age limit on imported light-duty vehicles, and no public inspection dataset; "
      "TrueKm therefore uses UK MOT data, which has the same structure.", {})],
    [("Not every drop is fraud. ", {"color": NAVY, "font": FONT_MED}),
     ("A lower reading can be a typing error, so it must be flagged for review, never deleted.", {})],
], size=17)
footnote(s, "Sources: Heflich, A. (2018), Odometer manipulation in motor vehicles in the EU, European Parliamentary Research Service, PE 615.637;  "
            "UNEP (2020) as reported by Pandey, Down To Earth;  Wilson et al. (2013) on MOT data quality.")
notes(s, "A buyer looks at the dashboard and trusts the number, but nobody can check it. "
         "The European Parliament's research service estimates that up to half of cross-border used cars may have a manipulated odometer, "
         "costing about three thousand euros per car and at least 1.31 billion euros in total. "
         "It works because the reading is wound back between inspections and there is no single history to compare against. "
         "In Rwanda there is no age limit on imported light-duty vehicles, and I found no public inspection dataset, "
         "so I used UK MOT data, which has the same structure. One caveat shapes the design: a lower reading can be a typing error, "
         "so TrueKm flags it for review and never deletes it.")

# ============================================================ 3  Solution
s = new_slide(3, "Solution", "TrueKm records every reading, flags rollbacks inside the database and gives the buyer a verified history")
text(s, LM, TOP + 0.02, CW, 0.3, ["How a reading moves through TrueKm"], size=12, color=SLATE, font=FONT_MED)
table(s, LM, TOP + 0.4, CW, [0.5, 1.4, 6.0, 4.13], [
    ["", "STEP", "WHAT HAPPENS", "WHERE IT LIVES IN ORACLE"],
    ["1", "Record", "The inspector saves each test with its odometer reading", "truekm_pkg.record_inspection"],
    ["2", "Detect", "A lower reading is saved as FLAGGED, an alert is opened and the action is audited", "Compound trigger + package"],
    ["3", "Review", "A compliance officer decides: typing error or suspected fraud", "truekm_pkg.review_alert"],
    ["4", "Verify", "The buyer enters a vehicle ID and sees tests, readings, alerts and a risk level", "vehicle_history_report → Streamlit app"],
], size=15, row_h=0.56, bold_first=False,
    colors={(2, 2): BODY})
text(s, LM, 5.4, CW, 0.3, ["Project objectives"], size=12, color=SLATE, font=FONT_MED)
objs = ["Real MOT data\nin 3NF", "Rollback flags\nin the database", "One PL/SQL\npackage", "Tamper-proof\naudit log", "Buyer-facing\nStreamlit app"]
for i, ob in enumerate(objs):
    xx = LM + i * CW / 5
    if i:
        vline(s, xx - 0.15, 5.8, 0.62)
    text(s, xx, 5.78, 0.3, 0.3, [f"{i + 1}"], size=15, color=SLATE, font=FONT_MED)
    text(s, xx + 0.3, 5.78, CW / 5 - 0.5, 0.7, ob.split("\n"), size=14, color=NAVY, spacing=0)
notes(s, "TrueKm answers this in four steps. Record: the inspector saves every test and reading through record_inspection. "
         "Detect: if the new reading is lower than the last one, the database saves it as FLAGGED, opens an alert and writes an audit row. "
         "Nothing is deleted. Review: a compliance officer decides whether it was a typing error or suspected fraud. "
         "Verify: the buyer types a vehicle ID and gets the full history with a risk level. "
         "The key design choice is in the right-hand column: every rule lives in Oracle, not in the app. "
         "The five objectives at the bottom are what the next slides prove.")

# ============================================================ 4  Data and database design
s = new_slide(4, "Data and database design", "Real UK MOT data is normalised into 14 tables in 3NF, protected by 124 enforced constraints")
metrics(s, LM, TOP - 0.02, CW, [("4,815", "inspections"), ("2,162", "vehicles"), ("6,939", "failure items"),
                                 ("14", "tables in 3NF"), ("124", "constraints · 18 FKs"), ("11", "rollback alerts", AMBER)],
        num_size=26)
px, py, pw, ph = picture(s, IMG_ERD, LM, 3.12, CW, 3.15)
text(s, LM, py + ph + 0.1, CW, 0.3, [[("Final ERD, generated from the live schema.  ", {"color": NAVY, "font": FONT_MED}),
                                      ("INSPECTION is the hub: a vehicle has many inspections; an inspection has failure items and at most one alert.", {})]],
     size=11, color=BODY)
footnote(s, "Source: UK DfT, Anonymised MOT tests and results (OGL), 2022–23 sample.  6,956 raw failure items − 17 duplicates = 6,939.  "
            "Constraints: 82 CHECK, 14 PK, 10 UNIQUE, 18 FK, all enabled and validated.", y=6.68)
notes(s, "The data is real: the UK Department for Transport's anonymised MOT results, under the Open Government Licence. "
         "The full 2023 file alone is 1.2 gigabytes, so I loaded a vehicle-based sample: 4,815 inspections of 2,162 vehicles "
         "and 6,939 failure items after removing 17 exact duplicates. "
         "I normalised it from UNF to third normal form, which gives 14 tables, and 124 constraints, including 18 foreign keys, all enabled and validated. "
         "Loading the history already surfaced 11 readings lower than the one before: those are the 11 rollback alerts. "
         "The ERD is generated from the live schema, so it cannot drift from the database.")

# ============================================================ 5  Business process
s = new_slide(5, "Business process", "A lower reading is never silently accepted: it is flagged, audited and routed to a compliance officer")
px, py, pw, ph = picture(s, IMG_BP, LM, TOP, 7.0, 4.25, align="left")
text(s, LM, py + ph + 0.1, pw, 0.3, ["BPMN swimlane (diagrams.net): inspector, database, compliance officer, buyer."],
     size=11.5, color=SLATE)
rx = LM + pw + 0.5
rw = W - RM - rx
text(s, rx, TOP, rw, 0.3, ["The process in five steps"], size=12, color=SLATE, font=FONT_MED)
steps = ["Inspector records the test and odometer reading.",
         "Database compares it with the vehicle’s last valid reading.",
         [("Lower reading: ", {"color": NAVY, "font": FONT_MED}), ("saved as FLAGGED, alert opened, audit row written.", {})],
         "Officer decides: typing error (archived) or suspected fraud (confirmed).",
         "Buyer sees the verified history and any confirmed warning."]
for i, st in enumerate(steps):
    yy = TOP + 0.45 + i * 0.74
    text(s, rx, yy, 0.35, 0.4, [f"{i + 1}"], size=16, color=NAVY, font=FONT_MED)
    text(s, rx + 0.38, yy + 0.01, rw - 0.38, 0.7, [st] if isinstance(st, str) else [st], size=15, color=BODY, line_spacing=1.05)
hline(s, rx, 6.2, rw, HAIR)
text(s, rx, 6.28, rw, 0.4, [[("Takeaway: ", {"color": NAVY, "font": FONT_MED}), ("the database, not a person, does the first check.", {})]],
     size=13, color=BODY)
notes(s, "This swimlane is the whole business process. The inspector enters the vehicle and the reading. "
         "The database compares it with the last valid reading: equal or higher is saved as VERIFIED. "
         "Lower is saved as FLAGGED, an alert is opened and the action is written to the audit log. "
         "The compliance officer then decides: a typing error, so the bad reading is archived, or suspected fraud, so the warning is confirmed. "
         "Finally the buyer sees the verified history. The point is that the first check is automatic and cannot be skipped.")

# ============================================================ 6  PL/SQL approach
s = new_slide(6, "PL/SQL approach", "One package, truekm_pkg, holds the business rules, and all 131 tests pass")
table(s, LM, TOP, 8.55, [2.55, 1.35, 4.65], [
    ["SUBPROGRAM", "TYPE", "WHAT IT DOES"],
    ["record_inspection", "Procedure", "Saves a test as VERIFIED or FLAGGED"],
    ["review_alert", "Procedure", "Officer closes a typing error or confirms fraud"],
    ["vehicle_history_report", "Procedure", "Buyer report with risk level (ref cursor)"],
    ["get_last_reading", "Function", "Latest earlier valid reading of a vehicle"],
    ["rollback_risk_score", "Function", "25 per open alert, 50 per confirmed fraud"],
    ["rescan_history", "Batch job", "Explicit cursor, BULK COLLECT … LIMIT + FORALL"],
    ["Analytics", "SQL", "Window functions LAG, RANK, NTILE, LEAD"],
], size=13.5, head_size=10.5, row_h=0.5, bold_first=True)
rx = LM + 8.55 + 0.55
rw = W - RM - rx
text(s, rx, TOP + 0.02, rw, 0.6, ["131 / 131"], size=36, color=NAVY, font=FONT_MED)
text(s, rx, TOP + 0.72, rw, 0.6, ["automated tests passed, covering normal, edge and invalid cases"], size=12, color=SLATE, spacing=0)
hline(s, rx, TOP + 1.5, rw, HAIR)
bullets(s, rx, TOP + 1.72, rw, 2.5, [
    "The app has a single entry point and contains no rules.",
    "Procedures never commit; the caller decides.",
    "Named exceptions return clear ORA-200xx messages.",
], size=14, gap=10)
footnote(s, "Code: plsql/packages/05_truekm_pkg_body.sql, plsql/procedures/06_rescan_history.sql, plsql/analytics/.  "
            "Test log: tests/test_results.md (131 PASS, 0 FAIL).")
notes(s, "All the business logic lives in one package, truekm_pkg, so the app has a single entry point and no rules of its own. "
         "record_inspection saves a test and decides VERIFIED or FLAGGED, with a savepoint if anything fails. "
         "review_alert is the officer's decision. vehicle_history_report returns the buyer's report through a ref cursor. "
         "get_last_reading and rollback_risk_score do the lookup and the scoring: 25 points per open alert, 50 per confirmed fraud. "
         "Outside the package, rescan_history is the batch job with BULK COLLECT and FORALL, and window functions answer the analytical questions. "
         "131 tests across normal, edge and invalid cases, and all of them pass. If asked: the procedures never commit; the caller does.")

# ============================================================ 7  Triggers, security and auditing
s = new_slide(7, "Triggers, security and auditing", "Data changes are allowed only at weekends, and every denied attempt is still audited")
text(s, LM, TOP + 0.02, 6.0, 0.3, ["Rule enforced by a compound trigger on INSPECTION"], size=12, color=SLATE, font=FONT_MED)
table(s, LM, TOP + 0.4, 6.0, [2.6, 1.5, 1.9], [
    ["DAY TYPE", "RESULT", "ERROR CODE"],
    ["Monday – Friday", "Denied", "ORA-20101"],
    ["Saturday – Sunday", "Allowed", "–"],
    ["Public holiday", "Denied", "ORA-20102"],
], size=15, row_h=0.6, colors={(1, 1): RED, (2, 1): TEAL, (3, 1): RED})
text(s, LM, TOP + 2.95, 6.0, 0.6, ["A compound trigger also avoids the mutating-table error (ORA-04091). "
                                   "Holidays come from a HOLIDAYS table."], size=12, color=SLATE, line_spacing=1.05)
rx = LM + 6.6
rw = W - RM - rx
text(s, rx, TOP + 0.02, rw, 0.3, ["Security and auditing"], size=12, color=SLATE, font=FONT_MED)
bullets(s, rx, TOP + 0.45, rw, 3.2, [
    [("Least privilege. ", {"color": NAVY, "font": FONT_MED}), ("Three roles; the buyer can read one read-only view and nothing else.", {})],
    [("Bind variables. ", {"color": NAVY, "font": FONT_MED}), ("Injection input stays data, never SQL text (DBMS_ASSERT + whitelist).", {})],
    [("Autonomous audit log. ", {"color": NAVY, "font": FONT_MED}), ("A DENIED attempt is written in its own transaction, so it survives the rollback.", {})],
], size=16, gap=14)
hline(s, LM, 5.75, CW, HAIR)
text(s, LM, 5.92, CW, 0.4, [[("Demo:  ", {"color": NAVY, "font": FONT_MED}),
                             ("test clock set to Mon 14 Dec → insert denied (ORA-20101) → row in AUDIT_LOG → Sat 19 Dec accepted", {})]],
     size=14, color=BODY)
notes(s, "The rule: no data changes on weekdays or public holidays, only at weekends. The table says it all. "
         "A compound trigger on INSPECTION enforces it, which also avoids the mutating-table error. "
         "Security goes further. Roles give least privilege: the buyer can only read one view. Every query uses bind variables, so an injection string is just data. "
         "And the audit write is an autonomous transaction, so a denied attempt stays logged even though the change itself is rolled back. "
         "Let me show it. As the admin I set the test clock to Monday 14 December, try an insert, and it is denied with ORA-20101. "
         "The audit log shows the denied row with user, time, table and operation. Boxing Day is denied as a holiday, and Saturday 19 December is accepted. "
         "Only the admin can move the clock; normal users cannot fake the date.")

# ============================================================ 8  Innovation (live demo)
s = new_slide(8, "Innovation: live demo", "The Streamlit app shows a buyer a verified history, while every rule stays in Oracle")
APP_CROP = (0, 0, 0, 0.235)  # keep the header, verdict, risk gauge and mileage chart; the history table is shown live
px, py, pw, ph = picture(s, IMG_APP, LM, TOP - 0.05, 6.9, 4.5, align="left", crop=APP_CROP)
text(s, LM, py + ph + 0.08, pw, 0.3, ["Vehicle 543620007: a 110,799-mile drop, flagged for review."], size=11.5, color=SLATE)
rx = LM + pw + 0.55
rw = W - RM - rx
text(s, rx, TOP - 0.03, rw, 0.3, ["Demo sequence"], size=12, color=SLATE, font=FONT_MED)
demo = [("Check vehicle 543620007:", " rollback suspected, risk 25 / 100."),
        ("Record a lower reading", " as the inspector: saved as FLAGGED."),
        ("Review the alert", " as the compliance officer."),
        ("Simulate a weekday", " and try a change: blocked, ORA-20101."),
        ("Open the audit log:", " the denied attempt is recorded.")]
for i, (a, b) in enumerate(demo):
    yy = TOP + 0.42 + i * 0.68
    text(s, rx, yy, 0.35, 0.4, [f"{i + 1}"], size=16, color=NAVY, font=FONT_MED)
    text(s, rx + 0.38, yy + 0.01, rw - 0.38, 0.62, [[(a, {"color": NAVY, "font": FONT_MED}), (b, {})]], size=15, color=BODY, line_spacing=1.05)
hline(s, rx, 5.95, rw, HAIR)
text(s, rx, 6.05, rw, 0.6, ["Streamlit + python-oracledb, bind variables only. Rehearsal mode rolls back, so the demo can be repeated."],
     size=11.5, color=SLATE, line_spacing=1.05)
notes(s, "Now the live demo; this slide is the map, and the screenshot is the backup if anything fails. "
         "The app is Streamlit with python-oracledb, connected to my PDB. It only displays data and sends input; the rules stay in PL/SQL. "
         "One: I check vehicle 543620007. It shows rollback suspected, risk 25 out of 100, with a drop of 110,799 miles. "
         "Two: as an inspector, I record a lower reading. It comes back FLAGGED. "
         "Three: as the compliance officer, I review the alert. "
         "Four: I switch on Simulate a weekday and try a change. The database blocks it with ORA-20101. "
         "Five: the audit log shows the denied attempt. Rehearsal mode rolls everything back, so I can repeat the demo.")

# ============================================================ 9  Results and data pipeline
s = new_slide(9, "Results and data pipeline", "The pipeline loads 4,815 inspections end to end, flags 11 readings for review and passes all 131 tests")
PIPE_CROP = (0.0, 0.135, 0.0, 0.095)  # drop the image's own title block and the empty bottom margin
px, py, pw, ph = picture(s, IMG_PIPE, LM, TOP - 0.05, CW, 3.55, crop=PIPE_CROP)
text(s, LM, py + ph + 0.08, CW, 0.3, ["Data pipeline, Phase 0 to VII: raw DfT MOT files → quality checks and 3NF → PDB → staging, cleaning and loading "
                                      "→ PL/SQL → rules and audit → app."], size=11.5, color=SLATE)
metrics(s, LM, 5.85, CW, [("4,815", "inspections loaded"), ("2,162", "vehicles"), ("6,939", "failure items after cleaning"),
                           ("11", "alerts flagged for review", AMBER), ("131 / 131", "tests passed", TEAL)], num_size=24, label_size=10.5)
notes(s, "This is the whole pipeline, top row left to right, then the bottom row right to left. "
         "Raw MOT files; quality checks and the 3NF design; the PDB with its own tablespaces; external tables, staging, cleaning and the final tables, "
         "with CLEAN_LOG recording every step; then the package, the triggers and audit log, and the app on top. "
         "The results: 4,815 inspections and 2,162 vehicles loaded, 6,939 failure items after removing duplicates, "
         "and 11 odometer readings flagged for review. Flagged, not proven fraud: that is the officer's decision. And 131 out of 131 tests pass.")

# ============================================================ 10  Conclusion and future work
s = new_slide(10, "Conclusion and future work", "TrueKm records, flags, audits and verifies mileage inside the database; the next step is real Rwandan data")
text(s, LM, TOP + 0.02, 8.1, 0.3, ["Challenges and how they were solved"], size=12, color=SLATE, font=FONT_MED)
table(s, LM, TOP + 0.4, 8.1, [3.4, 4.7], [
    ["CHALLENGE", "HOW IT WAS SOLVED"],
    ["No unit column (miles or km)", "Read 2022–23 as miles; documented"],
    ["Same-day tests: 52 vs 11 alerts", "Raw-file order (11 alerts), owner confirmed"],
    ["Oracle on Apple Silicon", "Oracle XE 21c in a container"],
    ["Keeping the ERD in sync", "ERD generated from the live schema"],
], size=14, row_h=0.56)
rx = LM + 8.1 + 0.6
rw = W - RM - rx
text(s, rx, TOP + 0.02, rw, 0.3, ["Future work"], size=12, color=SLATE, font=FONT_MED)
bullets(s, rx, TOP + 0.45, rw, 2.6, [
    "Tolerance for small same-day drops",
    "More years of MOT data",
    "Pilot with a Rwandan inspection centre",
], size=16, gap=12)
hline(s, LM, 5.6, CW, HAIR)
text(s, LM, 5.78, 8.5, 0.45, ["Questions?"], size=22, color=NAVY, font=FONT_MED)
text(s, LM, 6.3, 8.5, 0.3, [f"Code, data and documentation: {GITHUB}"], size=12, color=SLATE)
notes(s, "To conclude: TrueKm records inspections, flags rollback inside the database, audits every denied action and shows the buyer a verified report. "
         "Four challenges, four fixes. The MOT file has no unit column, so I read 2022 and 2023 as miles and documented it. "
         "Same-day tests have no reliable order: ordering by test ID gives 52 alerts, but 43 are same-day pairs only 1 to 8 miles apart, "
         "so I kept the raw-file order, which gives 11, and the project owner confirmed it. "
         "Oracle doesn't run natively on Apple Silicon, so I ran Oracle XE 21c in a container. And the ERD is generated from the live schema. "
         "Next: a tolerance for small same-day drops, more years of data, and a pilot with a Rwandan inspection centre. "
         "Thank you. I'm happy to take your questions.")

assert len(prs.slides) == 10, len(prs.slides)
prs.save(OUT)
print("saved", OUT)
