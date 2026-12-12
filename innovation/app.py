# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: TrueKm web application (Streamlit): dashboard, vehicle lookup, inspections, alert review, audit log, insights.
# Top navigation with a role switcher; panels refresh independently with st.fragment. All database access is in db.py
# (pooled connections, cached reads, bind variables only); visual building blocks are in ui.py.
import datetime as dt
import os
import time
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import db
import ui
from ui import AMBER, BODY, FAINT, INK, NAVY, NAVY_SOFT, RED, SLATE, TEAL, TEAL_SOFT, UNIT, WHITE
from ui import esc, fmt_date, fmt_int, md, miles, status

T0 = time.perf_counter()
HERE = Path(__file__).resolve().parent
BRAND = HERE.parent / "assets" / "brand"
EXAMPLE_VID = "543620007"
# Screenshot runs only: roll back every write after it is shown, so the demo data does not change. Never set in normal use.
ROLLBACK_WRITES = os.environ.get("TKM_ROLLBACK_WRITES") == "1"

st.set_page_config(page_title="TrueKm", page_icon=str(BRAND / "favicon.png"), layout="wide",
                   initial_sidebar_state="collapsed")
md(ui.CSS)


def show_error(err, title=None):
    """A clear message instead of a stack trace. ORA-20xxx text is the database's business rule."""
    if isinstance(err, db.FriendlyDbError):
        rule = err.code is not None and 20000 <= err.code <= 20999
        title = title or ("Business rule" if rule else "Database error")
        meta = f"ORA-{err.code}" if err.code else ""
        msg = err.message
    else:
        title, meta, msg = title or "Something went wrong", "", "Unexpected error in the application. Please try again."
    md(f'<div class="tk-msg"><div class="bar" style="background:{RED}"></div><div><div class="t">{esc(title)}</div>'
       f'<div class="d">{esc(msg)}</div>{f"<div class=meta>{meta}</div>" if meta else ""}</div></div>')


def message(kind, title, text, meta=""):
    color = {"teal": TEAL, "amber": AMBER, "red": RED, "slate": SLATE}[kind]
    md(f'<div class="tk-msg"><div class="bar" style="background:{color}"></div><div><div class="t">{title}</div>'
       f'<div class="d">{text}</div>{f"<div class=meta>{meta}</div>" if meta else ""}</div></div>')


def subbar(title, fetched_at=None, controls=None, on_refresh=None):
    """Sub-bar under the top bar: page title, filters, 'Last update: N min ago' and a refresh button."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="tk_sub"):
        md(f'<span class="tk-title">{esc(title)}</span>', "content")
        if controls:
            controls()
        ui.spacer()
        if fetched_at is not None:
            md(f'<span class="tk-upd"><span class="dot teal"></span>Last update: {ui.ago(fetched_at)}</span>', "content")
        if on_refresh:
            st.button("", icon=":material/refresh:", key="tk_refresh", help="Refresh", type="tertiary", on_click=on_refresh)


def csv_menu(df, name, refresh=None):
    def menu():
        if refresh is not None:
            st.button("Refresh", icon=":material/refresh:", key=f"mr_{name}", on_click=refresh, type="tertiary")
        st.download_button("Download CSV", df.to_csv(index=False).encode(), file_name=f"truekm_{name}.csv",
                           mime="text/csv", icon=":material/download:", key=f"dl_{name}", type="tertiary",
                           on_click="ignore")
    return menu


def vehicle_link(dft_id):
    return f'<a href="/vehicle?vid={int(dft_id)}" target="_self">{int(dft_id)}</a>'


def clear_dashboard():
    for fn in (db.dashboard_summary, db.alerts_page, db.recent_audit, db.header_status):
        fn.clear()


# ================================================================ Dashboard
def period_windows(monthly, choice):
    """(selected months, comparison months or None, label) from the 24 most recent months of data."""
    last12, prev12 = monthly.tail(12), monthly.head(len(monthly) - 12)
    if choice == "prev":
        return prev12, None, "previous 12 months"
    if choice == "all":
        return monthly, None, "last 24 months"
    return last12, prev12, "last 12 months"


def page_dashboard():
    try:
        s = db.dashboard_summary()
    except db.FriendlyDbError as e:
        subbar("Dashboard")
        show_error(e, "Cannot reach the TrueKm database")
        return
    m = s["monthly"]
    rng = {"last": m.tail(12), "prev": m.head(len(m) - 12), "all": m}
    names = {"last": "Last 12 months", "prev": "Previous 12 months", "all": "Last 24 months"}

    def period_label(k):
        w = rng[k]
        return f"{names[k]} ({w['month'].iloc[0]:%b %Y} – {w['month'].iloc[-1]:%b %Y})"

    subbar("Dashboard", s["fetched_at"], on_refresh=clear_dashboard,
           controls=lambda: st.selectbox("Period", list(names), key="f_period", format_func=period_label, width=330))
    w, cw, wlabel = period_windows(m, st.session_state.get("f_period", "last"))

    # ---- overview metrics (all from the one summary query)
    insp = int(w["inspections"].sum())
    newv = int(w["new_vehicles"].sum())
    cum_v = m["new_vehicles"].cumsum().loc[: w.index[-1]]
    flagged_w = int(w["flagged"].sum())
    alerts_total = s["open_alerts"] + s["closed_alerts"] + s["confirmed_fraud"]
    decided = s["closed_alerts"] + s["confirmed_fraud"]
    da = s["daily_audit"]
    mlabels = [f"{x:%b %Y}" for x in w["month"]]
    dlabels = [f"{x:%a %d %b}" for x in da["day"]]
    with ui.panel("overview", "Registry overview", menu=csv_menu(m, "monthly")):
        ui.metric_row([
            ui.metric("Inspections", fmt_int(insp), f"{wlabel} · {s['inspections']:,} in total",
                      ui.bar_strip(w["inspections"], NAVY_SOFT, NAVY, labels=mlabels),
                      ui.delta(insp, int(cw["inspections"].sum())) if cw is not None and len(cw) else ""),
            ui.metric("Vehicles", fmt_int(s["vehicles"]), f"+{newv:,} first tested in the {wlabel}",
                      ui.sparkline(cum_v, NAVY)),
            ui.metric("Open alerts", fmt_int(s["open_alerts"]), f"{flagged_w} flagged readings in the {wlabel}",
                      ui.bar_strip(w["flagged"], "#E5C9A8", AMBER, labels=mlabels)),
            ui.metric("Confirmed fraud", fmt_int(s["confirmed_fraud"]), f"{decided} of {alerts_total} alerts decided",
                      '<div class="stack">' + ui.stack_bar([(s["confirmed_fraud"], RED, "Confirmed fraud"),
                                                            (s["closed_alerts"], SLATE, "Closed"),
                                                            (s["open_alerts"], AMBER, "Open")]) + "</div>"),
            ui.metric("Denied today", fmt_int(s["denied_today"]), f"of {s['attempts_today']:,} change attempts today",
                      ui.bar_strip(da["denied"], "#E8B4B4", RED, labels=dlabels)),
        ])

    left, right = st.columns([1.12, 1], gap="small")
    with left:
        inspections_chart(w, cw, wlabel)
        a, b = st.columns(2, gap="small")
        with a:
            outcomes_panel(s["outcomes"], w)
        with b:
            activity_panel()
    with right:
        alerts_panel(s)


@st.fragment
@ui.timed("fragment chart")
def inspections_chart(w, cw, wlabel):
    def tools():
        st.segmented_control("Chart type", ["line", "bar"], default="line", key="ct_insp", label_visibility="collapsed",
                             format_func=lambda x: {"line": ":material/show_chart:", "bar": ":material/bar_chart:"}[x])
    with ui.panel("chart", "Inspections per month", tools=tools, menu=csv_menu(w, "inspections_per_month")):
        kind = st.session_state.get("ct_insp") or "line"
        compare = cw is not None and len(cw) == len(w) and st.session_state.get("cmp_prev", True)
        x = [f"{d:%b %Y}" for d in w["month"]]
        fig = go.Figure()
        series = [("Inspections", w["inspections"].tolist(), NAVY, [f"{d:%b %Y}" for d in w["month"]])]
        if compare:
            series.append(("Previous period", cw["inspections"].tolist(), FAINT, [f"{d:%b %Y}" for d in cw["month"]]))
        for name, y, color, real in series:
            hov = "%{customdata}<br>" + name + ": <b>%{y:,}</b><extra></extra>"
            if kind == "bar":
                fig.add_trace(go.Bar(x=x, y=y, name=name, marker=dict(color=color, cornerradius=3),
                                     customdata=real, hovertemplate=hov))
            else:
                fig.add_trace(go.Scatter(x=x, y=y, name=name, mode="lines+markers", customdata=real, hovertemplate=hov,
                                         line=dict(color=color, width=2, dash="dot" if name != "Inspections" else None),
                                         marker=dict(size=6, color=color, line=dict(color=WHITE, width=1.5))))
        ui.plot_style(fig, 300, legend=True).update_layout(barmode="group", bargap=.35, bargroupgap=.12,
                                                         hovermode="x unified")
        fig.update_xaxes(type="category", tickangle=0, nticks=12)
        fig.update_yaxes(rangemode="tozero")
        st.plotly_chart(fig, config=ui.PLOT_CFG, key="dash_chart")
        if cw is not None and len(cw) == len(w):
            st.toggle("Vs. previous period", value=True, key="cmp_prev")


def outcomes_panel(outcomes, w):
    years = {str(y) for y in w["month"].dt.year.unique()}
    o = outcomes[outcomes["year"].isin(years)].groupby(["code", "name"], as_index=False)["tests"].sum()
    o = o.sort_values("tests", ascending=False)
    colors = {"P": TEAL, "PRS": TEAL_SOFT, "F": AMBER, "ABR": SLATE}
    total = int(o["tests"].sum()) or 1
    with ui.panel("outcomes", "Test outcomes", menu=csv_menu(o, "test_outcomes")):
        rows = "".join(f'<div class="row"><span><i class="tk-sq" style="background:{colors.get(r.code, SLATE)}"></i>'
                       f'{esc(r.name)}</span><span class="n">{int(r.tests):,}</span>'
                       f'<span class="p">{r.tests / total * 100:.1f}%</span></div>' for r in o.itertuples())
        md(ui.stack_bar([(int(r.tests), colors.get(r.code, SLATE), r.name) for r in o.itertuples()], thick=True)
           + f'<div class="tk-list">{rows}</div>')


@st.fragment
@ui.timed("fragment activity")
def activity_panel():
    try:
        a = db.recent_audit(6)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    with ui.panel("activity", "Recent activity", menu=csv_menu(a, "recent_activity", db.recent_audit.clear)):
        if a.empty:
            ui.empty("No activity yet")
            return
        rows = []
        for r in a.itertuples():
            kind = "red" if r.result == "DENIED" else "teal"
            what = f"{ui.OPERATION.get(r.operation, r.operation)} · {str(r.table_name).lower().replace('_', ' ')}"
            why = f" · {ui.LABEL.get(r.reason, r.reason).lower()}" if isinstance(r.reason, str) else ""
            rows.append(f'<div class="row"><span class="dot {kind}"></span><div><div class="a">{esc(what)}</div>'
                        f'<div class="b">{esc(r.username)} · {ui.LABEL[r.result]}{esc(why)}</div></div>'
                        f'<div class="r">#{int(r.audit_id)}<br>{fmt_date(r.action_date, "%d %b %H:%M")}</div></div>')
        md(f'<div class="tk-act">{"".join(rows)}</div>')


def alerts_panel(s):
    with ui.panel("alerts", "Odometer alerts"):
        total = s["open_alerts"] + s["closed_alerts"] + s["confirmed_fraud"]
        share = (lambda n: f"{n / total * 100:.0f}%" if total else "0%")
        cells = [ui.metric("Open", fmt_int(s["open_alerts"]), f"{share(s['open_alerts'])} · awaiting review"),
                 ui.metric("Closed", fmt_int(s["closed_alerts"]), f"{share(s['closed_alerts'])} · data-entry error"),
                 ui.metric("Confirmed fraud", fmt_int(s["confirmed_fraud"]), f"{share(s['confirmed_fraud'])} · rolled back")]
        ui.metric_row(cells)
        md(ui.stack_bar([(s["open_alerts"], AMBER, "Open"), (s["closed_alerts"], SLATE, "Closed"),
                         (s["confirmed_fraud"], RED, "Confirmed fraud")], thick=True)
           + f'<div class="tk-legend" style="margin-top:8px"><span><i class="sq" style="background:{AMBER}"></i>Open</span>'
             f'<span><i class="sq" style="background:{SLATE}"></i>Closed</span>'
             f'<span><i class="sq" style="background:{RED}"></i>Confirmed fraud</span></div>')
        recent_alerts_table()


@st.fragment
@ui.timed("fragment alerts table")
def recent_alerts_table():
    md('<div class="tk-pt" style="margin-top:6px">Recent alerts</div>')
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        tab = ui.segmented("dash_alerts", ["All", "Open", "Closed", "Fraud"], "All")
        ui.spacer()
        q = ui.search("dash_alerts", "Search vehicle or make")
    page, size = ui.pager("dash_alerts", (tab, q))
    try:
        df, total = db.alerts_page(db.ALERT_STATUS.get(tab), q, page, size)
        if df.empty and total == 0 and page > 1:
            page = 1
            df, total = db.alerts_page(db.ALERT_STATUS.get(tab), q, 1, size)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if df.empty:
        ui.empty("No alerts match", '<div>Try another filter or search.</div>')
    else:
        out = pd.DataFrame({
            "Vehicle": [f'{vehicle_link(r.dft_vehicle_id)}<span class="s2">{esc(ui.make(r.make_name))} '
                        f'{esc(ui.make(r.model_name))}</span>' for r in df.itertuples()],
            "Flagged on": df["flagged_date"].map(fmt_date),
            f"#Previous ({UNIT})": df["prev_reading"].map(lambda x: miles(x, False)),
            f"#New ({UNIT})": df["flagged_reading"].map(lambda x: miles(x, False)),
            f"#Drop ({UNIT})": df["drop_mi"].map(lambda x: f"<span class='neg'>−{int(x):,}</span>"),
            "Status": df["status"].map(status),
        })
        ui.html_table(out, cell_class={"Flagged on": "nowrap sub"}, dense=True)
    ui.pager_bar("dash_alerts", total, page, size)


# ================================================================ Vehicle lookup
def verdict_of(hist):
    """(kind, headline, explanation) from the alert statuses in the report."""
    alerts = set(hist["alert_status"].dropna())
    fl = hist[hist["inspection_status"] == "FLAGGED"]
    when = ""
    if not fl.empty:
        r = fl.iloc[-1]
        if pd.notna(r["previous_reading"]) and pd.notna(r["odometer_reading"]):
            when = (f" On {fmt_date(r['test_date'])} the odometer read {miles(r['odometer_reading'])}, "
                    f"{int(r['previous_reading'] - r['odometer_reading']):,} {UNIT} lower than the previous valid reading.")
    if "CONFIRMED_FRAUD" in alerts:
        return "red", "Odometer fraud confirmed", \
            "A compliance officer confirmed that this odometer was rolled back." + when + " Do not rely on the displayed mileage."
    if "OPEN" in alerts:
        return "amber", "Rollback suspected — under compliance review", \
            ("A reading lower than an earlier one was recorded." if not when else when.strip()) + \
            " The alert is open and has not been decided yet."
    return "teal", "Mileage verified", "Every recorded reading is at least as high as the one before it. No unresolved rollback signs."


def mileage_chart(hist, height=300):
    d = hist.dropna(subset=["odometer_reading"]).copy()
    d["test_date"] = pd.to_datetime(d["test_date"])
    d["drop"] = d["previous_reading"] - d["odometer_reading"]
    d["hover"] = [
        f"<b>{fmt_date(r.test_date)}</b><br>Inspection {int(r.inspection_id)} · {esc(r.test_type_name)}<br>"
        f"Reading {miles(r.odometer_reading)}<br>Status {esc(ui.LABEL.get(r.inspection_status, r.inspection_status))}"
        + (f"<br>Drop −{int(r.drop):,} {UNIT} from {miles(r.previous_reading)}"
           if r.inspection_status == "FLAGGED" and pd.notna(r.drop) else "")
        for r in d.itertuples()]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["test_date"], y=d["odometer_reading"], mode="lines+markers", name="Recorded reading",
                             line=dict(color=NAVY, width=2), marker=dict(size=8, color=NAVY, line=dict(color=WHITE, width=2)),
                             hovertext=d["hover"], hoverinfo="text"))
    fl = d[d["inspection_status"] == "FLAGGED"]
    if not fl.empty:
        fraud = fl["alert_status"].eq("CONFIRMED_FRAUD")
        fig.add_trace(go.Scatter(x=fl["test_date"], y=fl["odometer_reading"], mode="markers", name="Flagged reading",
                                 marker=dict(size=11, color=[RED if f else AMBER for f in fraud], line=dict(color=WHITE, width=2)),
                                 hovertext=fl["hover"], hoverinfo="text"))
        for r, f in zip(fl.itertuples(), fraud):
            if pd.notna(r.drop):
                c = RED if f else AMBER
                fig.add_annotation(x=r.test_date, y=r.odometer_reading, text=f"−{int(r.drop):,} {UNIT}", showarrow=True,
                                   arrowhead=0, arrowwidth=1, arrowcolor=c, ax=-56, ay=-34, xanchor="right",
                                   font=dict(color=c, size=12, family=ui.FONT), bgcolor=WHITE)
    ui.plot_style(fig, height, legend=True)
    fig.update_yaxes(rangemode="tozero")
    return fig


def risk_html(score, level):
    kind = "red" if level == "HIGH" else "amber" if level == "MEDIUM" else "teal"
    color = {"red": RED, "amber": AMBER, "teal": TEAL}[kind]
    pct = max(0, min(100, int(score)))
    return (f'<div class="tk-risk"><div class="num">{pct}<small> / 100</small>'
            f'<span class="lvl" style="color:{color}">{esc(str(level).title())}</span></div>'
            f'<div class="tk-bar"><div class="fill" style="width:{pct}%;background:{color}"></div>'
            f'<div class="tick" style="left:20%"></div><div class="tick" style="left:50%"></div></div>'
            f'<div class="tk-scale"><span style="left:0">0</span><span style="left:20%">20</span><span style="left:50%">50</span>'
            f'<span style="left:100%">100</span></div>'
            f'<div class="tk-muted" style="font-size:12px;margin-top:8px;line-height:1.5">25 points per open alert, 50 per '
            f'confirmed fraud. Medium from 20, high from 50.</div></div>')


def history_table(hist):
    h = hist.copy()
    h["change"] = h["odometer_reading"] - h["previous_reading"]
    out = pd.DataFrame({
        "Date": [fmt_date(x) for x in h["test_date"]],
        "#Inspection": h["inspection_id"].map(lambda x: f"{int(x)}"),
        "Test": h["test_type_name"].map(esc),
        "Outcome": h["outcome_name"].map(esc),
        f"#Reading ({UNIT})": h["odometer_reading"].map(lambda x: miles(x, unit=False)),
        f"#Change ({UNIT})": [("—" if pd.isna(c) else f"<span class='neg'>−{int(-c):,}</span>" if c < 0
                               else f"<span class='pos'>+{int(c):,}</span>") for c in h["change"]],
        "Status": h["inspection_status"].map(status),
        "Alert": [(f"#{int(a)} · " + status(s)) if pd.notna(a) else '<span class="tk-muted">—</span>'
                  for a, s in zip(h["alert_id"], h["alert_status"])],
    })
    ui.html_table(out, cell_class={"Date": "nowrap"})


def page_vehicle():
    if "q_vehicle" not in st.session_state:
        st.session_state["q_vehicle"] = st.query_params.get("vid", "")

    def controls():
        st.text_input("Vehicle ID", key="q_vehicle", placeholder="DfT or TrueKm vehicle ID", label_visibility="collapsed",
                      icon=":material/search:", width=300)
        st.button("Check vehicle", type="primary", key="veh_go")
    subbar("Vehicle lookup", controls=controls)
    vid_text = (st.session_state.get("q_vehicle") or "").strip()
    if not vid_text:
        with ui.panel("veh_empty", "Check a vehicle"):
            md('<div class="tk-muted" style="font-size:13.5px;line-height:1.6;max-width:720px">Enter the vehicle ID from the '
               'MOT certificate or the seller\'s documents. The report shows every recorded odometer reading, any rollback '
               'alert and its review status.</div>')
            if st.button(f"Open example report ({EXAMPLE_VID})", key="veh_example"):
                st.session_state["q_vehicle"] = EXAMPLE_VID
                st.rerun()
        return
    if not vid_text.isdigit() or len(vid_text) > 12:
        message("amber", "Invalid vehicle ID", f"A vehicle ID is a whole number, for example {EXAMPLE_VID}.")
        return
    try:
        rep = db.vehicle_lookup(int(vid_text))
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if rep is None:
        message("slate", f"No vehicle with ID {esc(vid_text)}",
                "Check the number, or use the DfT vehicle ID printed on the MOT certificate.")
        return
    info, hist = rep["info"], rep["history"]
    kind, vtext, vexplain = verdict_of(hist)
    color = {"teal": TEAL, "amber": AMBER, "red": RED}[kind]
    title = ui.make(f"{info['make_name']} {info['model_name']}")
    meta = [f"Vehicle ID {int(info['dft_vehicle_id'])}", f"TrueKm ID {int(info['vehicle_id'])}",
            f"First use {fmt_date(info['first_use_date'])}", esc(str(info["fuel_type_name"] or "—").title())]
    n_flag = int(hist["inspection_status"].eq("FLAGGED").sum())
    n_open = int(hist["alert_status"].eq("OPEN").sum())
    n_fraud = int(hist["alert_status"].eq("CONFIRMED_FRAUD").sum())

    left, right = st.columns([2.3, 1], gap="small")
    with left:
        with ui.panel("veh_report", "Vehicle report", menu=csv_menu(hist, f"vehicle_{int(info['dft_vehicle_id'])}")):
            md(f'<div class="tk-vtitle">{esc(title)}</div><div class="tk-vmeta">{"<span class=sep>·</span>".join(meta)}</div>'
               f'<div class="tk-verdict {kind}"><div class="bar" style="background:{color}"></div><div>'
               f'<div class="t">{esc(vtext)}</div><div class="d">{esc(vexplain)}</div></div></div>')
            ui.metric_row([ui.metric("Inspections", f"{len(hist)}"),
                           ui.metric("Flagged readings", f"{n_flag}"),
                           ui.metric("Open alerts", f"{n_open}"),
                           ui.metric("Confirmed fraud", f"{n_fraud}"),
                           ui.metric("Last valid reading", miles(rep["last"]))], "margin-top:10px")
    with right:
        with ui.panel("veh_risk", "Rollback risk"):
            md(risk_html(rep["score"], rep["level"]))
            last_test = hist["test_date"].max() if not hist.empty else None
            md('<div class="tk-kv" style="--n:2;margin-top:6px;padding-top:12px;border-top:1px solid #F0F1F3">' + "".join(
                f'<div><div class="k">{k}</div><div class="v">{esc(v)}</div></div>' for k, v in
                [("Last inspection", fmt_date(last_test)), ("Readings checked", f"{int(hist['odometer_reading'].notna().sum())}"),
                 ("Open alerts", f"{n_open}"), ("Confirmed fraud", f"{n_fraud}")]) + "</div>")
    with ui.panel("veh_chart", "Odometer readings"):
        st.plotly_chart(mileage_chart(hist), config=ui.PLOT_CFG, key="mileage")
    with ui.panel("veh_hist", "Inspection history"):
        history_table(hist)


# ================================================================ Inspections
def db_today():
    """The database's own date (the change policy uses it); falls back to the local date."""
    try:
        return db.header_status()["today"]
    except db.FriendlyDbError:
        return dt.date.today()


def submit_inspection(vid_in, ttype, outc, tdate, tclass, reading, postcode, who):
    vid_in, postcode = (vid_in or "").strip(), (postcode or "").strip().upper()
    if not vid_in.isdigit():
        return {"kind": "invalid", "msg": f"Vehicle ID must be a whole number, e.g. {EXAMPLE_VID}."}
    if not (postcode.isalpha() and 1 <= len(postcode) <= 2):
        return {"kind": "invalid", "msg": "Postcode area must be one or two letters, e.g. AB."}
    try:
        found = db.vehicle_lookup(int(vid_in))
        if not found:
            return {"kind": "invalid", "msg": f"No vehicle with ID {vid_in}."}
        iid, stat, alert = db.record_inspection(int(found["info"]["vehicle_id"]), ttype, outc, tdate, int(tclass), int(reading), postcode, int(who),
                                                commit=not ROLLBACK_WRITES)
        return {"kind": "ok", "iid": iid, "status": stat, "alert": alert, "reading": int(reading), "vid": vid_in,
                "at": dt.datetime.now()}
    except db.FriendlyDbError as e:
        if e.code in (20101, 20102):
            try:
                aud = db.latest_denial("INSPECTION")
                audit_id = int(aud.iloc[0]["audit_id"]) if not aud.empty else None
            except db.FriendlyDbError:
                audit_id = None
            return {"kind": "denied", "code": e.code, "msg": e.message, "audit_id": audit_id}
        return {"kind": "error", "err": e}


def policy_text(msg):
    """'TrueKm rule: data changes are not allowed on weekdays (...). Try again ...' -> the sentence a user needs."""
    text = msg.split(":", 1)[1].strip() if msg.lower().startswith("truekm rule:") else msg
    return text[:1].upper() + text[1:]


def render_inspection_result(res):
    if res is None:
        ui.empty("No inspection submitted yet",
                 '<div style="max-width:380px;margin:0 auto;line-height:1.5">The result appears here. A reading lower than '
                 'the last valid reading is recorded as Flagged and opens an odometer alert.</div>')
    elif res["kind"] == "invalid":
        message("amber", "Check the form", esc(res["msg"]))
    elif res["kind"] == "error":
        show_error(res["err"])
    elif res["kind"] == "denied":
        aud = f"Audit entry #{res['audit_id']}" if res["audit_id"] else "Logged to the audit trail"
        message("red", "Change blocked by policy", esc(policy_text(res["msg"])) + " Nothing was saved.",
                f"{aud} · ORA-{res['code']}")
    else:
        flagged = res["status"] == "FLAGGED"
        kv = [("Vehicle", res["vid"]), ("Reading", miles(res["reading"]))]
        if flagged and res["alert"]:
            aid, _ast, prev, pdate = res["alert"]
            kv += [("Previous valid reading", miles(prev)), ("Previous reading date", fmt_date(pdate)),
                   ("Drop", f"−{int(prev) - res['reading']:,} {UNIT}"), ("Alert", f"#{int(aid)} · Open")]
        text = ("The reading is lower than the last valid reading, so it was flagged and an odometer alert was opened "
                "for review." if flagged else "The reading is consistent with the vehicle's history.")
        message("amber" if flagged else "teal", f"Inspection #{res['iid']} recorded · {status(res['status'])}", text,
                f"Saved {res['at']:%H:%M:%S}" if not ROLLBACK_WRITES else "")
        md('<div class="tk-kv" style="--n:2;margin-top:14px">' + "".join(
            f'<div><div class="k">{k}</div><div class="v">{esc(v)}</div></div>' for k, v in kv) + "</div>")


def policy_note():
    """The change policy the database applies to this form today."""
    try:
        h = db.header_status()
    except db.FriendlyDbError:
        return
    if h["reason"] is None:
        text = (f'<span class="st teal"><span class="dot teal"></span>Writes allowed</span> on {esc(h["day"])}. '
                "The database blocks changes on weekdays and public holidays.")
    else:
        why = "a weekday" if h["reason"] == "WEEKDAY" else "a public holiday"
        text = (f'<span class="st red"><span class="dot red"></span>Writes blocked</span>: {esc(h["day"])} is {why}. '
                "The database will refuse the inspection and log the attempt.")
    md(f'<div class="tk-foot-note" style="margin-top:6px">{text}</div>')


def page_inspections():
    subbar("Inspections")
    try:
        types, outcomes, users = db.form_options()
    except db.FriendlyDbError as e:
        show_error(e)
        return
    inspectors = users[users["role"] == "INSPECTOR"]
    tnames = dict(zip(types["test_type_code"], types["test_type_name"]))
    onames = dict(zip(outcomes["test_outcome_code"], outcomes["outcome_name"]))
    unames = dict(zip(inspectors["user_id"], inspectors["username"]))
    left, right = st.columns([1.25, 1], gap="small")
    with left:
        with ui.panel("insp_form", "Record inspection"):
            if not unames:
                ui.empty("No active inspector", "Add an active inspector account to record inspections.")
                return
            with st.form("record_form", border=False):
                a, b = st.columns(2, gap="medium")
                vid_in = a.text_input("Vehicle ID", value=EXAMPLE_VID, help="DfT or TrueKm vehicle ID, digits only.")
                today = db_today()
                tdate = b.date_input("Test date", value=today, max_value=today, format="DD/MM/YYYY")
                c, d = st.columns(2, gap="medium")
                tlist, olist = list(tnames), list(onames)
                ttype = c.selectbox("Test type", tlist, index=tlist.index("NT") if "NT" in tlist else 0,
                                    format_func=lambda x: f"{tnames[x]} ({x})")
                outc = d.selectbox("Outcome", olist, index=olist.index("P") if "P" in olist else 0,
                                   format_func=lambda x: f"{onames[x]} ({x})")
                e, f = st.columns(2, gap="medium")
                reading = e.number_input(f"Odometer reading ({UNIT})", min_value=0, max_value=999999, value=5000, step=100,
                                         help="A value below the last valid reading is flagged.")
                tclass = f.number_input("Test class", min_value=1, max_value=99, value=4, step=1,
                                        help="MOT class, e.g. 4 for cars and light vans.")
                g, h = st.columns(2, gap="medium")
                postcode = g.text_input("Postcode area", value="AB", max_chars=2, help="One or two letters, e.g. AB.")
                who = h.selectbox("Recorded by", list(unames), format_func=lambda x: unames[x])
                go_btn = st.form_submit_button("Record inspection", type="primary")
            policy_note()
    with right:
        if go_btn:
            st.session_state["insp_result"] = submit_inspection(vid_in, ttype, outc, tdate, tclass, reading, postcode, who)
        with ui.panel("insp_result", "Result"):
            render_inspection_result(st.session_state.get("insp_result"))
        latest_inspections_panel()


@st.fragment
@ui.timed("fragment latest inspections")
def latest_inspections_panel():
    try:
        li = db.latest_inspections(6)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    with ui.panel("insp_latest", "Latest inspections", menu=csv_menu(li, "latest_inspections", db.latest_inspections.clear)):
        out = pd.DataFrame({
            "#Inspection": li["inspection_id"].map(lambda x: f"{int(x)}"),
            "Date": li["test_date"].map(fmt_date),
            "Vehicle": [f"{vehicle_link(v)}<span class='s2'>{esc(ui.make(mk))}</span>"
                        for v, mk in zip(li["dft_vehicle_id"], li["make_name"])],
            f"#Reading ({UNIT})": li["odometer_reading"].map(lambda x: miles(x, False)),
            "Status": li["status"].map(status),
        })
        ui.html_table(out, cell_class={"Date": "nowrap sub"}, dense=True)


# ================================================================ Alerts (review)
def page_alerts():
    try:
        _t, _o, users = db.form_options()
        s = db.dashboard_summary()
    except db.FriendlyDbError as e:
        subbar("Alerts")
        show_error(e)
        return
    officers = users[users["role"] == "COMPLIANCE_OFFICER"]
    onames = dict(zip(officers["user_id"], officers["username"]))

    def controls():
        md('<span class="tk-small" style="margin-left:8px">Reviewing as</span>', "content")
        st.selectbox("Reviewing as", list(onames), key="f_officer", format_func=lambda x: onames[x], width=200)
    subbar("Alerts", s["fetched_at"], controls=controls if onames else None, on_refresh=clear_dashboard)
    if not onames:
        message("slate", "No active compliance officer", "Add an active compliance officer account to review alerts.")
        return
    total = s["open_alerts"] + s["closed_alerts"] + s["confirmed_fraud"]
    with ui.panel("al_summary", "Alert status"):
        ui.metric_row([ui.metric("All alerts", fmt_int(total), f"{s['flagged']} flagged readings"),
                       ui.metric("Open", fmt_int(s["open_alerts"]), "awaiting review"),
                       ui.metric("Closed", fmt_int(s["closed_alerts"]), "data-entry error"),
                       ui.metric("Confirmed fraud", fmt_int(s["confirmed_fraud"]), "odometer rolled back")])
        md(ui.stack_bar([(s["open_alerts"], AMBER, "Open"), (s["closed_alerts"], SLATE, "Closed"),
                         (s["confirmed_fraud"], RED, "Confirmed fraud")], thick=True))
    review_workspace(st.session_state.get("f_officer", list(onames)[0]))


@st.fragment
@ui.timed("fragment review")
def review_workspace(officer):
    left, right = st.columns([1.35, 1], gap="small")
    with left:
        with ui.panel("al_queue", "Alert queue"):
            with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                tab = ui.segmented("al_queue", ["All", "Open", "Closed", "Fraud"], "Open")
                ui.spacer()
                q = ui.search("al_queue", "Search vehicle or make")
            page, size = ui.pager("al_queue", (tab, q))
            try:
                df, total = db.alerts_page(db.ALERT_STATUS.get(tab), q, page, size)
            except db.FriendlyDbError as e:
                show_error(e)
                return
            sel = None
            if df.empty:
                ui.empty("No alerts", "<div>Alerts appear here when an inspection is flagged.</div>")
            else:
                view = pd.DataFrame({
                    "Alert": df["alert_id"].astype(int), "Vehicle": df["dft_vehicle_id"].astype(int).astype(str),
                    "Make / model": (df["make_name"] + " " + df["model_name"]).map(ui.make),
                    "Flagged on": pd.to_datetime(df["flagged_date"]).dt.date,
                    f"Previous ({UNIT})": df["prev_reading"].astype(int), f"New ({UNIT})": df["flagged_reading"].astype(int),
                    f"Drop ({UNIT})": -df["drop_mi"].astype(int), "Status": df["status"].map(ui.LABEL)})
                colors = {"Open": AMBER, "Closed": BODY, "Confirmed fraud": RED}
                styled = view.style.map(lambda v: f"color: {colors.get(v, INK)}; font-weight: 500", subset=["Status"]) \
                    .map(lambda v: f"color: {RED}", subset=[f"Drop ({UNIT})"])
                ev = st.dataframe(styled, hide_index=True, on_select="rerun", selection_mode="single-row", key="al_df",
                                  row_height=38, height=38 * (len(view) + 1) + 1, column_config={
                                      "Alert": st.column_config.NumberColumn(format="%d", width="small"),
                                      "Flagged on": st.column_config.DateColumn(format="DD MMM YYYY"),
                                      f"Previous ({UNIT})": st.column_config.NumberColumn(format="localized"),
                                      f"New ({UNIT})": st.column_config.NumberColumn(format="localized"),
                                      f"Drop ({UNIT})": st.column_config.NumberColumn(format="localized")})
                rows = ev.selection.rows if ev is not None else []
                sel = df.iloc[rows[0] if rows else 0]
                md('<div class="tk-small">Select a row to review it.</div>')
            ui.pager_bar("al_queue", total, page, size)
    with right:
        with ui.panel("al_detail", "Alert detail"):
            if sel is None:
                ui.empty("Nothing selected")
            else:
                alert_detail(sel, officer)


def alert_detail(r, officer):
    aid = int(r["alert_id"])
    md(f'<div class="tk-vtitle" style="font-size:17px">Alert #{aid} · {esc(ui.make(r["make_name"] + " " + r["model_name"]))}</div>'
       f'<div class="tk-vmeta">Vehicle {vehicle_link(r["dft_vehicle_id"])}<span class="sep">·</span>raised '
       f'{fmt_date(r["created_at"])}<span class="sep">·</span>{status(r["status"])}</div>')
    pct = r["drop_mi"] / r["prev_reading"] * 100 if r["prev_reading"] else 0
    md(f'<div class="tk-cmp" style="margin-top:12px">'
       f'<div><div class="k">Previous valid reading</div><div class="v">{miles(r["prev_reading"])}</div>'
       f'<div class="s">{fmt_date(r["prev_date"])} · #{int(r["prev_inspection"])}</div></div>'
       f'<div><div class="k">New reading</div><div class="v">{miles(r["flagged_reading"])}</div>'
       f'<div class="s">{fmt_date(r["flagged_date"])} · #{int(r["flagged_inspection"])}</div></div>'
       f'<div><div class="k">Drop</div><div class="v neg">−{int(r["drop_mi"]):,} {UNIT}</div>'
       f'<div class="s">{pct:.1f}% of the previous reading</div></div></div>')
    try:
        rep = db.vehicle_lookup(int(r["dft_vehicle_id"]))
        if rep is not None:
            st.plotly_chart(mileage_chart(rep["history"], height=210).update_layout(showlegend=False),
                            config=ui.PLOT_CFG, key=f"al_chart_{aid}")
    except db.FriendlyDbError:
        pass
    last = st.session_state.get("last_decision")
    if last and last[0] == aid:
        k = "red" if last[1] == "CONFIRMED_FRAUD" else "slate"
        message(k, f"Decision recorded · {status(last[1])}", f"Alert #{aid} was reviewed by {esc(last[2])}.")
    elif r["status"] == "OPEN":
        md('<div class="tk-small" style="white-space:normal">Close the alert if the lower reading was a data-entry error, '
           'or confirm it as odometer fraud. The decision is recorded with your user ID.</div>')
        with st.container(horizontal=True, gap="small"):
            typo = st.button("Close as data-entry error", key=f"typo_{aid}")
            fraud = st.button("Confirm fraud", key=f"fraud_{aid}", type="primary")
        if typo or fraud:
            decision = "CLOSED_TYPO" if typo else "CONFIRMED_FRAUD"
            try:
                res = db.review_alert(aid, decision, int(officer), commit=not ROLLBACK_WRITES)
                names = dict(zip(*db.form_options()[2][["user_id", "username"]].T.values))
                st.session_state["last_decision"] = (aid, res, names.get(int(officer), str(officer)))
                st.rerun(scope="fragment")
            except db.FriendlyDbError as e:
                if e.code in (20101, 20102):
                    aud = db.latest_denial("ODOMETER_ALERT")
                    meta = f"Audit entry #{int(aud.iloc[0]['audit_id'])} · ORA-{e.code}" if not aud.empty else f"ORA-{e.code}"
                    message("red", "Change blocked by policy", esc(policy_text(e.message)) + " Nothing was saved.", meta)
                else:
                    show_error(e)


# ================================================================ Audit
AUDIT_RESULTS = {"All": None, "Allowed": "ALLOWED", "Denied": "DENIED"}


def page_audit():
    subbar("Audit", on_refresh=lambda: [f.clear() for f in (db.audit_page, db.audit_by_day,
                                                                                db.audit_filter_options)])
    audit_workspace()


@st.fragment
@ui.timed("fragment audit")
def audit_workspace():
    ss = st.session_state
    try:
        tables, ops, users = db.audit_filter_options()
    except db.FriendlyDbError as e:
        show_error(e)
        return
    filt = dict(result=AUDIT_RESULTS.get(ss.get("seg_audit") or "All"), table=ss.get("f_audit_table"),
                operation=ss.get("f_audit_op"), user=ss.get("f_audit_user"), search=ss.get("q_audit") or "")
    try:
        byday = db.audit_by_day(**filt)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    n_ok, n_den = int(byday["allowed"].sum()), int(byday["denied"].sum())
    n_all = n_ok + n_den
    left, right = st.columns([1, 1.5], gap="small")
    with left:
        with ui.panel("au_sum", "Change attempts"):
            ui.metric_row([ui.metric("Attempts", fmt_int(n_all), "matching the filters"),
                           ui.metric("Allowed", fmt_int(n_ok), f"{(n_ok / n_all * 100 if n_all else 0):.1f}%"),
                           ui.metric("Denied", fmt_int(n_den), f"{(n_den / n_all * 100 if n_all else 0):.1f}%")])
            md(ui.stack_bar([(n_ok, TEAL, "Allowed"), (n_den, RED, "Denied")], thick=True)
               + f'<div class="tk-legend" style="margin-top:8px"><span><i class="sq" style="background:{TEAL}"></i>Allowed</span>'
                 f'<span><i class="sq" style="background:{RED}"></i>Denied</span></div>')
    with right:
        with ui.panel("au_chart", "Attempts by day", menu=csv_menu(byday, "attempts_by_day")):
            days = [pd.Timestamp(x).strftime("%a %d %b") for x in byday["day"]]
            fig = go.Figure([go.Bar(x=days, y=byday["allowed"], name="Allowed", marker=dict(color=TEAL, cornerradius=3),
                                    hovertemplate="%{x}<br>Allowed: <b>%{y:,}</b><extra></extra>"),
                             go.Bar(x=days, y=byday["denied"], name="Denied", marker=dict(color=RED, cornerradius=3),
                                    hovertemplate="%{x}<br>Denied: <b>%{y:,}</b><extra></extra>")])
            ui.plot_style(fig, 150, legend=True).update_layout(barmode="group", bargap=.55, bargroupgap=.1,
                                                              legend=dict(y=1.12, yanchor="bottom", x=1, xanchor="right"),
                                                              margin=dict(t=28))
            fig.update_xaxes(type="category")
            st.plotly_chart(fig, config=ui.PLOT_CFG, key="au_fig")

    with ui.panel("au_log", "Audit log"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            ui.segmented("audit", list(AUDIT_RESULTS), "All")
            ui.spacer()
            st.selectbox("Table", tables, index=None, placeholder="All tables", key="f_audit_table", width=170,
                         format_func=lambda x: x.replace("_", " ").title())
            st.selectbox("Operation", ops, index=None, placeholder="All operations", key="f_audit_op", width=170,
                         format_func=lambda x: ui.OPERATION.get(x, x))
            st.selectbox("User", users, index=None, placeholder="All users", key="f_audit_user", width=170)
            ui.search("audit", "Search key, detail or entry")
        page, size = ui.pager("audit", tuple(filt.values()), default_size=25)
        try:
            log_df, total = db.audit_page(page=page, size=size, **filt)
        except db.FriendlyDbError as e:
            show_error(e)
            return
        if log_df.empty:
            ui.empty("No entries match these filters", "<div>Clear a filter to see more attempts.</div>")
        else:
            out = pd.DataFrame({
                "#Entry": log_df["audit_id"].map(lambda x: f"{int(x)}"),
                "Timestamp": pd.to_datetime(log_df["action_date"]).dt.strftime("%d %b %Y %H:%M:%S"),
                "User": log_df["username"].fillna("unknown").map(esc),
                "Table": log_df["table_name"].map(lambda x: esc(str(x).replace("_", " ").title())),
                "Operation": log_df["operation"].map(lambda x: esc(ui.OPERATION.get(x, x))),
                "Result": log_df["result"].map(status),
                "Reason": log_df["reason"].map(lambda x: esc(ui.LABEL.get(x, x)) if isinstance(x, str) else "—"),
                "Record": log_df["record_key"].map(lambda x: esc(x) if isinstance(x, str) else "—"),
                "Detail": log_df["detail"].map(lambda x: esc(x) if isinstance(x, str) else "—"),
            })
            ui.html_table(out, dense=True, cell_class={"Timestamp": "nowrap sub", "Record": "mono", "Detail": "sub"})
        ui.pager_bar("audit", total, page, size, sizes=(25, 50, 100))


# ================================================================ Insights
SQL_SNIPPETS = {
    "lag": "SELECT vehicle_id, odometer_reading,\n       LAG(odometer_reading) OVER (PARTITION BY vehicle_id\n"
           "                                   ORDER BY test_date, inspection_id) AS previous_reading\n"
           "FROM   inspection;   -- keep rows where odometer_reading < previous_reading",
    "rank": "SELECT make_name, flagged / inspections AS alert_rate,\n"
            "       RANK() OVER (ORDER BY flagged / inspections DESC) AS alert_rank\nFROM   make_totals\n"
            "WHERE  inspections >= 50;",
    "running": "SELECT month_start, inspections,\n       SUM(inspections) OVER (ORDER BY month_start) AS running_total\n"
               "FROM   monthly_inspections;",
    "ntile": "SELECT vehicle_id, miles_per_year,\n       NTILE(4) OVER (ORDER BY miles_per_year) AS quartile\n"
             "FROM   vehicle_miles_per_year;",
    "lead": "SELECT vehicle_id, test_date,\n       LEAD(test_date) OVER (PARTITION BY vehicle_id\n"
            "                             ORDER BY test_date, inspection_id) - test_date AS gap_days\nFROM   inspection;",
}


def insight_menu(key, df):
    def menu():
        md('<div class="tk-small" style="margin-bottom:4px">Query</div>')
        st.code(SQL_SNIPPETS[key], language="sql")
        st.download_button("Download CSV", df.to_csv(index=False).encode(), file_name=f"truekm_insight_{key}.csv",
                           mime="text/csv", icon=":material/download:", key=f"dl_ins_{key}", on_click="ignore")
    return menu


def takeaway(text):
    md(f'<div class="tk-foot-note">{esc(text)}</div>')


def bar_style(fig, height, horizontal=False):
    ui.plot_style(fig, height).update_layout(bargap=.4)
    if horizontal:
        fig.update_xaxes(showgrid=True, gridcolor=ui.GRID, showline=False, tickformat=",")
        fig.update_yaxes(showgrid=False, showline=True, linecolor=ui.BORDER, autorange="reversed")
    return fig


def page_insights():
    subbar("Insights", None)
    try:
        data = db.insights()
    except db.FriendlyDbError as e:
        show_error(e)
        return
    lag, rank, run, ntile, lead = (data[k] for k in ("lag", "rank", "running", "ntile", "lead"))
    if any(x.empty for x in (lag, rank, run, ntile, lead)):
        message("slate", "Not enough data", "One of the analyses returned no rows.")
        return
    a, b = st.columns([1.35, 1], gap="small")
    with a:
        d = lag.assign(drop=-lag["change_miles"],
                       name=(lag["make_name"] + " " + lag["model_name"]).map(ui.make).str.slice(0, 22)
                       + " · " + lag["vehicle_id"].astype(str))
        with ui.panel("in_lag", "Mileage drops", "Readings lower than the previous reading of the same vehicle.",
                      menu=insight_menu("lag", lag)):
            fig = go.Figure(go.Bar(x=d["drop"], y=d["name"], orientation="h", marker=dict(color=NAVY, cornerradius=3),
                                   customdata=d[["previous_reading", "odometer_reading"]],
                                   hovertemplate="%{y}<br>%{customdata[0]:,} → %{customdata[1]:,} " + UNIT
                                                 + "<br>Drop <b>%{x:,} " + UNIT + "</b><extra></extra>"))
            bar_style(fig, 290, horizontal=True).update_layout(bargap=.3)
            fig.update_yaxes(tickfont=dict(size=11, color=BODY))
            st.plotly_chart(fig, config=ui.PLOT_CFG, key="ins_lag")
            top = d.iloc[0]
            takeaway(f"{len(d)} readings are lower than the previous one. The largest drop is "
                     f"{int(top['drop']):,} {UNIT} on a {ui.make(top['make_name'] + ' ' + top['model_name'])} (vehicle "
                     f"{int(top['vehicle_id'])}); {int((d['drop'] >= 10000).sum())} drops exceed 10,000 {UNIT}.")
    with b:
        r = rank.assign(name=rank["make_name"].map(ui.make))
        with ui.panel("in_rank", "Alert rate by make", "Flagged readings per 1,000 tests, makes with at least 50 tests.",
                      menu=insight_menu("rank", rank)):
            fig = go.Figure(go.Bar(x=r["alerts_per_1000"], y=r["name"], orientation="h", marker=dict(color=NAVY, cornerradius=3),
                                   customdata=r[["flagged", "inspections", "failed_pct"]],
                                   hovertemplate="%{y}<br><b>%{x}</b> per 1,000 tests<br>%{customdata[0]} alerts in "
                                                 "%{customdata[1]:,} tests<br>Failure rate %{customdata[2]}%<extra></extra>"))
            bar_style(fig, 290, horizontal=True)
            st.plotly_chart(fig, config=ui.PLOT_CFG, key="ins_rank")
            t = r.iloc[0]
            takeaway(f"{t['name']} has the highest rate: {t['alerts_per_1000']:.1f} per 1,000 tests "
                     f"({int(t['flagged'])} in {int(t['inspections']):,}). No make has more than {int(r['flagged'].max())} "
                     f"alerts, so one more alert can change the order.")
    c, d2, e = st.columns(3, gap="small")
    with c:
        mth = run.assign(month=pd.to_datetime(run["month_start"]))
        with ui.panel("in_run", "Inspection history growth", "Cumulative inspections by month.",
                      menu=insight_menu("running", run)):
            fig = go.Figure(go.Scatter(x=mth["month"], y=mth["running_total"], mode="lines", line=dict(color=NAVY, width=2),
                                       fill="tozeroy", fillcolor="rgba(11,31,58,0.06)", customdata=mth["inspections"],
                                       hovertemplate="%{x|%b %Y}<br>Total <b>%{y:,}</b><br>%{customdata:,} in the month"
                                                     "<extra></extra>"))
            ui.plot_style(fig, 220)
            fig.update_yaxes(rangemode="tozero")
            fig.update_xaxes(tickformat="%b %Y")
            st.plotly_chart(fig, config=ui.PLOT_CFG, key="ins_run")
            total = int(mth["running_total"].iloc[-1])
            peak = mth.loc[mth["inspections"].idxmax()]
            takeaway(f"{total:,} inspections over {len(mth)} months; the busiest month is {peak['month']:%B %Y} with "
                     f"{int(peak['inspections']):,} tests.")
    with d2:
        q = ntile.assign(label="Q" + ntile["quartile"].astype(int).astype(str))
        with ui.panel("in_ntile", "Annual mileage quartiles", "Median miles per year in each quartile of vehicles.",
                      menu=insight_menu("ntile", ntile)):
            fig = go.Figure(go.Bar(x=q["label"], y=q["median_miles_year"], marker=dict(color=NAVY, cornerradius=3),
                                   customdata=q[["vehicles", "min_miles_year", "max_miles_year"]],
                                   hovertemplate="%{x}<br>Median <b>%{y:,.0f}</b> " + UNIT + " a year<br>%{customdata[0]} "
                                                 "vehicles<extra></extra>"))
            bar_style(fig, 220).update_xaxes(type="category")
            st.plotly_chart(fig, config=ui.PLOT_CFG, key="ins_ntile")
            c1, c3 = int(ntile.iloc[0]["max_miles_year"]), int(ntile.iloc[2]["max_miles_year"])
            takeaway(f"The middle half of the {int(ntile['vehicles'].sum()):,} vehicles drives {c1:,} to {c3:,} {UNIT} a year; "
                     f"{int(ntile['negatives'].sum())} show a net drop between first and last reading.")
    with e:
        g = lead[lead["gap_days"] <= 800]
        with ui.panel("in_lead", "Time between tests", "Days until the next test of the same vehicle.",
                      menu=insight_menu("lead", lead)):
            fig = go.Figure(go.Histogram(x=g["gap_days"], xbins=dict(start=0, end=800, size=20),
                                         marker=dict(color=NAVY, line=dict(color=WHITE, width=1)),
                                         hovertemplate="%{x} days<br><b>%{y:,}</b> tests<extra></extra>"))
            ui.plot_style(fig, 220).update_layout(bargap=0)
            st.plotly_chart(fig, config=ui.PLOT_CFG, key="ins_lead")
            gaps = lead["gap_days"].astype(float)
            takeaway(f"The typical gap is {int(gaps.median())} days; {int((gaps > 548).sum()):,} of {len(gaps):,} gaps exceed "
                     f"18 months, where a rollback has the most room to hide.")


# ================================================================ shell: top bar, role switcher, navigation
PAGES = {
    "dashboard": st.Page(ui.timed("page Dashboard")(page_dashboard), title="Dashboard", url_path="dashboard", default=True),
    "vehicle": st.Page(ui.timed("page Vehicle lookup")(page_vehicle), title="Vehicle lookup", url_path="vehicle"),
    "inspections": st.Page(ui.timed("page Inspections")(page_inspections), title="Inspections", url_path="inspections"),
    "alerts": st.Page(ui.timed("page Alerts")(page_alerts), title="Alerts", url_path="alerts"),
    "audit": st.Page(ui.timed("page Audit")(page_audit), title="Audit", url_path="audit"),
    "insights": st.Page(ui.timed("page Insights")(page_insights), title="Insights", url_path="insights"),
}
ROLES = {
    "Buyer": ["vehicle"],
    "Inspector": ["dashboard", "vehicle", "inspections", "audit"],
    "Compliance officer": ["dashboard", "vehicle", "alerts", "audit", "insights"],
    "Administrator": ["dashboard", "vehicle", "inspections", "alerts", "audit", "insights"],
}
PRIMARY_ACTION = {"Buyer": ("vehicle", "Check a vehicle", ":material/search:"),
                  "Inspector": ("inspections", "New inspection", ":material/add:"),
                  "Compliance officer": ("alerts", "Review alerts", ":material/fact_check:"),
                  "Administrator": ("inspections", "New inspection", ":material/add:")}
INITIALS = {"Buyer": "BU", "Inspector": "IN", "Compliance officer": "CO", "Administrator": "AD"}

st.logo(str(BRAND / "truekm_logo.png"), size="large")
with st.container(key="tk_role"):
    role = st.selectbox("Role", list(ROLES), index=3, key="role", label_visibility="collapsed")
nav = st.navigation([PAGES[k] for k in ROLES[role]], position="top")


def header_right():
    try:
        h = db.header_status()
        ok, reason, day, con = True, h["reason"], h["day"], h["con_name"]
    except db.FriendlyDbError as e:
        ok, reason, day, con = False, None, None, e.message
    if not ok:
        conn = f'<span class="conn" title="{esc(con)}"><span class="dot down"></span>Disconnected</span>'
        pol = '<span class="tk-pol" title="Policy state unavailable"><span class="dot slate"></span>Policy unknown</span>'
    else:
        conn = f'<span class="conn" title="Connected to {esc(con)}"><span class="dot ok"></span>Connected</span>'
        if reason is None:
            pol = (f'<span class="tk-pol" title="Change policy for {esc(day)}: data changes are allowed today">'
                   f'<span class="dot teal"></span>Writes allowed</span>')
        else:
            why = "weekday" if reason == "WEEKDAY" else "public holiday" if reason == "HOLIDAY" else str(reason).lower()
            pol = (f'<span class="tk-pol" title="Change policy for {esc(day)}: data changes are blocked ({why})">'
                   f'<span class="dot red"></span>Writes blocked</span>')
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="tk_right"):
        md(f'<div class="tk-hs">{conn}{pol}</div>', "content")
        target, label, icon = PRIMARY_ACTION[role]
        st.page_link(PAGES[target], label=label, icon=icon)
        md(f'<div class="tk-avatar" title="Signed in as {esc(role)}">{INITIALS[role]}</div>', "content")


header_right()
try:
    nav.run()
except db.FriendlyDbError as exc:
    show_error(exc)
except Exception:  # noqa: BLE001  no raw tracebacks in the product
    db.log.exception("unexpected error")
    show_error(None)
md(f'<div class="tk-foot">TrueKm · Vehicle inspection registry · {dt.date.today():%Y}</div>')
db.log.info("render %-20s %6.0f ms  (full script, role %s)", "app " + nav.title, (time.perf_counter() - T0) * 1000, role)
