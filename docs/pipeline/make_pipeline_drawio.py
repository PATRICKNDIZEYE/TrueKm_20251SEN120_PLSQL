#!/usr/bin/env python3
"""TrueKm data pipeline diagram (Phase VII, Task 3).

Name: Patrick Ndizeye | ID: 20251SEN120 | Group: C | Project: TrueKm

Writes docs/pipeline/data_pipeline.drawio (uncompressed mxfile XML, editable in
draw.io) and, with --png, docs/pipeline/data_pipeline.png (same layout drawn as
SVG and screenshotted with headless Chrome, used when no draw.io CLI exists).
Box widths are computed from the longest text line, as in scripts/make_erd_drawio.py.

Usage: python3 docs/pipeline/make_pipeline_drawio.py [--png]
"""
import os
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# (number, title, phase label, body lines). Every figure comes from the repo
# (data/dataset_card.md, README Phase IV, tests/test_results.md).
STAGES = [
    (1, "Data source", "Phase 0 / II", [
        "DfT anonymised MOT tests (data.gov.uk)",
        "Licence: UK Open Government Licence",
        "2023 results zip alone: 1.2 GB",
        "Extract in data/raw/ (vehicle-based sample):",
        "4,815 test results, 6,956 failure items,",
        "6 lookup files",
    ]),
    (2, "Quality check and design", "Phase II", [
        "Dataset card counts (4,815 rows):",
        "24 blank mileage, 17 duplicate items,",
        "11 odometer drops",
        "UNF > 1NF > 2NF > 3NF: 14 tables",
        "ERD + data dictionary",
    ]),
    (3, "Database", "Phase III", [
        "PDB c_20251sen120_patrick_tkm_db",
        "Admin user patrick_admin (DBA)",
        "Tablespaces TKM_DATA, TKM_IDX, TKM_TEMP",
        "ARCHIVELOG enabled (Oracle XE 21c)",
    ]),
    (4, "Cleaning and loading", "Phase IV", [
        "XT_ external tables read data/raw/",
        "> STG_ (all VARCHAR2) > CLN_ (typed)",
        "> 14 final tables, parents first",
        "CLEAN_LOG: 24 blank mileage to NULL,",
        "17 duplicate items removed",
        "Final: 4,815 inspections, 2,162 vehicles,",
        "6,939 failure items, 11 odometer alerts",
    ]),
    (5, "Business logic", "Phase V", [
        "Package truekm_pkg: record_inspection,",
        "review_alert, vehicle_history_report,",
        "rollback_risk_score, get_last_reading",
        "Bulk cursor: BULK COLLECT LIMIT + FORALL",
        "Window functions: LAG, RANK, NTILE, LEAD",
        "131 tests, all passed",
    ]),
    (6, "Rules, security and auditing", "Phase VI", [
        "Weekday/holiday triggers deny changes",
        "Compound trigger",
        "Autonomous audit log (AUDIT_LOG):",
        "denied attempts are still recorded",
    ]),
    (7, "Innovation", "Phase VII", [
        "Streamlit app + python-oracledb",
        "Connects to the PDB, calls truekm_pkg",
        "Bind variables only",
        "Rules stay in PL/SQL, not in the app",
    ]),
    (8, "Final results", "Phase VII", [
        "Buyer history report with risk level",
        "FLAGGED odometer alerts (11) to review",
        "Compliance review: typo or fraud",
        "Audit dashboard of denied actions",
    ]),
]
COLORS = ["#dae8fc", "#dae8fc", "#d5e8d4", "#d5e8d4", "#fff2cc", "#f8cecc", "#e1d5e7", "#e1d5e7"]
STROKES = ["#6c8ebf", "#6c8ebf", "#82b366", "#82b366", "#d6b656", "#b85450", "#9673a6", "#9673a6"]

BODY_PX, HEAD_PX = 15, 16        # font sizes
BODY_CW, HEAD_CW = 8.4, 9.9      # generous px per character (bold header wider)
PAD, LINE_H, HEAD_H = 24, 24, 54  # side padding, line height, header height
GAP_X, GAP_Y, MARGIN = 70, 90, 40
TITLE_H = 90


def box_width():
    w = 0
    for n, title, phase, lines in STAGES:
        w = max(w, len(f"{n}. {title}") * HEAD_CW, len(phase) * BODY_CW)
        w = max(w, max(len(l) for l in lines) * BODY_CW)
    return int(w + 2 * PAD)


def layout():
    bw = box_width()
    rows = [STAGES[:4], STAGES[4:]]
    heights = [max(HEAD_H + len(s[3]) * LINE_H + PAD for s in r) for r in rows]
    boxes = {}
    for r, row in enumerate(rows):
        y = MARGIN + TITLE_H + (0 if r == 0 else heights[0] + GAP_Y)
        for i, s in enumerate(row):
            col = i if r == 0 else 3 - i  # snake: row 2 runs right to left
            boxes[s[0]] = (MARGIN + col * (bw + GAP_X), y, bw, heights[r])
    W = MARGIN * 2 + 4 * bw + 3 * GAP_X
    H = MARGIN * 2 + TITLE_H + heights[0] + GAP_Y + heights[1] + 40
    return boxes, W, H


def arrows(boxes):
    """(x1, y1, x2, y2) for stage k -> k+1."""
    out = []
    for k in range(1, 8):
        x, y, w, h = boxes[k]
        x2, y2, w2, h2 = boxes[k + 1]
        if y == y2:
            if x2 > x:
                out.append((x + w, y + h / 2, x2, y2 + h2 / 2))
            else:
                out.append((x, y + h / 2, x2 + w2, y2 + h2 / 2))
        else:
            out.append((x + w / 2, y + h, x2 + w2 / 2, y2))
    return out


def drawio(boxes, W, H):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    cells.append(
        f'<mxCell id="title" value="TrueKm data pipeline: from raw MOT data to the buyer\'s report" '
        f'style="text;html=0;fontSize=26;fontStyle=1;align=left;verticalAlign=middle;" vertex="1" parent="1">'
        f'<mxGeometry x="{MARGIN}" y="{MARGIN - 10}" width="1400" height="40" as="geometry"/></mxCell>')
    cells.append(
        f'<mxCell id="sub" value="Patrick Ndizeye | 20251SEN120 | Group C | INSY 8311 | PDB c_20251sen120_patrick_tkm_db" '
        f'style="text;html=0;fontSize=14;align=left;verticalAlign=middle;fontColor=#555555;" vertex="1" parent="1">'
        f'<mxGeometry x="{MARGIN}" y="{MARGIN + 30}" width="1400" height="30" as="geometry"/></mxCell>')
    for i, (n, title, phase, lines) in enumerate(STAGES):
        x, y, w, h = boxes[n]
        head = escape(f"{n}. {title}") + "&#xa;" + escape(phase)
        cells.append(
            f'<mxCell id="stage{n}" value="{head}" style="swimlane;whiteSpace=nowrap;html=0;fontStyle=1;'
            f'fontSize={HEAD_PX};startSize={HEAD_H};align=center;fillColor={COLORS[i]};strokeColor={STROKES[i]};'
            f'strokeWidth=2;rounded=1;arcSize=6;swimlaneFillColor=#ffffff;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        body = "&#xa;".join(escape(l) for l in lines)
        cells.append(
            f'<mxCell id="stage{n}_body" value="{body}" style="text;html=0;whiteSpace=nowrap;overflow=visible;'
            f'align=left;verticalAlign=top;fontSize={BODY_PX};spacingLeft={PAD - 4};spacingTop=6;" vertex="1" parent="stage{n}">'
            f'<mxGeometry x="0" y="{HEAD_H}" width="{w}" height="{h - HEAD_H}" as="geometry"/></mxCell>')
    for k in range(1, 8):
        cells.append(
            f'<mxCell id="arrow{k}" style="endArrow=block;endFill=1;html=1;strokeWidth=3;strokeColor=#333333;'
            f'edgeStyle=none;" edge="1" parent="1" source="stage{k}" target="stage{k + 1}">'
            f'<mxGeometry relative="1" as="geometry"/></mxCell>')
    return ('<mxfile host="app.diagrams.net" agent="make_pipeline_drawio.py" version="24.0.0">\n'
            '  <diagram id="truekm_pipeline" name="Data pipeline">\n'
            f'    <mxGraphModel dx="{W}" dy="{H}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
            f'arrows="1" fold="1" page="1" pageScale="1" pageWidth="{W}" pageHeight="{H}" math="0" shadow="0">\n'
            '      <root>\n        ' + "\n        ".join(cells) + '\n      </root>\n    </mxGraphModel>\n'
            '  </diagram>\n</mxfile>\n')


def svg(boxes, W, H):
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="Helvetica, Arial, sans-serif">',
         '<defs><marker id="a" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker></defs>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{MARGIN}" y="{MARGIN + 18}" font-size="26" font-weight="bold">'
         'TrueKm data pipeline: from raw MOT data to the buyer\'s report</text>',
         f'<text x="{MARGIN}" y="{MARGIN + 48}" font-size="14" fill="#555">'
         'Patrick Ndizeye | 20251SEN120 | Group C | INSY 8311 | PDB c_20251sen120_patrick_tkm_db</text>']
    for (x1, y1, x2, y2) in arrows(boxes):
        p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#333" stroke-width="3" marker-end="url(#a)"/>')
    for i, (n, title, phase, lines) in enumerate(STAGES):
        x, y, w, h = boxes[n]
        p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#fff" stroke="{STROKES[i]}" stroke-width="2"/>')
        p.append(f'<path d="M{x},{y + HEAD_H} V{y + 10} a10,10 0 0 1 10,-10 H{x + w - 10} a10,10 0 0 1 10,10 V{y + HEAD_H} z" '
                 f'fill="{COLORS[i]}" stroke="{STROKES[i]}" stroke-width="2"/>')
        p.append(f'<text x="{x + w / 2}" y="{y + 23}" font-size="{HEAD_PX}" font-weight="bold" text-anchor="middle">{escape(f"{n}. {title}")}</text>')
        p.append(f'<text x="{x + w / 2}" y="{y + 44}" font-size="{HEAD_PX - 2}" font-weight="bold" text-anchor="middle" fill="#444">{escape(phase)}</text>')
        for j, l in enumerate(lines):
            p.append(f'<text x="{x + PAD}" y="{y + HEAD_H + 22 + j * LINE_H}" font-size="{BODY_PX}">{escape(l)}</text>')
    p.append('</svg>')
    return "\n".join(p)


def main():
    boxes, W, H = layout()
    out = os.path.join(HERE, "data_pipeline.drawio")
    with open(out, "w", encoding="utf-8") as f:
        f.write(drawio(boxes, W, H))
    print("wrote", out, f"(box width {boxes[1][2]}, page {W}x{H})")
    if "--png" in sys.argv:
        if not os.path.exists(CHROME):
            sys.exit("Chrome not found; open the .drawio in draw.io and export a PNG instead")
        with tempfile.TemporaryDirectory() as d:
            html = os.path.join(d, "p.html")
            with open(html, "w", encoding="utf-8") as f:
                f.write(f'<html><body style="margin:0">{svg(boxes, W, H)}</body></html>')
            png = os.path.join(HERE, "data_pipeline.png")
            subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}",
                            f"--window-size={W},{H}", "--force-device-scale-factor=2", "file://" + html],
                           check=True, capture_output=True)
            print("wrote", png)


if __name__ == "__main__":
    main()
