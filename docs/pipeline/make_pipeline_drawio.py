#!/usr/bin/env python3
"""TrueKm data pipeline diagram (Phase VII, Task 3).

Name: Patrick Ndizeye | ID: 20251SEN120 | Group: C | Project: TrueKm

Writes docs/pipeline/data_pipeline.drawio (uncompressed mxfile XML, editable in
draw.io) and, with --png, docs/pipeline/data_pipeline.png (the same layout drawn
as SVG and screenshotted with headless Chrome, used because no draw.io CLI exists).

Style (assets/brand/README.md, presentation palette): white background, thin
neutral boxes, a navy number circle per stage, thin grey arrows, navy as the only
accent. Two rows of four stages, both read left to right.
With --png the script also measures every text line in Chrome and stops if any
line is wider than its box, so nothing can be cut off.

Usage: python3 docs/pipeline/make_pipeline_drawio.py [--png]
"""
import os
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# (number, title, phase tag, two short lines). Every figure comes from the repo:
# data/dataset_card.md (raw counts), docs/PHASE_DETAILS.md (PDB, Phase IV CLEAN_LOG,
# final row counts) and tests/test_results.md (131 PASS).
STAGES = [
    (1, "Data source", "PHASE 0 / II", ["DfT anonymised MOT tests (OGL)",
                                        "4,815 results · 6,956 items"]),
    (2, "Quality and design", "PHASE II", ["24 blank mileage · 17 duplicates",
                                           "11 drops · 3NF: 14 tables + ERD"]),
    (3, "Database", "PHASE III", ["Oracle XE 21c pluggable database",
                                  "3 tablespaces · ARCHIVELOG on"]),
    (4, "Clean and load", "PHASE IV", ["XT_ → STG_ → CLN_ → 14 tables",
                                       "4,815 inspections · 2,162 vehicles"]),
    (5, "Business logic", "PHASE V", ["Package truekm_pkg · bulk cursor",
                                      "131 tests, all passed"]),
    (6, "Rules and auditing", "PHASE VI", ["Weekday / holiday changes denied",
                                           "Autonomous AUDIT_LOG"]),
    (7, "Innovation", "PHASE VII", ["Streamlit + python-oracledb",
                                    "Bind variables · no rules in app"]),
    (8, "Final results", "PHASE VII", ["Buyer report with risk level",
                                       "11 alerts flagged for review"]),
]
BAND = ["Raw data", "Oracle PDB", "PL/SQL rules", "App"]
TITLE = "TrueKm data pipeline: from raw MOT data to the buyer's report"
SUB = "Patrick Ndizeye  ·  20251SEN120  ·  Group C  ·  INSY 8311"

NAVY, BODY, SLATE, RULE, LIGHT = "#0B1F3A", "#334155", "#64748B", "#CBD5E1", "#F1F5F9"
FONT = "'Helvetica Neue', Helvetica, Arial, sans-serif"

BW, BH = 380, 168            # stage box
GX, GY = 56, 72              # gaps between boxes (GY holds the row-change connector)
M = 48                       # outer margin
TITLE_H = 92                 # title block height
BAND_GAP, BAND_H = 40, 52
W = 2 * M + 4 * BW + 3 * GX
H = M + TITLE_H + 2 * BH + GY + BAND_GAP + BAND_H + M

# text positions inside a box (relative to its top-left)
CX, CY, CR = 40, 42, 18      # number circle centre and radius
TX = 72                      # title / phase x
TITLE_Y, PHASE_Y = 40, 62    # baselines
DIV_Y = 86                   # hairline under the header
L1_Y, L2_Y = 118, 146        # body baselines
TITLE_PX, PHASE_PX, BODY_PX, NUM_PX = 21, 13, 17, 17


def boxes():
    out = {}
    for n, *_ in STAGES:
        r, c = divmod(n - 1, 4)
        out[n] = (M + c * (BW + GX), M + TITLE_H + r * (BH + GY), BW, BH)
    return out


def band_y():
    return M + TITLE_H + 2 * BH + GY + BAND_GAP


def connectors(b):
    """Polylines for stage k -> k+1: straight in a row, an elbow from 4 back to 5."""
    out = []
    for k in range(1, 8):
        x, y, w, h = b[k]
        x2, y2, w2, h2 = b[k + 1]
        if y == y2:
            out.append([(x + w, y + h / 2), (x2, y2 + h2 / 2)])
        else:
            mid = y + h + GY / 2
            out.append([(x + w / 2, y + h), (x + w / 2, mid), (x2 + w2 / 2, mid), (x2 + w2 / 2, y2)])
    return out


# ------------------------------------------------------------------ draw.io
def drawio(b):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    txt = lambda id_, v, x, y, w, h, style, parent="1": cells.append(
        f'<mxCell id="{id_}" value="{escape(v)}" style="text;html=0;whiteSpace=nowrap;{style}" vertex="1" '
        f'parent="{parent}"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    font = "fontFamily=Helvetica Neue;"
    txt("title", TITLE, M, M - 6, 1400, 36, f"{font}fontSize=26;fontStyle=1;fontColor={NAVY};align=left;verticalAlign=middle;")
    txt("sub", SUB, M, M + 32, 1400, 24, f"{font}fontSize=15;fontColor={SLATE};align=left;verticalAlign=middle;")
    for n, title, phase, lines in STAGES:
        x, y, w, h = b[n]
        cells.append(
            f'<mxCell id="stage{n}" value="" style="rounded=1;arcSize=4;absoluteArcSize=1;whiteSpace=wrap;html=0;'
            f'fillColor=#FFFFFF;strokeColor={RULE};strokeWidth=1.5;container=1;collapsible=0;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        cells.append(
            f'<mxCell id="stage{n}_num" value="{n}" style="ellipse;html=0;fillColor={NAVY};strokeColor=none;'
            f'{font}fontColor=#FFFFFF;fontSize={NUM_PX};fontStyle=1;" vertex="1" parent="stage{n}">'
            f'<mxGeometry x="{CX - CR}" y="{CY - CR}" width="{2 * CR}" height="{2 * CR}" as="geometry"/></mxCell>')
        txt(f"stage{n}_title", title, TX, TITLE_Y - 22, w - TX - 16, 26,
            f"{font}fontSize={TITLE_PX};fontStyle=1;fontColor={NAVY};align=left;verticalAlign=middle;", f"stage{n}")
        txt(f"stage{n}_phase", phase, TX, PHASE_Y - 14, w - TX - 16, 18,
            f"{font}fontSize={PHASE_PX};fontStyle=1;fontColor={SLATE};align=left;verticalAlign=middle;", f"stage{n}")
        cells.append(
            f'<mxCell id="stage{n}_rule" value="" style="line;html=0;strokeColor=#E2E8F0;strokeWidth=1;" vertex="1" '
            f'parent="stage{n}"><mxGeometry x="24" y="{DIV_Y}" width="{w - 48}" height="1" as="geometry"/></mxCell>')
        txt(f"stage{n}_body", "\n".join(lines), 24, DIV_Y + 12, w - 40, 64,
            f"{font}fontSize={BODY_PX};fontColor={BODY};align=left;verticalAlign=top;spacing=0;", f"stage{n}")
    for k in range(1, 8):
        elbow = "edgeStyle=orthogonalEdgeStyle;" if k == 4 else "edgeStyle=none;"
        exits = "exitX=0.5;exitY=1;entryX=0.5;entryY=0;" if k == 4 else "exitX=1;exitY=0.5;entryX=0;entryY=0.5;"
        cells.append(
            f'<mxCell id="arrow{k}" style="{elbow}{exits}endArrow=block;endFill=1;endSize=7;html=1;strokeWidth=1.5;'
            f'strokeColor={SLATE};rounded=0;" edge="1" parent="1" source="stage{k}" target="stage{k + 1}">'
            f'<mxGeometry relative="1" as="geometry"/></mxCell>')
    by = band_y()
    cells.append(
        f'<mxCell id="band" value="{escape("   →   ".join(BAND))}" style="rounded=1;arcSize=4;absoluteArcSize=1;html=0;'
        f'fillColor={LIGHT};strokeColor=none;{font}fontSize=17;fontStyle=1;fontColor={NAVY};align=center;verticalAlign=middle;" '
        f'vertex="1" parent="1"><mxGeometry x="{M}" y="{by}" width="{W - 2 * M}" height="{BAND_H}" as="geometry"/></mxCell>')
    return ('<mxfile host="app.diagrams.net" agent="make_pipeline_drawio.py" version="24.0.0">\n'
            '  <diagram id="truekm_pipeline" name="Data pipeline">\n'
            f'    <mxGraphModel dx="{W}" dy="{H}" grid="1" gridSize="8" guides="1" tooltips="1" connect="1" '
            f'arrows="1" fold="1" page="1" pageScale="1" pageWidth="{W}" pageHeight="{H}" math="0" shadow="0" '
            f'background="#FFFFFF">\n'
            '      <root>\n        ' + "\n        ".join(cells) + '\n      </root>\n    </mxGraphModel>\n'
            '  </diagram>\n</mxfile>\n')


# ------------------------------------------------------------------ SVG (PNG render)
def svg(b):
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<defs><marker id="a" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto" markerUnits="userSpaceOnUse">'
         f'<path d="M0,0 L9,4.5 L0,9 z" fill="{SLATE}"/></marker></defs>',
         f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
         f'<text class="fit" data-max="{W - 2 * M}" x="{M}" y="{M + 20}" font-size="26" font-weight="600" fill="{NAVY}">{escape(TITLE)}</text>',
         f'<text x="{M}" y="{M + 50}" font-size="15" fill="{SLATE}">{escape(SUB)}</text>']
    for pts in connectors(b):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts[:-1])
        # stop the line 1px short so the arrow tip touches the box border
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        xb2 = xb - (1 if xb > xa else -1 if xb < xa else 0)
        yb2 = yb - (1 if yb > ya else 0)
        d += f" L{xb2:.1f},{yb2:.1f}"
        p.append(f'<path d="{d}" fill="none" stroke="{SLATE}" stroke-width="1.5" marker-end="url(#a)"/>')
    for n, title, phase, lines in STAGES:
        x, y, w, h = b[n]
        inner = w - TX - 16
        p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#FFFFFF" stroke="{RULE}" stroke-width="1.5"/>')
        p.append(f'<circle cx="{x + CX}" cy="{y + CY}" r="{CR}" fill="{NAVY}"/>')
        p.append(f'<text x="{x + CX}" y="{y + CY + 6}" font-size="{NUM_PX}" font-weight="600" fill="#FFFFFF" text-anchor="middle">{n}</text>')
        p.append(f'<text class="fit" data-max="{inner}" x="{x + TX}" y="{y + TITLE_Y}" font-size="{TITLE_PX}" font-weight="600" fill="{NAVY}">{escape(title)}</text>')
        p.append(f'<text x="{x + TX}" y="{y + PHASE_Y}" font-size="{PHASE_PX}" font-weight="600" letter-spacing="1.2" fill="{SLATE}">{escape(phase)}</text>')
        p.append(f'<line x1="{x + 24}" y1="{y + DIV_Y}" x2="{x + w - 24}" y2="{y + DIV_Y}" stroke="#E2E8F0" stroke-width="1"/>')
        for yy, line in zip((L1_Y, L2_Y), lines):
            p.append(f'<text class="fit" data-max="{w - 48}" x="{x + 24}" y="{y + yy}" font-size="{BODY_PX}" fill="{BODY}">{escape(line)}</text>')
    by = band_y()
    p.append(f'<rect x="{M}" y="{by}" width="{W - 2 * M}" height="{BAND_H}" rx="4" fill="{LIGHT}"/>')
    seg = (W - 2 * M) / len(BAND)
    for i, label in enumerate(BAND):
        cx = M + seg * (i + 0.5)
        p.append(f'<text x="{cx}" y="{by + BAND_H / 2 + 6}" font-size="17" font-weight="600" fill="{NAVY}" text-anchor="middle">{escape(label)}</text>')
        if i:
            p.append(f'<text x="{M + seg * i}" y="{by + BAND_H / 2 + 6}" font-size="17" fill="{SLATE}" text-anchor="middle">→</text>')
    p.append('</svg>')
    return "\n".join(p)


FIT_JS = """<script>
const bad = [];
document.querySelectorAll('text.fit').forEach(t => {
  const w = t.getComputedTextLength();
  if (w > +t.dataset.max) bad.push(t.textContent + ' (' + w.toFixed(0) + ' > ' + t.dataset.max + ')');
});
document.body.setAttribute('data-overflow', bad.join(' | ') || 'none');
</script>"""


def main():
    b = boxes()
    out = os.path.join(HERE, "data_pipeline.drawio")
    with open(out, "w", encoding="utf-8") as f:
        f.write(drawio(b))
    print("wrote", out, f"(page {W}x{H})")
    if "--png" not in sys.argv:
        return
    if not os.path.exists(CHROME):
        sys.exit("Chrome not found; open the .drawio in draw.io and export a PNG instead")
    with tempfile.TemporaryDirectory() as d:
        html = os.path.join(d, "p.html")
        with open(html, "w", encoding="utf-8") as f:
            f.write(f'<html><body style="margin:0">{svg(b)}{FIT_JS}</body></html>')
        dom = subprocess.run([CHROME, "--headless", "--disable-gpu", "--dump-dom", "file://" + html],
                             check=True, capture_output=True, text=True).stdout
        overflow = dom.split('data-overflow="', 1)[1].split('"', 1)[0] if 'data-overflow="' in dom else "unknown"
        print("text overflow check:", overflow)
        if overflow != "none":
            sys.exit("a text line is wider than its box; shorten it")
        png = os.path.join(HERE, "data_pipeline.png")
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}",
                        f"--window-size={W},{H}", "--force-device-scale-factor=2", "file://" + html],
                       check=True, capture_output=True)
        print("wrote", png)


if __name__ == "__main__":
    main()
