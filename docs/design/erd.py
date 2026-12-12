# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
"""Draw the TrueKm final (Phase IV) ERD in crow's-foot notation -> erd.png.

Graphviz (dot) and mermaid-cli are not installed here, so the crow's-foot
symbols are drawn by hand with matplotlib.
Run:  python3 -I docs/design/erd.py        (from the repo root)
Tables, columns, types and PK/FK/UQ/CK markers are read from the Phase IV section of data_dictionary.md;
the script also checks that every relationship matches the foreign-key decision table there.
"""
import os
import re
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

HERE = os.path.dirname(os.path.abspath(__file__))

# Table positions: table -> (x centre, y top). Columns, types and PK/FK/UQ/CK markers are READ from the
# Phase IV section of data_dictionary.md (which mirrors the created Oracle tables), so the picture cannot drift.
POS = {
    "MAKE": (2.5, 27), "MODEL": (2.5, 22), "FUEL_TYPE": (2.5, 15.5), "TEST_TYPE": (2.5, 11),
    "TEST_OUTCOME": (2.5, 7), "AUDIT_LOG": (22, 3.3), "VEHICLE": (13, 27), "INSPECTION": (13, 19),
    "APP_USER": (22, 9.9), "ODOMETER_ALERT": (22, 19), "FAILURE_ITEM": (13, 7.8),
    "RFR_LOCATION": (13, 0.5), "REJECTION_REASON": (31, 10), "TEST_ITEM": (31, 22),
}
T = {}      # table -> (x, top, [(column, marker string, data type)])
FKRULE = {}  # fk name -> delete rule label


def load_dictionary():
    text = open(os.path.join(HERE, "data_dictionary.md"), encoding="utf-8").read()
    text = text[text.index("# Phase IV"):]
    for m in re.finditer(r"^### (\w+) \u2014.*?\n(?:.*\n)*?\|---.*\n((?:\|.*\n?)+)", text, re.M):
        cols = []
        for r in m.group(2).strip().splitlines():
            c = [x.strip() for x in r.strip().strip("|").split("|")]
            mk = [k for k in ("PK", "FK", "UQ", "CK") if re.search(r"\b%s\b" % k, c[3])]
            cols.append((c[0], ",".join(mk), c[1]))
        T[m.group(1)] = (POS[m.group(1)][0], POS[m.group(1)][1], cols)
    fk = text[text.index("## Foreign-key decision table"):]
    for r in re.findall(r"^\| (fk_\w+) \| \w+ \| \w+ \| ([A-Z ]+?) \|", fk, re.M):
        pass
    for r in re.findall(r"^\| (fk_\w+) \| \w+ \| \w+ \| (ON DELETE CASCADE|ON DELETE SET NULL|NO ACTION) \|", fk, re.M):
        FKRULE[r[0]] = r[1]


load_dictionary()
W, ROW, HEAD = 6.6, 0.62, 0.8


def wrap(name):
    """Break a long fk name at the underscore nearest its middle so labels fit the gaps."""
    if len(name) <= 22:
        return name
    cuts = [i for i, ch in enumerate(name) if ch == "_"]
    i = min(cuts, key=lambda k: abs(k - len(name) / 2))
    return name[:i + 1] + "\n" + name[i + 1:]


def box(t):
    x, top, cols = T[t]
    h = HEAD + ROW * len(cols)
    return x - W / 2, top - h, W, h  # left, bottom, w, h


# relationships: (parent, parent_end, child, child_end, label, route)
# ends: "1" exactly one, "01" zero or one, "0N" zero or many
# route: (parent_side, child_side, parent_offset, child_offset)  offsets in 0..1 along the side
R = [
    ("MAKE", "1", "MODEL", "0N", "fk_model_make", ("b", "t", .5, .5)),
    ("MODEL", "1", "VEHICLE", "0N", "fk_vehicle_model", ("r", "l", 20.7, 25.27, 6.7)),
    ("FUEL_TYPE", "1", "VEHICLE", "0N", "fk_vehicle_fuel_type", ("r", "l", 14.5, 24.65, 7.3)),
    ("VEHICLE", "1", "INSPECTION", "0N", "fk_inspection_vehicle", ("b", "t", .5, .5)),
    ("TEST_TYPE", "1", "INSPECTION", "0N", "fk_inspection_test_type", ("r", "l", 10.0, 16.65, 8.0)),
    ("TEST_OUTCOME", "1", "INSPECTION", "0N", "fk_inspection_test_outcome", ("r", "l", 6.0, 16.03, 8.6)),
    ("APP_USER", "01", "INSPECTION", "0N", "fk_inspection_app_user", ("l", "b", .5, .8)),
    ("APP_USER", "1", "AUDIT_LOG", "0N", "fk_audit_log_app_user", ("b", "t", .85, .85)),
    ("INSPECTION", "1", "FAILURE_ITEM", "0N", "fk_failure_item_inspection", ("b", "t", .25, .25)),
    ("REJECTION_REASON", "1", "FAILURE_ITEM", "0N", "fk_failure_item_rejection_reason", ("l", "r", 5.45, 5.45, 27.0)),
    ("RFR_LOCATION", "1", "FAILURE_ITEM", "0N", "fk_failure_item_rfr_location", ("t", "b", .5, .5)),
    ("TEST_ITEM", "1", "REJECTION_REASON", "0N", "fk_rejection_reason_test_item", ("b", "t", .5, .5)),
    ("INSPECTION", "1", "ODOMETER_ALERT", "01", "fk_odometer_alert_inspection_flagged", ("r", "l", 18.0, 17.27, 17.6)),
    ("INSPECTION", "1", "ODOMETER_ALERT", "0N", "fk_odometer_alert_inspection_previous", ("r", "l", 17.0, 16.65, 17.6)),
    ("INSPECTION", "01", "ODOMETER_ALERT", "0N", "fk_odometer_alert_inspection_corrected", ("r", "l", 15.5, 14.17, 17.6)),
    ("APP_USER", "01", "ODOMETER_ALERT", "0N", "fk_odometer_alert_app_user", ("t", "b", .5, .5)),
]
SELF_FK = "fk_test_item_test_item"
SELF_FK2 = "fk_test_item_test_item_section"
LABELS = {  # label positions are set automatically at the path midpoint
}


def anchor(t, side, off):
    l, b, w, h = box(t)
    if side in "lr":
        y = off if off > 1 else b + h * (1 - off)  # >1 means absolute y
        return ((l if side == "l" else l + w), y), ((-1, 0) if side == "l" else (1, 0))
    if side == "t":
        return (l + w * off, b + h), (0, 1)
    return (l + w * off, b), (0, -1)


def symbol(ax, p, d, kind):
    """Draw a crow's-foot end symbol at box-edge point p; d points away from the box."""
    px, py = p
    dx, dy = d
    nx, ny = -dy, dx  # perpendicular
    f = lambda a, s=0: (px + dx * a + nx * s, py + dy * a + ny * s)

    def seg(a1, s1, a2, s2):
        (x1, y1), (x2, y2) = f(a1, s1), f(a2, s2)
        ax.plot([x1, x2], [y1, y2], color="#222", lw=1.6, solid_capstyle="butt", zorder=4)

    def circ(a):
        cx, cy = f(a)
        ax.add_patch(Circle((cx, cy), 0.17, fc="white", ec="#222", lw=1.5, zorder=5))

    if kind == "1":      # exactly one: two bars
        seg(.45, -.28, .45, .28)
        seg(.75, -.28, .75, .28)
    elif kind == "01":   # zero or one: bar + circle
        seg(.45, -.28, .45, .28)
        circ(.85)
    else:                # zero or many: crow's foot + circle
        seg(0, -.32, .6, 0)
        seg(0, .32, .6, 0)
        seg(0, 0, .6, 0)
        circ(.95)


def main():
    fig, ax = plt.subplots(figsize=(34, 25), dpi=100)
    ax.set_xlim(-1, 36)
    ax.set_ylim(-4, 29)
    ax.set_aspect("equal")
    ax.axis("off")

    for t, (x, top, cols) in T.items():
        l, b, w, h = box(t)
        ax.add_patch(Rectangle((l, b), w, h, fc="white", ec="#222", lw=1.6, zorder=2))
        ax.add_patch(Rectangle((l, b + h - HEAD), w, HEAD, fc="#dbe7f5", ec="#222", lw=1.6, zorder=3))
        ax.text(x, b + h - HEAD / 2, t, ha="center", va="center", fontsize=15,
                fontweight="bold", zorder=6)
        for i, (c, k, ty) in enumerate(cols):
            y = b + h - HEAD - ROW * (i + 0.5)
            ax.text(l + 0.15, y, k, ha="left", va="center", fontsize=8.5, fontweight="bold",
                    color="#a33", zorder=6, family="monospace")
            ax.text(l + 1.25, y, c, ha="left", va="center", fontsize=10.5, zorder=6,
                    family="monospace", fontweight="bold" if "PK" in k else "normal")
            ax.text(l + w - 0.12, y, ty, ha="right", va="center", fontsize=8, zorder=6,
                    family="monospace", color="#555")

    for p, pe, c, ce, fkn, route in R:
        label = wrap(fkn) + "\n[" + FKRULE[fkn] + "]"
        ps, cs, po, co = route[:4]
        chan = route[4] if len(route) > 4 else None
        a, da = anchor(p, ps, po)
        z, dz = anchor(c, cs, co)
        a2 = (a[0] + da[0] * 1.2, a[1] + da[1] * 1.2)
        z2 = (z[0] + dz[0] * 1.2, z[1] + dz[1] * 1.2)
        # elbow path: out, across, in
        if da[0] != 0 and dz[0] != 0:      # side -> side
            mx = chan if chan is not None else (a2[0] + z2[0]) / 2
            if chan is not None:
                a2, z2 = (mx, a[1]), (mx, z[1])
            pts = [a, (mx, a[1]), (mx, z[1]), z]
        elif da[1] != 0 and dz[1] != 0:    # top/bottom -> top/bottom
            my = (a2[1] + z2[1]) / 2
            pts = [a, a2, (a2[0], my), (z2[0], my), z2, z]
        else:                               # mixed
            if da[0] != 0:
                pts = [a, (z[0], a[1]), z] if False else [a, a2, (a2[0], z2[1]), z2, z]
            else:
                pts = [a, a2, (z2[0], a2[1]), z2, z]
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color="#222", lw=1.4, zorder=1)
        symbol(ax, a, da, pe)
        symbol(ax, z, dz, ce)
        # label: INSPECTION->ALERT links on the free part of the first stub; others on the longest segment
        if p == "INSPECTION" and c == "ODOMETER_ALERT":
            lx = (pts[0][0] + 0.75 + pts[1][0]) / 2
            ly = pts[0][1] + 0.25
            va = "bottom"
        else:
            best = max(range(len(pts) - 1), key=lambda i: abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1]))
            lx = (pts[best][0] + pts[best + 1][0]) / 2
            ly = (pts[best][1] + pts[best + 1][1]) / 2
            vertical = pts[best][0] == pts[best + 1][0]
            va = "center" if vertical else "bottom"
            ly += 0 if vertical else 0.25
        ha = "center"
        if va == "center":          # vertical line: label beside the line, clear of the symbols
            lx += 0.2
            ha = "left"
        ax.text(lx, ly, label, ha=ha, va=va, fontsize=7.5, style="italic",
                color="#245", zorder=7, bbox=dict(fc="white", ec="none", pad=0.6, alpha=.9))

    # self relationship TEST_ITEM (parent_test_item_id -> test_item_id)
    l, b, w, h = box("TEST_ITEM")
    sx, sy = l + w, b + h * 0.3
    ex, ey = l + w, b + h * 0.7
    ax.plot([sx, sx + 1.6, sx + 1.6, ex], [sy, sy, ey, ey], color="#222", lw=1.4, zorder=1)
    symbol(ax, (sx, sy), (1, 0), "0N")
    symbol(ax, (ex, ey), (1, 0), "01")
    ax.text(sx + 1.75, (sy + ey) / 2, wrap(SELF_FK) + "\n[" + FKRULE[SELF_FK] + "]", rotation=90, ha="left",
            va="center", fontsize=7.5, style="italic", color="#245")

    # second self relationship: section_id -> test_item_id (loop on the left side)
    lx0 = l
    s2, e2 = b + h * 0.15, b + h * 0.55
    ax.plot([lx0, lx0 - 1.6, lx0 - 1.6, lx0], [s2, s2, e2, e2], color="#222", lw=1.4, zorder=1)
    symbol(ax, (lx0, s2), (-1, 0), "0N")
    symbol(ax, (lx0, e2), (-1, 0), "1")
    ax.text(lx0 - 1.75, (s2 + e2) / 2, wrap(SELF_FK2) + "\n[" + FKRULE[SELF_FK2] + "]", rotation=90,
            ha="right", va="center", fontsize=7.5, style="italic", color="#245")

    ax.text(-0.8, 28.6, "TrueKm final ERD - Oracle tables (crow's-foot notation)", fontsize=20, fontweight="bold", va="top")
    ax.text(-0.8, 27.8, "Parent end:  ||  exactly one (mandatory)   o|  zero or one (optional).   Child end:  o<  zero or many   o|  zero or one.  "
            "Line label = foreign key name and ON DELETE rule (NO ACTION = Oracle default).\n"
            "Markers: PK primary key, FK foreign key, UQ unique, CK check. NOT NULL, DEFAULT and the CHECK rules: data_dictionary.md",
            fontsize=12, va="top")
    out = os.path.join(HERE, "erd.png")
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    print("wrote", out)


def check_dictionary():
    """ERD relationships must equal the foreign-key decision table; tables must be the 14 dictionary tables."""
    ok = True
    used = {r[4] for r in R} | {SELF_FK, SELF_FK2}
    if used != set(FKRULE):
        ok = False
        print("MISMATCH foreign keys", sorted(used ^ set(FKRULE)))
    if set(T) != set(POS):
        ok = False
        print("MISMATCH tables", sorted(set(T) ^ set(POS)))
    for p, pe, c, ce, fkn, _ in R:  # an FK column marked FK must exist in the child
        if not any("FK" in k for _, k, _ in T[c][2]):
            ok = False
    print("dictionary == ERD:", ok, f"({len(T)} tables, {len(used)} foreign keys)")
    return ok


if __name__ == "__main__":
    if not check_dictionary():
        sys.exit(1)
    main()
