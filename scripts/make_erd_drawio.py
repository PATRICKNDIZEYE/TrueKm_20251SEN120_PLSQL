#!/usr/bin/env python3
# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
"""Generate the Phase IV final ERD (draw.io) from the LIVE Oracle schema.

Usage (from the repo root):
    python3 scripts/make_erd_drawio.py              # query the PDB as SYS, save the TSV, write the .drawio, validate
    python3 scripts/make_erd_drawio.py --from-tsv   # reuse docs/design/erd_metadata.tsv (no database needed)

Step 1  query dba_tab_columns / dba_constraints / dba_cons_columns (OWNER='PATRICK_ADMIN',
        the 14 design tables only) through `docker exec ... sqlplus / as sysdba`
        (no password needed) and save the result to docs/design/erd_metadata.tsv.
Step 2  build docs/design/erd.drawio (uncompressed mxfile XML) from that TSV.
Step 3  validate: every FK (constraint type R) is an edge with the right delete rule,
        and the column counts per table match the metadata (and, on a live run,
        an independent count query against dba_*).
"""
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
TSV = ROOT / "docs" / "design" / "erd_metadata.tsv"
OUT = ROOT / "docs" / "design" / "erd.drawio"

DOCKER = ["docker", "--context", "colima-oracle", "exec", "-i", "oracle-xe", "sqlplus", "-s", "/", "as", "sysdba"]
PDB = "C_20251SEN120_PATRICK_TKM_DB"
OWNER = "PATRICK_ADMIN"
TABLES = ["APP_USER", "AUDIT_LOG", "FAILURE_ITEM", "FUEL_TYPE", "INSPECTION", "MAKE", "MODEL",
          "ODOMETER_ALERT", "REJECTION_REASON", "RFR_LOCATION", "TEST_ITEM", "TEST_OUTCOME",
          "TEST_TYPE", "VEHICLE"]
IN_LIST = ",".join("'%s'" % t for t in TABLES)
TITLE = "TrueKm – Final ERD (PDB c_20251sen120_patrick_tkm_db)"


# --------------------------------------------------------------------------- query
def sql_script():
    t = "chr(9)"
    return f"""set pagesize 0 linesize 4000 feedback off heading off trimspool on
alter session set container={PDB};
select 'COL'||{t}||table_name||{t}||column_id||{t}||column_name||{t}||data_type||{t}||nvl(data_length,0)||{t}||nvl(data_precision,-1)||{t}||nvl(data_scale,-1)||{t}||nvl(char_length,0)||{t}||nullable||{t}||nvl(char_used,'-')
  from dba_tab_columns where owner='{OWNER}' and table_name in ({IN_LIST}) order by table_name, column_id;
select 'CON'||{t}||c.table_name||{t}||c.constraint_name||{t}||c.constraint_type||{t}||nvl(c.delete_rule,'-')||{t}||nvl(c.r_constraint_name,'-')||{t}||
       nvl((select r.table_name from dba_constraints r where r.owner=c.r_owner and r.constraint_name=c.r_constraint_name),'-')||{t}||
       nvl(replace(replace(c.search_condition_vc,chr(10),' '),chr(9),' '),'-')
  from dba_constraints c where c.owner='{OWNER}' and c.constraint_type in ('P','U','R','C') and c.table_name in ({IN_LIST})
  order by c.table_name, c.constraint_type, c.constraint_name;
select 'CCOL'||{t}||table_name||{t}||constraint_name||{t}||position||{t}||column_name
  from dba_cons_columns where owner='{OWNER}' and position is not null and table_name in ({IN_LIST}) order by table_name, constraint_name, position;
exit
"""


def count_script():
    return f"""set pagesize 0 linesize 400 feedback off heading off trimspool on
alter session set container={PDB};
select 'NFK'||chr(9)||count(*) from dba_constraints where owner='{OWNER}' and constraint_type='R' and table_name in ({IN_LIST});
select 'NCOL'||chr(9)||table_name||chr(9)||count(*) from dba_tab_columns where owner='{OWNER}' and table_name in ({IN_LIST}) group by table_name;
exit
"""


def run_sqlplus(script):
    r = subprocess.run(DOCKER, input=script, capture_output=True, text=True, timeout=240)
    if r.returncode != 0 and not r.stdout:
        sys.exit("sqlplus failed: " + r.stderr)
    return r.stdout


def query_live():
    out = run_sqlplus(sql_script())
    lines = [l.rstrip("\r") for l in out.splitlines() if re.match(r"^(COL|CON|CCOL)\t", l)]
    if not any(l.startswith("COL\t") for l in lines):
        sys.exit("no column rows returned; sqlplus output was:\n" + out)
    TSV.parent.mkdir(parents=True, exist_ok=True)
    TSV.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"saved {len(lines)} metadata rows to {TSV.relative_to(ROOT)}")


def live_counts():
    out = run_sqlplus(count_script())
    nfk, ncol = None, {}
    for l in out.splitlines():
        p = l.split("\t")
        if p[0] == "NFK":
            nfk = int(p[1])
        elif p[0] == "NCOL":
            ncol[p[1]] = int(p[2])
    return nfk, ncol


# --------------------------------------------------------------------------- parse
def parse_tsv():
    cols = OrderedDict((t, []) for t in TABLES)
    cons = []
    ccols = defaultdict(list)
    for line in TSV.read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if p[0] == "COL":
            cols[p[1]].append(dict(pos=int(p[2]), name=p[3], type=p[4], length=int(p[5]), prec=int(p[6]),
                                   scale=int(p[7]), clen=int(p[8]), nullable=p[9] == "Y", used=p[10]))
        elif p[0] == "CON":
            cons.append(dict(table=p[1], name=p[2], type=p[3], delete=p[4], rname=p[5], rtable=p[6], cond=p[7]))
        elif p[0] == "CCOL" and p[3]:
            ccols[(p[1], p[2])].append((int(p[3]), p[4]))
    for k in ccols:
        ccols[k] = [c for _, c in sorted(ccols[k])]
    for t in cols:
        cols[t].sort(key=lambda c: c["pos"])
    return cols, cons, ccols


def type_text(c):
    t = c["type"]
    if t == "NUMBER":
        if c["prec"] < 0:
            return "NUMBER"
        return f"NUMBER({c['prec']},{c['scale']})" if c["scale"] > 0 else f"NUMBER({c['prec']})"
    if t in ("VARCHAR2", "CHAR", "NVARCHAR2", "NCHAR"):
        return f"{t}({c['clen']} CHAR)" if c["used"] == "C" else f"{t}({c['clen']})"
    if t == "RAW":
        return f"RAW({c['length']})"
    return t


def markers(table, c, cons, ccols):
    m = []
    n = c["name"]
    if any(k["type"] == "P" and k["table"] == table and n in ccols[(table, k["name"])] for k in cons):
        m.append("PK")
    if any(k["type"] == "R" and k["table"] == table and n in ccols[(table, k["name"])] for k in cons):
        m.append("FK")
    if any(k["type"] == "U" and k["table"] == table and n in ccols[(table, k["name"])] for k in cons):
        m.append("UQ")
    for k in cons:
        if k["type"] == "C" and k["table"] == table and not re.search(r'IS NOT NULL\s*$', k["cond"]):
            if re.search(r'\b%s\b' % re.escape(n), k["cond"], re.I) or re.search(r'"%s"' % re.escape(n), k["cond"]):
                if "CK" not in m:
                    m.append("CK")
    if not c["nullable"]:
        m.append("NN")
    return " ".join(m)


# --------------------------------------------------------------------------- layout
W, GAP, X0 = 280, 340, 60
HDR, ROW = 28, 22
CHAR_PX = 7.5      # estimated px per character at fontSize=11 (bold names included)
CELL_PAD = 20      # padding added to every cell width (spacingLeft/Right + safety margin)
MIN_W = dict(n=120, t=80, m=60)
PLACE = {  # table -> (column, row)   A = above INSPECTION, B = middle, C = below
    "TEST_OUTCOME": (2, 0), "TEST_TYPE": (3, 0), "RFR_LOCATION": (4, 0),
    "MAKE": (0, 1), "MODEL": (1, 1), "VEHICLE": (2, 1), "INSPECTION": (3, 1),
    "FAILURE_ITEM": (4, 1), "REJECTION_REASON": (5, 1), "TEST_ITEM": (6, 1),
    "FUEL_TYPE": (2, 2), "ODOMETER_ALERT": (3, 2), "APP_USER": (4, 2), "AUDIT_LOG": (5, 2),
}
BAND_AB, BAND_BC = 200, 240
TOP = 170

# routing per FK: (exit side, offset px, entry side, offset px, [waypoints as ('x'|'y', ...) resolved below])
# offsets are pixels along the side (from top for L/R, from left for T/B).
ROUTES = {
    "FK_MODEL_MAKE": ("L", 60, "R", 60, None),
    "FK_VEHICLE_MODEL": ("L", 60, "R", 60, None),
    "FK_VEHICLE_FUEL_TYPE": ("B", 140, "T", 140, None),
    "FK_INSPECTION_VEHICLE": ("L", 60, "R", 60, None),
    "FK_INSPECTION_TEST_TYPE": ("T", 170, "B", 170, None),
    "FK_INSPECTION_TEST_OUTCOME": ("T", 30, "B", 220, "ab75"),
    "FK_INSPECTION_APP_USER": ("B", 262, "T", 140, "bc_low"),
    "FK_TEST_ITEM_TEST_ITEM": ("R", "loop1", "R", "loop1", "loop1"),
    "FK_TEST_ITEM_TEST_ITEM_SECTION": ("R", "loop2", "R", "loop2", "loop2"),
    "FK_REJECTION_REASON_TEST_ITEM": ("R", 60, "L", 60, None),
    "FK_FAILURE_ITEM_INSPECTION": ("L", 60, "R", 60, None),
    "FK_FAILURE_ITEM_REJECTION_REASON": ("R", 60, "L", 60, None),
    "FK_FAILURE_ITEM_RFR_LOCATION": ("T", 140, "B", 140, None),
    "FK_ODOMETER_ALERT_INSPECTION_FLAGGED": ("T", 30, "B", 30, None),
    "FK_ODOMETER_ALERT_INSPECTION_PREVIOUS": ("T", 140, "B", 140, None),
    "FK_ODOMETER_ALERT_INSPECTION_CORRECTED": ("T", 230, "B", 230, None),
    "FK_ODOMETER_ALERT_APP_USER": ("R", 60, "L", 60, None),
    "FK_AUDIT_LOG_APP_USER": ("L", 60, "R", 60, None),
}
# label placement tweaks: (relative position along edge -1..1, x offset px)
LABEL = {
    "FK_ODOMETER_ALERT_INSPECTION_FLAGGED": (-0.2, -150),
    "FK_ODOMETER_ALERT_INSPECTION_PREVIOUS": (0.7, 0),
    "FK_ODOMETER_ALERT_INSPECTION_CORRECTED": (-0.2, 150),
}


def est_width(text):
    """Estimated rendered text width in px (the validator requires cell width >= len*7.5 + 10)."""
    return len(text) * CHAR_PX + 10


def table_widths(cols, cons, ccols):
    """Per table: widths of the name/type/marker cells (from the longest text) and the total table width."""
    out = {}
    for t in TABLES:
        wn = max([MIN_W["n"]] + [math.ceil(len(c["name"]) * CHAR_PX + CELL_PAD) for c in cols[t]])
        wt = max([MIN_W["t"]] + [math.ceil(len(type_text(c)) * CHAR_PX + CELL_PAD) for c in cols[t]])
        wm = max([MIN_W["m"]] + [math.ceil(len(markers(t, c, cons, ccols)) * CHAR_PX + CELL_PAD) for c in cols[t]])
        w = max(wn + wt + wm, math.ceil(len(t) * 10 + 40))   # header is bold 14 px
        wn += w - (wn + wt + wm)                              # give any slack to the name cell
        out[t] = dict(n=wn, t=wt, m=wm, w=w)
    return out


def build_layout(cols, cons, ccols):
    tw = table_widths(cols, cons, ccols)
    ncol = max(c for c, _ in PLACE.values()) + 1
    colw = [max(tw[t]["w"] for t in TABLES if PLACE[t][0] == c) for c in range(ncol)]
    colx = [X0]
    for c in range(ncol - 1):
        colx.append(colx[-1] + colw[c] + GAP)
    height = {t: HDR + ROW * len(cols[t]) for t in TABLES}
    rowh = {r: max(height[t] for t in TABLES if PLACE[t][1] == r) for r in (0, 1, 2)}
    ytop = {0: TOP}
    ytop[1] = ytop[0] + rowh[0] + BAND_AB
    ytop[2] = ytop[1] + rowh[1] + BAND_BC
    box = {}
    for t in TABLES:
        c, r = PLACE[t]
        box[t] = dict(x=colx[c], y=ytop[r], w=tw[t]["w"], h=height[t])
    return box, ytop, rowh, tw, colx[-1] + colw[-1]


def side_point(b, side, off):
    if side == "L":
        return (b["x"], b["y"] + off)
    if side == "R":
        return (b["x"] + b["w"], b["y"] + off)
    if side == "T":
        return (b["x"] + off, b["y"])
    return (b["x"] + off, b["y"] + b["h"])


# --------------------------------------------------------------------------- build xml
class Ids:
    n = 1

    @classmethod
    def new(cls):
        cls.n += 1
        return f"c{cls.n}"


def build(cols, cons, ccols):
    box, ytop, rowh, tw, right_edge = build_layout(cols, cons, ccols)
    fks = [k for k in cons if k["type"] == "R"]
    pks = {k["table"]: ccols[(k["table"], k["name"])] for k in cons if k["type"] == "P"}
    cells = []
    tid = {}
    paths = {}   # fk name -> list of points (for geometry verification)

    def vertex(i, value, style, x, y, w, h, parent="1"):
        cells.append(f'<mxCell id="{i}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" vertex="1" parent="{parent}">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    # title
    vertex("title", TITLE, "text;html=0;fontSize=24;fontStyle=1;align=left;verticalAlign=middle;", X0, 40, 1500, 40)
    vertex("subtitle", "Generated by scripts/make_erd_drawio.py from dba_tab_columns / dba_constraints / dba_cons_columns "
           "(OWNER=PATRICK_ADMIN, 14 design tables)", "text;html=0;fontSize=12;align=left;verticalAlign=middle;fontColor=#555555;",
           X0, 80, 1500, 24)

    # tables
    for t in TABLES:
        b = box[t]
        tid[t] = "t_" + t
        vertex(tid[t], t, "swimlane;fontStyle=1;fontSize=14;align=center;startSize=%d;horizontal=1;html=0;"
               "fillColor=#dae8fc;strokeColor=#6c8ebf;swimlaneFillColor=#ffffff;collapsible=0;"
               "rounded=0;shadow=0;" % HDR, b["x"], b["y"], b["w"], b["h"])
        for i, c in enumerate(cols[t]):
            y = HDR + i * ROW
            mk = markers(t, c, cons, ccols)
            is_pk = "PK" in mk.split()
            fs = "fontStyle=1;" if is_pk else ""
            base = "text;html=0;align=left;verticalAlign=middle;spacingLeft=6;whiteSpace=nowrap;overflow=visible;fontSize=11;" + fs
            vertex(f"{tid[t]}_r{i}_n", c["name"], base, 0, y, tw[t]["n"], ROW, tid[t])
            vertex(f"{tid[t]}_r{i}_t", type_text(c), base + "fontColor=#444444;", tw[t]["n"], y, tw[t]["t"], ROW, tid[t])
            vertex(f"{tid[t]}_r{i}_m", mk, base.replace("align=left", "align=right") + "fontColor=#b85450;spacingRight=6;", tw[t]["n"] + tw[t]["t"], y, tw[t]["m"], ROW, tid[t])

    # edges
    for k in sorted(fks, key=lambda k: k["name"]):
        child, parent = k["table"], k["rtable"]
        fcols = ccols[(child, k["name"])]
        nullable = any(c["nullable"] for c in cols[child] if c["name"] in fcols)
        rt = ROUTES[k["name"]]
        bc, bp = box[child], box[parent]
        xs, os_, xe, oe, special = rt
        pts_mid = []
        if special == "loop1" or special == "loop2":
            h = bc["h"]
            a, b2, dx = ((0.25, 0.42, 60) if special == "loop1" else (0.62, 0.82, 130))
            ya, yb = round(h * a), round(h * b2)
            p0, p1 = side_point(bc, "R", ya), side_point(bc, "R", yb)
            pts_mid = [(p0[0] + dx, p0[1]), (p1[0] + dx, p1[1])]
            xs_off, xe_off = ya, yb
        else:
            xs_off, xe_off = os_, oe
            p0, p1 = side_point(bc, xs, xs_off), side_point(bp, xe, xe_off)
            if special == "ab75":      # up from INSPECTION, left in the band, up into TEST_OUTCOME
                ymid = ytop[1] - 50
                pts_mid = [(p0[0], ymid), (p1[0], ymid)]
            elif special == "bc_low":  # down from INSPECTION, right in the band, down into APP_USER
                ymid = ytop[2] - 50
                pts_mid = [(p0[0], ymid), (p1[0], ymid)]
        paths[k["name"]] = [p0] + pts_mid + [p1]

        sx_f = lambda side, off, b: (  # constraint fractions
            (0 if side == "L" else 1 if side == "R" else off / b["w"]),
            (0 if side == "T" else 1 if side == "B" else off / b["h"]))
        ex, ey = sx_f(xs, xs_off, bc)
        nx, ny = sx_f(xe, xe_off, bp)
        parent_end = "ERzeroToOne" if nullable else "ERmandOne"
        label = f"{k['name'].lower()} — ON DELETE {k['delete']}"
        style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;html=0;endFill=0;startFill=0;"
                 f"startArrow=ERzeroToMany;endArrow={parent_end};startSize=14;endSize=14;"
                 f"exitX={ex:.4f};exitY={ey:.4f};exitDx=0;exitDy=0;entryX={nx:.4f};entryY={ny:.4f};entryDx=0;entryDy=0;"
                 "fontSize=9;labelBackgroundColor=#ffffff;strokeColor=#333333;strokeWidth=1.5;")
        lab_x, lab_off = LABEL.get(k["name"], (0, 0))
        if special in ("loop1", "loop2"):
            lab_x = 0
            lab_off = 6 + len(label) * 2.6 + 0
        pts_xml = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts_mid)
        arr = f'<Array as="points">{pts_xml}</Array>' if pts_mid else ""
        cells.append(f'<mxCell id="e_{k["name"].lower()}" value="{escape(label)}" style="{style}" edge="1" parent="1" '
                     f'source="{tid[child]}" target="{tid[parent]}">'
                     f'<mxGeometry relative="1" x="{lab_x}" as="geometry">{arr}'
                     f'<mxPoint as="offset" x="{lab_off:.0f}" y="0"/></mxGeometry></mxCell>')

    # legend (bottom-left, below/left of the tables in row C)
    lx, ly = X0, ytop[2]
    lines = [
        ("Legend", True),
        ("Column markers:  PK primary key | FK foreign key | UQ unique | CK check constraint | NN NOT NULL", False),
        ("Crow's-foot ends (drawn at the table the line touches):", True),
        ("   ERmandOne  ||  exactly one parent (FK column is NOT NULL)", False),
        ("   ERzeroToOne  o|  zero or one parent (FK column is nullable)", False),
        ("   ERzeroToMany  o<  zero, one or many child rows", False),
        ("Edges run from the child (FK holder) to the parent; label = constraint name — delete rule:", True),
        ("   ON DELETE CASCADE   deleting the parent also deletes its child rows", False),
        ("   ON DELETE SET NULL   deleting the parent sets the child FK column to NULL", False),
        ("   ON DELETE NO ACTION   deleting a referenced parent is rejected (Oracle default)", False),
        ("Column order, types and sizes are exactly as in the database (dba_tab_columns).", False),
    ]
    lh = 24 * len(lines) + 20
    vertex("legend_box", "", "rounded=0;whiteSpace=wrap;html=0;fillColor=#fffbe6;strokeColor=#d6b656;", lx, ly, 900, lh)
    for i, (txt, bold) in enumerate(lines):
        vertex(f"legend_{i}", txt, "text;html=0;align=left;verticalAlign=middle;fontSize=12;" + ("fontStyle=1;" if bold else ""),
               lx + 12, ly + 10 + i * 24, 876, 24)
    legend_rect = dict(x=lx, y=ly, w=900, h=lh)

    total_w = right_edge + 400
    total_h = ytop[2] + max(rowh[2], lh) + 120
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<mxfile host="app.diagrams.net" agent="make_erd_drawio.py" version="24.0.0">\n'
           '  <diagram id="truekm-final-erd" name="Final ERD">\n'
           f'    <mxGraphModel dx="1600" dy="1000" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
           f'fold="1" page="1" pageScale="1" pageWidth="{total_w}" pageHeight="{total_h}" math="0" shadow="0">\n'
           '      <root>\n        <mxCell id="0"/>\n        <mxCell id="1" parent="0"/>\n'
           + "\n".join("        " + c for c in cells) +
           '\n      </root>\n    </mxGraphModel>\n  </diagram>\n</mxfile>\n')
    OUT.write_text(xml, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(xml)//1024} KiB)")
    return box, paths, legend_rect


# --------------------------------------------------------------------------- validate
def seg_hits_rect(p, q, r, inset=3):
    x1, x2 = sorted((p[0], q[0]))
    y1, y2 = sorted((p[1], q[1]))
    return not (x2 <= r["x"] + inset or x1 >= r["x"] + r["w"] - inset or y2 <= r["y"] + inset or y1 >= r["y"] + r["h"] - inset)


def validate(cols, cons, ccols, box, paths, legend_rect, live=None):
    ok = True
    tree = ET.parse(OUT)
    root = tree.getroot()
    assert root.tag == "mxfile", "root is not mxfile"
    cells = {c.get("id"): c for c in root.iter("mxCell")}
    print("\n== validation ==")
    print("XML parses OK, root element = mxfile")

    # tables
    tabs = [c for c in cells.values() if c.get("vertex") == "1" and c.get("style", "").startswith("swimlane")]
    names = sorted(c.get("value") for c in tabs)
    good = names == sorted(TABLES)
    ok &= good
    print(f"table shapes: {len(tabs)} (expected 14) names match: {good}")

    # column counts
    for t in TABLES:
        rows = [c for c in cells.values() if c.get("parent") == "t_" + t and c.get("id").endswith("_n")]
        db = len(cols[t])
        lv = live[1].get(t) if live else None
        good = len(rows) == db and (lv is None or lv == db)
        ok &= good
        print(f"  {t:17s} columns in drawio={len(rows):2d}  metadata={db:2d}" + (f"  live count={lv:2d}" if live else "") + ("  OK" if good else "  MISMATCH"))
        # same order as DB
        order = [c.get("value") for c in sorted(rows, key=lambda c: int(c.get("id").split("_r")[1].split("_")[0]))]
        if order != [c["name"] for c in cols[t]]:
            ok = False
            print("    column ORDER mismatch in", t)

    # cell widths: every name/type/marker cell must fit its estimated text width
    short = []
    nrows = 0
    for c in cells.values():
        cid = c.get("id")
        if c.get("vertex") == "1" and re.search(r"_r\d+_[ntm]$", cid):
            nrows += 1
            w = float(c.find("mxGeometry").get("width"))
            need = est_width(c.get("value") or "")
            if w < need:
                short.append((cid, c.get("value"), w, need))
    print(f"row cells checked for width >= len*{CHAR_PX}+10: {nrows}; too narrow: {short or 'none'}")
    ok &= nrows > 0 and not short
    for t in TABLES:   # the three cells must exactly tile the table width
        rr = [c.find("mxGeometry") for c in cells.values() if c.get("parent") == "t_" + t and re.search(r"_r0_[ntm]$", c.get("id"))]
        if sum(float(g.get("width")) for g in rr) != box[t]["w"]:
            ok = False
            print("  cell widths do not tile table", t)

    # FKs
    fks = [k for k in cons if k["type"] == "R"]
    edges = [c for c in cells.values() if c.get("edge") == "1"]
    print(f"FK constraints in metadata: {len(fks)}" + (f", live dba_constraints count: {live[0]}" if live else "") + f"; edges in drawio: {len(edges)}")
    ok &= len(fks) == 18 == len(edges) and (live is None or live[0] == 18)
    for k in sorted(fks, key=lambda k: k["name"]):
        e = cells.get("e_" + k["name"].lower())
        want = f"{k['name'].lower()} — ON DELETE {k['delete']}"
        good = (e is not None and e.get("value") == want and e.get("source") == "t_" + k["table"]
                and e.get("target") == "t_" + k["rtable"] and "endArrow=ER" in e.get("style") and "startArrow=ERzeroToMany" in e.get("style"))
        ok &= good
        print(f"  {'OK ' if good else 'BAD'} {k['table']:15s} -> {k['rtable']:16s} {e.get('value') if e is not None else 'MISSING'}")

    # geometry: no box overlaps, no edge segment through a foreign box
    names_ = list(box)
    ov = [(a, b) for i, a in enumerate(names_) for b in names_[i + 1:]
          if not (box[a]["x"] + box[a]["w"] + 20 <= box[b]["x"] or box[b]["x"] + box[b]["w"] + 20 <= box[a]["x"]
                  or box[a]["y"] + box[a]["h"] + 20 <= box[b]["y"] or box[b]["y"] + box[b]["h"] + 20 <= box[a]["y"])]
    print("overlapping boxes:", ov or "none")
    ok &= not ov
    bad = []
    for fk, pts in paths.items():
        for p, q in zip(pts, pts[1:]):
            for t, r in box.items():
                if seg_hits_rect(p, q, r):
                    bad.append((fk, t))
            if seg_hits_rect(p, q, legend_rect):
                bad.append((fk, "legend"))
    print("edge segments crossing a box:", sorted(set(bad)) or "none")
    ok &= not bad
    print("RESULT:", "ALL CHECKS PASSED" if ok else "CHECKS FAILED")
    return ok


def main():
    from_tsv = "--from-tsv" in sys.argv
    live = None
    if not from_tsv:
        query_live()
        live = live_counts()
    elif not TSV.exists():
        sys.exit(f"{TSV} not found; run without --from-tsv first")
    cols, cons, ccols = parse_tsv()
    box, paths, legend = build(cols, cons, ccols)
    sys.exit(0 if validate(cols, cons, ccols, box, paths, legend, live) else 1)


if __name__ == "__main__":
    main()
