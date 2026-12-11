"""Draw the TrueKm logical ERD (crow's-foot notation) -> erd.png.

Graphviz (dot) and mermaid-cli are not installed here, so the crow's-foot
symbols are drawn by hand with matplotlib.
Run:  python3 -I docs/design/erd.py        (from the repo root)
The script also checks that its tables and columns equal data_dictionary.md.
"""
import os
import re
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

HERE = os.path.dirname(os.path.abspath(__file__))

# table -> (x centre, y top, [(column, key)])   key: PK, FK, "" (PK,FK not used)
T = {
    "MAKE": (2.5, 27, [("make_id", "PK"), ("make_name", "")]),
    "MODEL": (2.5, 22, [("model_id", "PK"), ("make_id", "FK"), ("model_name", "")]),
    "FUEL_TYPE": (2.5, 15.5, [("fuel_type_code", "PK"), ("fuel_type_name", "")]),
    "TEST_TYPE": (2.5, 11, [("test_type_code", "PK"), ("test_type_name", "")]),
    "TEST_OUTCOME": (2.5, 7, [("test_outcome_code", "PK"), ("outcome_name", "")]),
    "AUDIT_LOG": (22, 3.3, [("audit_id", "PK"), ("user_id", "FK"), ("action_date", ""),
                           ("table_name", ""), ("operation", ""), ("result", ""),
                           ("record_key", ""), ("detail", "")]),
    "VEHICLE": (13, 27, [("vehicle_id", "PK"), ("model_id", "FK"), ("fuel_type_code", "FK"),
                         ("colour", ""), ("cylinder_capacity", ""), ("first_use_date", "")]),
    "INSPECTION": (13, 19, [("inspection_id", "PK"), ("vehicle_id", "FK"), ("test_type_code", "FK"),
                            ("test_outcome_code", "FK"), ("test_date", ""), ("test_class_id", ""),
                            ("odometer_reading", ""), ("postcode_area", ""), ("status", ""),
                            ("recorded_by_user_id", "FK"), ("created_at", "")]),
    "APP_USER": (22, 9.9, [("user_id", "PK"), ("username", ""), ("role", ""), ("is_active", "")]),
    "ODOMETER_ALERT": (22, 19, [("alert_id", "PK"), ("flagged_inspection_id", "FK"),
                                ("previous_inspection_id", "FK"), ("status", ""),
                                ("reviewed_by_user_id", "FK"), ("reviewed_at", ""),
                                ("corrected_inspection_id", "FK"), ("created_at", "")]),
    "FAILURE_ITEM": (13, 7.8, [("failure_item_id", "PK"), ("inspection_id", "FK"), ("rfr_id", "FK"),
                               ("location_id", "FK"), ("rfr_type_code", ""), ("is_dangerous", "")]),
    "RFR_LOCATION": (13, 0.5, [("location_id", "PK"), ("lateral", ""), ("longitudinal", ""),
                              ("vertical", "")]),
    "REJECTION_REASON": (31, 10, [("rfr_id", "PK"), ("test_item_id", "FK"), ("deficiency_category", ""),
                                   ("rfr_desc", ""), ("inspection_manual_desc", ""),
                                   ("advisory_text", ""), ("is_minor_item", ""),
                                   ("has_location_marker", "")]),
    "TEST_ITEM": (31, 22, [("test_item_id", "PK"), ("parent_test_item_id", "FK"),
                           ("item_name", ""), ("section_id", "")]),
}
W, ROW, HEAD = 5.6, 0.62, 0.8


def box(t):
    x, top, cols = T[t]
    h = HEAD + ROW * len(cols)
    return x - W / 2, top - h, W, h  # left, bottom, w, h


# relationships: (parent, parent_end, child, child_end, label, route)
# ends: "1" exactly one, "01" zero or one, "0N" zero or many
# route: (parent_side, child_side, parent_offset, child_offset)  offsets in 0..1 along the side
R = [
    ("MAKE", "1", "MODEL", "0N", "has", ("b", "t", .5, .5)),
    ("MODEL", "1", "VEHICLE", "0N", "has", ("r", "l", 20.7, 25.27, 6.7)),
    ("FUEL_TYPE", "1", "VEHICLE", "0N", "fuels", ("r", "l", 14.5, 24.65, 7.3)),
    ("VEHICLE", "1", "INSPECTION", "0N", "is tested in", ("b", "t", .5, .5)),
    ("TEST_TYPE", "1", "INSPECTION", "0N", "classifies", ("r", "l", 10.0, 16.65, 8.0)),
    ("TEST_OUTCOME", "1", "INSPECTION", "0N", "classifies", ("r", "l", 6.0, 16.03, 8.6)),
    ("APP_USER", "01", "INSPECTION", "0N", "records", ("l", "b", .5, .8)),
    ("APP_USER", "1", "AUDIT_LOG", "0N", "performs", ("b", "t", .85, .85)),
    ("INSPECTION", "1", "FAILURE_ITEM", "0N", "lists", ("b", "t", .25, .25)),
    ("REJECTION_REASON", "1", "FAILURE_ITEM", "0N", "describes", ("l", "r", 5.45, 5.45, 27.0)),
    ("RFR_LOCATION", "1", "FAILURE_ITEM", "0N", "locates", ("t", "b", .5, .5)),
    ("TEST_ITEM", "1", "REJECTION_REASON", "0N", "groups", ("b", "t", .5, .5)),
    ("INSPECTION", "1", "ODOMETER_ALERT", "01", "raises", ("r", "l", 18.0, 17.27, 17.6)),
    ("INSPECTION", "1", "ODOMETER_ALERT", "0N", "baseline of", ("r", "l", 17.0, 16.65, 17.6)),
    ("INSPECTION", "01", "ODOMETER_ALERT", "0N", "corrected by", ("r", "l", 15.5, 14.17, 17.6)),
    ("APP_USER", "01", "ODOMETER_ALERT", "0N", "reviews", ("t", "b", .5, .5)),
]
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
        for i, (c, k) in enumerate(cols):
            y = b + h - HEAD - ROW * (i + 0.5)
            ax.text(l + 0.15, y, k, ha="left", va="center", fontsize=11, fontweight="bold",
                    color="#a33", zorder=6, family="monospace")
            ax.text(l + 0.95, y, c, ha="left", va="center", fontsize=12, zorder=6,
                    family="monospace", fontweight="bold" if k == "PK" else "normal")

    for p, pe, c, ce, label, route in R:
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
        ax.text(lx, ly, label, ha=ha, va=va, fontsize=10, style="italic",
                color="#245", zorder=7, bbox=dict(fc="white", ec="none", pad=0.6, alpha=.9))

    # self relationship TEST_ITEM (parent_test_item_id -> test_item_id)
    l, b, w, h = box("TEST_ITEM")
    sx, sy = l + w, b + h * 0.3
    ex, ey = l + w, b + h * 0.7
    ax.plot([sx, sx + 1.6, sx + 1.6, ex], [sy, sy, ey, ey], color="#222", lw=1.4, zorder=1)
    symbol(ax, (sx, sy), (1, 0), "0N")
    symbol(ax, (ex, ey), (1, 0), "01")
    ax.text(sx + 1.75, (sy + ey) / 2, "is parent of", rotation=90, ha="left", va="center",
            fontsize=10, style="italic", color="#245")

    ax.text(-0.8, 28.6, "TrueKm logical ERD (crow's-foot notation)", fontsize=20, fontweight="bold", va="top")
    ax.text(-0.8, 27.8, "Parent end:  ||  exactly one    o|  zero or one.   Child end:  o<  zero or many    o|  zero or one.\n"
            "PK primary key, FK foreign key. Logical level: no data types. Columns and rules: data_dictionary.md",
            fontsize=12, va="top")
    out = os.path.join(HERE, "erd.png")
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    print("wrote", out)


def check_dictionary():
    """The ERD tables/columns/keys must equal data_dictionary.md."""
    text = open(os.path.join(HERE, "data_dictionary.md"), encoding="utf-8").read()
    doc = {}
    for m in re.finditer(r"^## (\w+) —.*?\n\|.*\n\|.*\n((?:\|.*\n?)+)", text, re.M):
        rows = [r.split("|") for r in m.group(2).strip().splitlines()]
        doc[m.group(1)] = [(r[1].strip(), "PK" if r[3].strip().startswith("PK") else
                            "FK" if r[3].strip().startswith("FK") else "") for r in rows]
    erd = {t: v[2] for t, v in T.items()}
    ok = True
    for t in sorted(set(doc) | set(erd)):
        if doc.get(t) != erd.get(t):
            ok = False
            print("MISMATCH", t, doc.get(t), erd.get(t))
    print("dictionary == ERD:", ok, f"({len(erd)} tables)")
    return ok


if __name__ == "__main__":
    if not check_dictionary():
        sys.exit(1)
    main()
