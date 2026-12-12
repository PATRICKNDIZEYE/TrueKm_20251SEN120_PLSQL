#!/usr/bin/env python3
"""Builds the 10-slide TrueKm final presentation (Phase VII, Task 5).

Name: Patrick Ndizeye | ID: 20251SEN120 | Group: C | Project: TrueKm
Usage (from the repo root): python3 docs/presentation/make_presentation.py
Needs python-pptx (pip install python-pptx, ideally inside a venv).
"""
import os
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "C_20251SEN120_Patrick_TrueKm_presentation.pptx")
IMG_ERD = os.path.join(ROOT, "docs/design/erd.png")
IMG_BP = os.path.join(ROOT, "docs/business_process/business_process_diagram.png")
IMG_PIPE = os.path.join(ROOT, "docs/pipeline/data_pipeline.png")
GITHUB = "https://github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
ACCENT = RGBColor(0xE0, 0x7A, 0x1F)
INK = RGBColor(0x22, 0x22, 0x22)
GREY = RGBColor(0x66, 0x66, 0x66)
LIGHT = RGBColor(0xF3, 0xF6, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[5]  # "Title Only": gives a real title placeholder


def text_box(slide, x, y, w, h, items, size=22, color=INK, bold_first=False, bullet=True, align=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = ("•  " + it) if bullet else it
        r.font.size, r.font.color.rgb = Pt(size), color
        r.font.bold = bold_first and i == 0
        p.space_after = Pt(8)
        if align:
            p.alignment = align
    return tb


def new_slide(title, notes, number):
    s = prs.slides.add_slide(BLANK)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.1))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    s.shapes._spTree.remove(bar._element); s.shapes._spTree.insert(2, bar._element)  # behind the title
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.5), Inches(0.1), Inches(12.3), Inches(0.9)
    t.text_frame.text = title
    p = t.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.runs[0].font.size, p.runs[0].font.bold, p.runs[0].font.color.rgb = Pt(36), True, WHITE
    t.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(1.1), prs.slide_width, Inches(0.07))
    acc.fill.solid(); acc.fill.fore_color.rgb = ACCENT; acc.line.fill.background()
    text_box(s, 0.5, 7.05, 12.3, 0.4, [f"TrueKm  |  Patrick Ndizeye  |  20251SEN120  |  {number}/10"],
             size=12, color=GREY, bullet=False)
    s.notes_slide.notes_text_frame.text = notes
    return s


def picture(slide, path, x, y, w, h):
    """Add the image scaled to fit inside the box, centred."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    return slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def panel(slide, x, y, w, h, fill=LIGHT):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill; sh.line.color.rgb = RGBColor(0xC8, 0xD2, 0xE0)
    sh.adjustments[0] = 0.04
    return sh


# 1 ------------------------------------------------------------------ Title
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
s.shapes._spTree.remove(bg._element); s.shapes._spTree.insert(2, bg._element)
t = s.shapes.title
t.left, t.top, t.width, t.height = Inches(0.8), Inches(0.9), Inches(11.7), Inches(1.9)
t.text_frame.text = "TrueKm: Vehicle Inspection History and Odometer Fraud Detection System"
t.text_frame.word_wrap = True
p = t.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
p.runs[0].font.size, p.runs[0].font.bold, p.runs[0].font.color.rgb = Pt(40), True, WHITE
acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.95), Inches(2.5), Inches(0.08))
acc.fill.solid(); acc.fill.fore_color.rgb = ACCENT; acc.line.fill.background()
text_box(s, 0.8, 3.3, 11.7, 3.5, [
    "Patrick Ndizeye  |  Student ID 20251SEN120  |  Group C",
    "INSY 8311: Database Development with PL/SQL",
    "Instructor: Eric Maniraguha",
    "Oracle PL/SQL capstone  |  Streamlit app on PDB c_20251sen120_patrick_tkm_db",
    GITHUB,
], size=24, color=WHITE, bullet=False)
s.notes_slide.notes_text_frame.text = (
    "Introduce yourself: Patrick Ndizeye, ID 20251SEN120, Group C, INSY 8311 with Eric Maniraguha. "
    "One sentence: TrueKm lets a used-car buyer see a verified mileage history, and the database itself catches odometer rollback. "
    "Mention that everything you will show runs live on your own PDB, and that the GitHub repository has the full code.")

# 2 ---------------------------------------------------------------- Problem
s = new_slide("Problem", (
    "Say: a buyer looks at the dashboard and trusts the number, but nobody can check it. A seller rolls the odometer back between two inspections, "
    "and there is no single history to compare. Quote the EU figure (Heflich, 2018): up to 50% of cross-border used cars, about 3,000 euros per car. "
    "Rwanda context: UNEP 2020 found no age limit on imported light-duty vehicles, and I found no public Rwandan inspection dataset, so I used UK MOT data with the same structure. "
    "Also say a lower reading can be a typing error, so TrueKm flags it for review and does not delete it."), 2)
panel(s, 0.5, 1.5, 7.6, 5.3)
text_box(s, 0.8, 1.7, 7.1, 5.0, [
    "Used-car buyers cannot check the real mileage",
    "A seller rolls the odometer back between two inspections",
    "No single history to compare against",
    "Garages and insurers rely on a figure that may be false",
    "A lower reading can also be a typing error",
], size=24)
panel(s, 8.4, 1.5, 4.4, 5.3, fill=RGBColor(0xFD, 0xF1, 0xE4))
text_box(s, 8.65, 1.7, 3.9, 1.6, ["Up to 50%"], size=48, color=ACCENT, bullet=False, bold_first=True)
text_box(s, 8.65, 2.9, 3.9, 3.8, [
    "of cross-border used cars in the EU may have manipulated odometers, about €3,000 extra per car (Heflich, 2018)",
    "Rwanda: no age limit on imported light-duty vehicles (UNEP, 2020)",
], size=18, bullet=False)

# 3 --------------------------------------------------------------- Solution
s = new_slide("Solution", (
    "Say: TrueKm is an Oracle PL/SQL database. Every inspection and odometer reading is stored per vehicle. "
    "When a new reading is lower than the previous one, the system saves it as FLAGGED and opens an alert, it does not delete it. "
    "The buyer types a vehicle ID in the Streamlit app and gets the history report with a risk level. "
    "Read the five objectives quickly; the next slides prove each one."), 3)
text_box(s, 0.5, 1.45, 12.3, 1.0, [
    "A buyer enters a vehicle ID and gets a verified history report: tests, readings over time, alerts and a risk level"],
    size=24, color=NAVY, bullet=False, bold_first=True)
steps = [("1", "Load MOT data into 3NF tables and validate it"),
         ("2", "Flag every reading lower than the previous one"),
         ("3", "PL/SQL package: record inspection, risk score, history report"),
         ("4", "Audit log of denied and flagged actions"),
         ("5", "Streamlit app that calls the PL/SQL code")]
for i, (n, txt) in enumerate(steps):
    y = 2.6 + i * 0.85
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(y), Inches(0.65), Inches(0.65))
    c.fill.solid(); c.fill.fore_color.rgb = ACCENT; c.line.fill.background()
    c.text_frame.text = n
    c.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    c.text_frame.paragraphs[0].runs[0].font.size = Pt(24)
    c.text_frame.paragraphs[0].runs[0].font.bold = True
    text_box(s, 1.6, y + 0.02, 11, 0.7, [txt], size=24, bullet=False)

# 4 ----------------------------------------------- Data and database design
s = new_slide("Data and database design", (
    "Say: the data is the UK Department for Transport anonymised MOT data, Open Government Licence. The 2023 results zip alone is 1.2 GB, "
    "so I loaded a vehicle-based sample of 2022 and 2023: 4,815 test results, 6,956 failure items, 2,162 vehicles. "
    "Quality counts from the dataset card: 24 blank mileage, 17 duplicate failure items, and 11 consecutive readings that go down. "
    "I normalised UNF to 3NF and ended with 14 tables. Point at the ERD: INSPECTION in the middle, with VEHICLE, ODOMETER_ALERT, FAILURE_ITEM and AUDIT_LOG around it. "
    "The ERD was generated from the live schema."), 4)
picture(s, IMG_ERD, 0.4, 1.35, 8.3, 5.6)
panel(s, 8.9, 1.5, 4.0, 5.3)
text_box(s, 9.1, 1.6, 3.7, 5.1, [
    "DfT anonymised MOT data, Open Government Licence",
    "Extract: 4,815 tests, 6,956 failure items, 2,162 vehicles",
    "Quality: 24 blank mileage, 17 duplicate items, 11 drops",
    "UNF → 3NF: 14 tables",
    "Core: INSPECTION, VEHICLE, ODOMETER_ALERT, AUDIT_LOG",
], size=18)

# 5 -------------------------------------------------------- Business process
s = new_slide("Business process", (
    "Walk the swimlane left to right. The inspector enters the vehicle and reading. The system compares it with the last reading: higher or equal is saved as VERIFIED; "
    "lower is saved as FLAGGED, an open alert is created and the action is written to the audit log. "
    "The compliance officer then decides: typing error (the bad reading is archived and the inspector enters the corrected one) or suspected fraud (a warning is confirmed). "
    "The buyer finally sees the verified history and any confirmed warning. Tool: diagrams.net."), 5)
picture(s, IMG_BP, 0.4, 1.35, 8.6, 5.6)
panel(s, 9.2, 1.5, 3.7, 5.3)
text_box(s, 9.4, 1.6, 3.4, 5.1, [
    "Inspector records reading",
    "System checks it against the last one",
    "Lower: FLAGGED + alert + audit row",
    "Compliance officer: typo or fraud",
    "Buyer sees verified history",
], size=18)

# 6 --------------------------------------------------------- PL/SQL approach
s = new_slide("PL/SQL approach", (
    "Say what each piece solves. record_inspection saves a test and decides VERIFIED or FLAGGED. review_alert lets the compliance officer close a typo or confirm fraud, with a SAVEPOINT. "
    "vehicle_history_report returns the report as a ref cursor with the risk level. rollback_risk_score and get_last_reading are the functions behind them. "
    "All grouped in the package truekm_pkg. rescan_history is the batch job: an explicit cursor with BULK COLLECT LIMIT and FORALL. "
    "Window functions (LAG, RANK, NTILE, LEAD) answer business questions. 131 tests, normal, edge and invalid cases, all passed (tests/test_results.md). "
    "If asked: no COMMIT inside the data-changing procedures, the caller commits."), 6)
rows = [("record_inspection", "Saves a test: VERIFIED, or FLAGGED + open alert"),
        ("review_alert", "Compliance decision: typo (archive) or confirmed fraud"),
        ("vehicle_history_report", "History + risk level for the buyer (ref cursor)"),
        ("rollback_risk_score / get_last_reading", "Risk from reading history; latest earlier reading"),
        ("rescan_history", "Batch cursor, BULK COLLECT LIMIT + FORALL"),
        ("Window functions", "LAG drops, RANK makes, NTILE mileage, LEAD gaps")]
tbl = s.shapes.add_table(len(rows) + 1, 2, Inches(0.5), Inches(1.5), Inches(12.3), Inches(4.6)).table
tbl.columns[0].width, tbl.columns[1].width = Inches(4.9), Inches(7.4)
for j, h in enumerate(["Code (package truekm_pkg)", "Task it solves"]):
    tbl.cell(0, j).text = h
for i, (a, b) in enumerate(rows, 1):
    tbl.cell(i, 0).text, tbl.cell(i, 1).text = a, b
for r in range(len(rows) + 1):
    for c in range(2):
        cell = tbl.cell(r, c)
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY if r == 0 else (LIGHT if r % 2 else WHITE)
        for p in cell.text_frame.paragraphs:
            for run in p.runs:
                run.font.size = Pt(18)
                run.font.bold = (r == 0 or c == 0)
                run.font.color.rgb = WHITE if r == 0 else INK
text_box(s, 0.5, 6.35, 12.3, 0.6, ["131 tests (normal, edge, invalid): all passed"], size=22, color=ACCENT, bullet=False, bold_first=True)

# 7 ------------------------------------- Triggers, security and auditing
s = new_slide("Triggers, security and auditing", (
    "Show, don't tell. Demo flow with the admin-only test clock: 1) as admin, set the test clock to a weekday; 2) try to insert or update an inspection: the trigger denies it with a clear message; "
    "3) open the audit log: the DENIED row is there with user, time, table, operation and result, because the audit write is an autonomous transaction that survives the rollback; "
    "4) log in as a user without the privilege: blocked; 5) type an injection string in the app: it is treated as data because every query uses bind variables; "
    "6) set the clock to a weekend or holiday: the same insert is accepted. Only the admin can move the clock; normal users cannot fake the date."), 7)
cards = [("Weekday / holiday rule", "Changes are denied by triggers on weekdays and holidays, with a clear message. A compound trigger avoids the mutating-table error."),
         ("Access control", "Users without the required privilege are blocked by the database, not by the app."),
         ("SQL injection", "Bind variables everywhere: input is data, never SQL text."),
         ("Autonomous audit log", "Denied attempts are still written to AUDIT_LOG (user, time, table, operation, result)."),
         ]
for i, (h, b) in enumerate(cards):
    x, y = 0.5 + (i % 2) * 6.25, 1.45 + (i // 2) * 2.2
    panel(s, x, y, 6.05, 2.0)
    text_box(s, x + 0.2, y + 0.08, 5.7, 0.5, [h], size=22, color=NAVY, bullet=False, bold_first=True)
    text_box(s, x + 0.2, y + 0.62, 5.7, 1.4, [b], size=17, bullet=False)
panel(s, 0.5, 5.9, 12.3, 1.05, fill=RGBColor(0xFD, 0xF1, 0xE4))
text_box(s, 0.7, 5.95, 11.9, 1.0, [
    "Demo flow: admin sets test clock to a weekday → insert DENIED → DENIED row in audit log → clock to a weekend/holiday → insert accepted"],
    size=18, bullet=False, bold_first=True)

# 8 ---------------------------------------------------- Innovation (live demo)
s = new_slide("Innovation (live demo)", (
    "Switch to the live Streamlit app now; this slide is only the map. The app is Streamlit with python-oracledb, connected to my PDB. It only shows data and sends input; the rules stay in PL/SQL. "
    "Steps: 1) show the connection and the PDB name c_20251sen120_patrick_tkm_db; 2) buyer enters a vehicle ID, show the history report and its risk level; "
    "3) inspector records a lower reading, it comes back FLAGGED and an alert appears; 4) with the test clock set to a weekday, a change is denied and the audit dashboard shows it; "
    "5) compliance officer reviews the alert. Screenshots from innovation/screenshots/ will be added to the marked area as a fallback if the live demo fails."), 8)
panel(s, 0.5, 1.5, 7.4, 5.3, fill=RGBColor(0xFF, 0xF8, 0xE1))
text_box(s, 0.7, 2.6, 7.0, 3.2, [
    "[ LIVE DEMO AREA ]",
    "Switch to the Streamlit app connected to the PDB",
    "PLACEHOLDER: screenshots from innovation/screenshots/ to be added here"],
    size=22, color=GREY, bullet=False, bold_first=True, align=PP_ALIGN.CENTER)
text_box(s, 8.2, 1.45, 4.7, 0.5, ["Demo steps"], size=24, color=NAVY, bullet=False, bold_first=True)
text_box(s, 8.2, 2.0, 4.7, 4.9, [
    "1. Connect: show the PDB name",
    "2. Buyer: vehicle ID → history report + risk level",
    "3. Inspector: lower reading → FLAGGED + alert",
    "4. Weekday (test clock): change denied → audit dashboard",
    "5. Compliance officer reviews the alert",
], size=18, bullet=False)

# 9 -------------------------------------------- Results and data pipeline
s = new_slide("Results and data pipeline", (
    "Walk the pipeline left to right, top row then bottom row: raw DfT MOT data; quality counts and 3NF design; the PDB with its tablespaces; external tables to staging to clean tables to final tables "
    "(CLEAN_LOG records every step); the PL/SQL package; the triggers and audit log; the Streamlit app; and the final results. "
    "Results to say out loud: 4,815 inspections and 2,162 vehicles loaded, 11 odometer alerts flagged for review (not proof of fraud), 131 of 131 tests passed. "
    "The buyer sees a history report with a risk level; the compliance officer sees the FLAGGED alerts; the audit dashboard shows denied actions."), 9)
picture(s, IMG_PIPE, 0.4, 1.35, 12.5, 4.5)
for i, (big, small) in enumerate([("4,815", "inspections loaded"), ("2,162", "vehicles"), ("11", "alerts flagged"), ("131 / 131", "tests passed")]):
    x = 0.5 + i * 3.1
    panel(s, x, 5.95, 2.95, 1.0)
    text_box(s, x, 5.97, 2.95, 0.55, [big], size=28, color=ACCENT, bullet=False, bold_first=True, align=PP_ALIGN.CENTER)
    text_box(s, x, 6.5, 2.95, 0.4, [small], size=15, color=GREY, bullet=False, align=PP_ALIGN.CENTER)

# 10 ------------------------------------------- Conclusion and future work
s = new_slide("Conclusion and future work", (
    "Conclusion first: TrueKm records inspections, flags rollback in the database itself, audits denied actions and shows a buyer a verified report. "
    "Challenges and fixes: 1) the MOT file has no unit column, so km versus miles cannot be counted; I read 2022-2023 as miles and documented it. "
    "2) Same-day tests: ordering them by test_id would flag 52 alerts, but 43 are same-day pairs only 1 to 8 miles apart where the anonymised id order is arbitrary; "
    "I used raw-file order, which gives 11 alerts, and the project owner confirmed it. 3) Oracle on Apple Silicon: I ran Oracle XE 21c in a container (colima + docker). "
    "4) ERD tooling: I generated the ERD in draw.io from the live schema with a script so it always matches the database. "
    "Future work: a tolerance for small same-day drops, more years of data, and integrating a Rwanda inspection centre. Finish by thanking the instructor and inviting questions."), 10)
panel(s, 0.5, 1.45, 7.4, 5.4)
text_box(s, 0.7, 1.5, 7.0, 0.5, ["Challenges → how I solved them"], size=22, color=NAVY, bullet=False, bold_first=True)
text_box(s, 0.7, 2.05, 7.0, 4.8, [
    "No unit column (km vs miles) → 2022–23 read as miles, documented",
    "Same-day order: 52 vs 11 alerts → raw-file order (11), confirmed with project owner",
    "Oracle on Apple Silicon → emulated Oracle XE 21c in a container",
    "ERD tooling → draw.io ERD generated from the live schema",
], size=18)
panel(s, 8.2, 1.45, 4.7, 5.4, fill=RGBColor(0xFD, 0xF1, 0xE4))
text_box(s, 8.4, 1.5, 4.3, 0.5, ["Future work"], size=22, color=ACCENT, bullet=False, bold_first=True)
text_box(s, 8.4, 2.05, 4.3, 4.8, [
    "Tolerance for small same-day drops",
    "More years of data",
    "Rwanda inspection-centre integration",
], size=20)

prs.save(OUT)
print("saved", OUT)
