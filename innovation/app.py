# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: Phase VII innovation - Streamlit user interface for TrueKm (vehicle report, inspection form, alert review,
# audit log). Restrained, data-first design: neutral surfaces, one navy accent, status shown by small dots, text colour
# and thin borders. Every database call lives in db.py (bind variables / callproc only).
import base64
import datetime as dt
import html
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import db

HERE = Path(__file__).resolve().parent
BRAND = HERE.parent / "assets" / "brand"
# Palette: neutral surfaces, one accent (navy), status colours used sparingly.
NAVY, INK, BODY, SLATE, MUTED = "#0B1F3A", "#0F172A", "#475569", "#64748B", "#94A3B8"
BORDER, SURFACE, WHITE, GRID = "#E2E8F0", "#F8FAFC", "#FFFFFF", "#EEF2F6"
TEAL, AMBER, RED = "#0F766E", "#B45309", "#B91C1C"
UNIT = "mi"  # the DfT MOT odometer readings are in miles (TKM_CONFIG MIN/MAX_READING)
EXAMPLE_VID = "543620007"
FONT = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"


def _brand(name):
    p = BRAND / name
    return p if p.exists() else None


st.set_page_config(page_title="TrueKm", page_icon=str(_brand("favicon.png") or _brand("truekm_icon.png") or "") or None,
                   layout="wide", initial_sidebar_state="expanded")


@st.cache_data
def _b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def esc(x):
    return html.escape("" if x is None else str(x))


# ================================================================ CSS
st.markdown("""
<style>
.stApp { background: #FFFFFF; color: #0F172A; }
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"], [data-testid="stStatusWidget"],
[data-testid="stToolbar"] { display: none !important; }
[data-testid="stHeader"] { background: transparent; height: 0; }
.block-container { max-width: 1200px !important; padding: 24px 40px 48px 40px !important; }
p, li { font-size: 14px; }
code { color: #0F172A !important; background: #F1F5F9 !important; border-radius: 4px; font-size: 12.5px !important; padding: 1px 5px !important; }

/* sidebar */
[data-testid="stSidebar"] { background: #F8FAFC; border-right: 1px solid #E2E8F0; }
[data-testid="stSidebarHeader"] { padding-bottom: 8px; }
[data-testid="stSidebarNav"] a { border-radius: 6px; padding: 6px 10px; }
[data-testid="stSidebarNav"] a span { font-size: 14px; font-weight: 500; color: #475569; }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: #FFFFFF; box-shadow: inset 2px 0 0 #0B1F3A; border: 1px solid #E2E8F0; }
[data-testid="stSidebarNav"] a[aria-current="page"] span { color: #0B1F3A; font-weight: 600; }
.tk-side-label { font-size: 11px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: #64748B; margin: 20px 0 6px 0; }
.tk-side-text { font-size: 13px; color: #0F172A; line-height: 1.5; }
.tk-side-text small { display: block; color: #64748B; font-size: 12px; }

/* top bar */
.tk-top { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 0 0 16px 0;
          border-bottom: 1px solid #E2E8F0; margin-bottom: 24px; }
.tk-crumb { display: flex; align-items: center; gap: 10px; font-size: 14px; color: #64748B; }
.tk-crumb img { height: 22px; width: auto; }
.tk-crumb .prod { color: #0F172A; font-weight: 600; }
.tk-crumb .sep { color: #CBD5E1; }
.tk-crumb .cur { color: #0F172A; }
.tk-status { font-size: 12.5px; color: #64748B; display: flex; align-items: center; gap: 6px; font-variant-numeric: tabular-nums; }
.tk-status .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #475569; }

/* dots and status text */
.dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: #94A3B8; flex: none; }
.dot.ok { background: #16A34A; } .dot.down { background: #B91C1C; }
.dot.teal { background: #0F766E; } .dot.amber { background: #B45309; } .dot.red { background: #B91C1C; } .dot.slate { background: #94A3B8; }
.st { display: inline-flex; align-items: center; gap: 6px; font-weight: 500; white-space: nowrap; }
.st.teal { color: #0F766E; } .st.amber { color: #B45309; } .st.red { color: #B91C1C; } .st.slate { color: #475569; }

/* page title */
.tk-h1 { font-size: 26px; font-weight: 600; color: #0F172A; letter-spacing: -0.01em; margin: 0 0 4px 0; line-height: 1.25; }
.tk-sub { font-size: 14px; color: #475569; margin: 0 0 24px 0; max-width: 760px; line-height: 1.5; }
.tk-label { font-size: 12px; font-weight: 600; letter-spacing: .07em; text-transform: uppercase; color: #64748B; margin: 32px 0 8px 0; }
.tk-label.first { margin-top: 0; }
.tk-muted { color: #64748B; font-size: 13px; }

/* KPI stat row */
.tk-stats { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); border: 1px solid #E2E8F0; border-radius: 8px;
            background: #FFFFFF; margin-bottom: 32px; }
.tk-stat { padding: 16px 20px; border-left: 1px solid #E2E8F0; }
.tk-stat:first-child { border-left: none; }
.tk-stat .k { font-size: 11.5px; font-weight: 600; letter-spacing: .07em; text-transform: uppercase; color: #64748B; }
.tk-stat .v { font-size: 24px; font-weight: 600; color: #0F172A; margin-top: 6px; font-variant-numeric: tabular-nums; line-height: 1.2; }
.tk-stat .c { font-size: 12px; color: #64748B; margin-top: 2px; }

/* cards and panels */
.tk-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 20px 24px; }
.tk-card + .tk-card { margin-top: 16px; }
.tk-panel { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 16px 20px; }
.tk-panel.l-teal { border-left: 3px solid #0F766E; } .tk-panel.l-amber { border-left: 3px solid #B45309; }
.tk-panel.l-red { border-left: 3px solid #B91C1C; } .tk-panel.l-slate { border-left: 3px solid #94A3B8; }
.tk-panel .pt { font-size: 15px; font-weight: 600; color: #0F172A; margin: 0 0 4px 0; }
.tk-panel .pl { font-size: 14px; color: #0F172A; font-variant-numeric: tabular-nums; }
.tk-panel .pl .sep { color: #CBD5E1; margin: 0 6px; }
.tk-panel .pm { font-size: 14px; color: #475569; margin-top: 8px; line-height: 1.5; }
.tk-panel .msg { font-size: 14px; color: #0F172A; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px;
                 padding: 10px 12px; margin: 12px 0; line-height: 1.5; }
.tk-panel .pl .it { white-space: nowrap; }
.tk-panel .foot { font-size: 13px; color: #64748B; margin-top: 12px; padding-top: 12px; border-top: 1px solid #F1F5F9; }

/* definition list */
.tk-dl { display: grid; grid-template-columns: repeat(var(--cols, 4), minmax(0, 1fr)); gap: 16px 24px; }
.tk-dl .k { font-size: 12px; color: #64748B; font-weight: 500; }
.tk-dl .v { font-size: 15px; color: #0F172A; font-weight: 500; margin-top: 2px; font-variant-numeric: tabular-nums; }

/* vehicle report */
.tk-report-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 32px; }
.tk-vtitle { font-size: 22px; font-weight: 600; color: #0F172A; margin: 2px 0 4px 0; letter-spacing: -0.01em; }
.tk-vmeta { font-size: 14px; color: #475569; font-variant-numeric: tabular-nums; }
.tk-vmeta .sep { color: #CBD5E1; margin: 0 8px; }
.tk-verdict { border-left: 4px solid; padding: 2px 0 2px 14px; margin: 20px 0; }
.tk-verdict.teal { border-color: #0F766E; } .tk-verdict.amber { border-color: #B45309; } .tk-verdict.red { border-color: #B91C1C; }
.tk-verdict .t { font-size: 15px; font-weight: 600; }
.tk-verdict.teal .t { color: #0F766E; } .tk-verdict.amber .t { color: #B45309; } .tk-verdict.red .t { color: #B91C1C; }
.tk-verdict .d { font-size: 14px; color: #475569; margin-top: 2px; line-height: 1.5; }
.tk-divider { border-top: 1px solid #E2E8F0; margin: 0 -24px; padding: 16px 24px 0 24px; }
.tk-risk { width: 260px; flex: none; }
.tk-risk .k { font-size: 12px; color: #64748B; font-weight: 500; }
.tk-risk .num { font-size: 28px; font-weight: 600; color: #0F172A; font-variant-numeric: tabular-nums; line-height: 1.2; }
.tk-risk .num small { font-size: 14px; color: #64748B; font-weight: 500; }
.tk-risk .lvl { font-size: 13px; font-weight: 600; margin-left: 8px; }
.tk-bar { position: relative; height: 6px; background: #EEF2F6; border-radius: 3px; margin: 10px 0 4px 0; }
.tk-bar .fill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 3px; }
.tk-bar .tick { position: absolute; top: -3px; width: 1px; height: 12px; background: #94A3B8; }
.tk-scale { position: relative; height: 16px; font-size: 11px; color: #94A3B8; font-variant-numeric: tabular-nums; }
.tk-scale span { position: absolute; transform: translateX(-50%); }
.tk-scale span:first-child { transform: none; } .tk-scale span:last-child { transform: translateX(-100%); }

/* tables */
.tk-table-wrap { border: 1px solid #E2E8F0; border-radius: 8px; overflow: auto; background: #FFFFFF; }
.tk-table { width: 100%; border-collapse: collapse; font-size: 13.5px; font-variant-numeric: tabular-nums; }
.tk-table th { position: sticky; top: 0; background: #F8FAFC; color: #64748B; font-size: 11.5px; font-weight: 600; text-transform: uppercase;
               letter-spacing: .06em; text-align: left; padding: 9px 14px; border-bottom: 1px solid #E2E8F0; white-space: nowrap; z-index: 1; }
.tk-table th, .tk-table td { border-left: none !important; border-right: none !important; border-top: none; }
.tk-table { margin: 0 !important; }
.tk-table-wrap + div, .tk-table-wrap { margin-bottom: 0; }
.tk-table td { padding: 9px 14px; border-bottom: 1px solid #F1F5F9; color: #0F172A; vertical-align: middle; }
.tk-table tr:last-child td { border-bottom: none; }
.tk-table th.num, .tk-table td.num { text-align: right; white-space: nowrap; }
.tk-table td.nowrap { white-space: nowrap; }
.tk-table td.sub { color: #64748B; }
.tk-table td.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; color: #475569; }
.tk-table.dense td { padding: 7px 14px; font-size: 13px; }
.neg { color: #B91C1C; } .pos { color: #475569; }

/* empty state */
.tk-empty { border: 1px solid #E2E8F0; border-radius: 8px; padding: 32px; background: #F8FAFC; }
.tk-empty .t { font-size: 15px; font-weight: 600; color: #0F172A; margin-bottom: 4px; }
.tk-empty .d { font-size: 14px; color: #475569; line-height: 1.5; }

/* readings compare (compliance detail) */
.tk-compare { display: grid; grid-template-columns: 1fr 1fr 1fr; border: 1px solid #E2E8F0; border-radius: 8px; margin: 16px 0; }
.tk-compare > div { padding: 14px 18px; border-left: 1px solid #E2E8F0; }
.tk-compare > div:first-child { border-left: none; }
.tk-compare .k { font-size: 12px; color: #64748B; font-weight: 500; }
.tk-compare .v { font-size: 20px; font-weight: 600; color: #0F172A; margin-top: 2px; font-variant-numeric: tabular-nums; }
.tk-compare .v.neg { color: #B91C1C; }
.tk-compare .s { font-size: 12.5px; color: #64748B; margin-top: 2px; font-variant-numeric: tabular-nums; }

/* numbered list (how it works) */
.tk-steps { counter-reset: step; border: 1px solid #E2E8F0; border-radius: 8px; }
.tk-step { display: grid; grid-template-columns: 40px 220px 1fr; gap: 16px; padding: 14px 20px; border-top: 1px solid #F1F5F9; align-items: baseline; }
.tk-step:first-child { border-top: none; }
.tk-step .n { font-size: 13px; color: #64748B; font-variant-numeric: tabular-nums; font-weight: 600; }
.tk-step .t { font-size: 14px; color: #0F172A; font-weight: 600; }
.tk-step .d { font-size: 14px; color: #475569; line-height: 1.5; }

/* widgets */
.stButton > button, .stFormSubmitButton > button { border-radius: 6px; font-weight: 500; font-size: 14px; min-height: 38px; padding: 0 16px; box-shadow: none; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"] { background: #0B1F3A; border-color: #0B1F3A; color: #FFFFFF; }
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primaryFormSubmit"]:hover { background: #152E52; border-color: #152E52; }
.stButton > button[kind="secondary"] { background: #FFFFFF; border: 1px solid #CBD5E1; color: #0F172A; }
.stButton > button[kind="secondary"]:hover { border-color: #0B1F3A; color: #0B1F3A; }
[class*="st-key-fraud_"] button { background: #B91C1C !important; border-color: #B91C1C !important; color: #FFFFFF !important; }
[class*="st-key-fraud_"] button:hover { background: #991B1B !important; border-color: #991B1B !important; }
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"] { border-radius: 6px !important; }
[data-testid="stWidgetLabel"] p { font-size: 13px !important; font-weight: 500; color: #0F172A; }
[data-testid="stForm"] { border: 1px solid #E2E8F0; border-radius: 8px; padding: 24px; background: #FFFFFF; }
[data-testid="stExpander"] details { border: 1px solid #E2E8F0; border-radius: 6px; background: #F8FAFC; }
[data-testid="stExpander"] summary p { font-size: 13px; font-weight: 500; color: #475569; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 8px; }
.tk-help { font-size: 12px; color: #64748B; margin: -10px 0 14px 0; line-height: 1.4; }
.stTabs [data-baseweb="tab-list"] { gap: 24px; border-bottom: 1px solid #E2E8F0; }
.stTabs [data-baseweb="tab"] { padding: 8px 0; }
.stTabs [data-baseweb="tab"] p { font-size: 14px; font-weight: 500; }
.stTabs [data-baseweb="tab-highlight"] { background: #0B1F3A; height: 2px; }
.stTabs [aria-selected="true"] p { color: #0B1F3A; }
.tk-foot { color: #94A3B8; font-size: 12px; margin-top: 48px; border-top: 1px solid #E2E8F0; padding-top: 12px; }
</style>
""", unsafe_allow_html=True)


# ================================================================ helpers
STATUS_KIND = {"VERIFIED": "teal", "FLAGGED": "amber", "OPEN": "amber", "CLOSED_TYPO": "slate", "CONFIRMED_FRAUD": "red",
               "ALLOWED": "teal", "DENIED": "red", "WEEKDAY": "red", "HOLIDAY": "amber"}
LABEL = {"VERIFIED": "Verified", "FLAGGED": "Flagged", "OPEN": "Open", "CLOSED_TYPO": "Closed, data-entry error",
         "CONFIRMED_FRAUD": "Confirmed fraud", "ALLOWED": "Allowed", "DENIED": "Denied", "WEEKDAY": "Weekday",
         "HOLIDAY": "Holiday"}


def status(text, kind=None):
    """Status as coloured text with a small dot (no filled pill)."""
    if text is None or (isinstance(text, float) and pd.isna(text)) or text == "":
        return '<span class="tk-muted">—</span>'
    kind = kind or STATUS_KIND.get(str(text), "slate")
    return f'<span class="st {kind}"><span class="dot {kind}"></span>{esc(LABEL.get(str(text), text))}</span>'


pill = status  # older name, kept for compatibility


def miles(n, unit=True):
    if n is None or pd.isna(n):
        return "—"
    return f"{int(n):,} {UNIT}" if unit else f"{int(n):,}"


def fmt_date(d):
    return "—" if d is None or pd.isna(d) else pd.Timestamp(d).strftime("%d %b %Y")


def page_title(title, sub):
    st.markdown(f'<div class="tk-h1">{esc(title)}</div><p class="tk-sub">{sub}</p>', unsafe_allow_html=True)


def label(text, first=False):
    st.markdown(f'<div class="tk-label{" first" if first else ""}">{esc(text)}</div>', unsafe_allow_html=True)


def helptext(text):
    st.markdown(f'<div class="tk-help">{text}</div>', unsafe_allow_html=True)


def html_table(df, max_height=None, dense=False, cell_class=None):
    """df holds ready-made HTML cell strings (escape plain values before). Columns starting with '#' are numeric
    (right-aligned, tabular numerals)."""
    def cls(c):
        return "num" if c.startswith("#") else (cell_class or {}).get(c, "")
    head = "".join(f"<th class='{'num' if c.startswith('#') else ''}'>{c.lstrip('#')}</th>" for c in df.columns)
    rows = ["<tr>" + "".join(f"<td class='{cls(c)}'>{r[c]}</td>" for c in df.columns) + "</tr>" for _, r in df.iterrows()]
    style = f"max-height:{max_height}px" if max_height else ""
    st.markdown(f"<div class='tk-table-wrap' style='{style}'><table class='tk-table{' dense' if dense else ''}'><thead><tr>{head}"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>", unsafe_allow_html=True)


def empty_state(title, text):
    st.markdown(f'<div class="tk-empty"><div class="t">{esc(title)}</div><div class="d">{text}</div></div>', unsafe_allow_html=True)


def error_card(err, title="Something went wrong"):
    """Clear message instead of a stack trace. ORA-20xxx text is the PL/SQL / trigger business rule."""
    if isinstance(err, db.FriendlyDbError):
        code = f'<span class="tk-muted"> · ORA-{err.code}</span>' if err.code else ""
        msg = err.message
    else:
        code, msg = "", "Unexpected error in the application. Please try again."
    st.markdown(f'<div class="tk-panel l-red"><div class="pt">{esc(title)}{code}</div><div class="pm">{esc(msg)}</div></div>',
                unsafe_allow_html=True)


def show_error(err):
    """Kept for smoke_test_rule.py: business-rule errors (ORA-20xxx) are titled 'Business rule'."""
    if isinstance(err, db.FriendlyDbError) and err.code and 20000 <= err.code <= 20999:
        error_card(err, "Business rule")
    else:
        error_card(err, "Database error")


def plotly_layout(fig, height):
    fig.update_layout(height=height, margin=dict(l=8, r=16, t=16, b=8), paper_bgcolor=WHITE, plot_bgcolor=WHITE,
                      font=dict(family=FONT, color=BODY, size=12),
                      hoverlabel=dict(bgcolor=WHITE, bordercolor=BORDER, font=dict(family=FONT, color=INK, size=12)),
                      showlegend=False)
    fig.update_xaxes(showgrid=False, showline=True, linecolor=BORDER, ticks="", tickfont=dict(color=SLATE, size=11))
    fig.update_yaxes(showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False, showline=False, ticks="",
                     tickfont=dict(color=SLATE, size=11))
    return fig


PLOT_CFG = {"displayModeBar": False, "responsive": True}


@st.cache_data(ttl=20, show_spinner=False)
def cached_status():
    """(connected, rule reason, day label) for the header status line and the sidebar, refreshed every 20 s."""
    if not db.ping():
        return False, None, None
    try:
        reason, day = db.rule_status()
        return True, reason, day
    except db.FriendlyDbError:
        return True, "UNKNOWN", None


# ================================================================ sidebar, navigation
connected, rule_reason, rule_day = cached_status()
logo, icon_img = _brand("truekm_logo.png"), _brand("truekm_icon.png")
if logo:
    st.logo(str(logo), size="large", icon_image=str(icon_img or logo))

ROLES = ["Admin", "Buyer", "Inspector", "Compliance officer"]


def rule_html():
    day = f"<small>{esc(rule_day)} · truekm_security_pkg</small>" if rule_day else ""
    if not connected:
        return '<div class="tk-side-text"><span class="st red"><span class="dot red"></span>Status unavailable</span><small>Database not reachable</small></div>'
    if rule_reason is None:
        return f'<div class="tk-side-text"><span class="st teal"><span class="dot teal"></span>Changes allowed today</span>{day}</div>'
    if rule_reason in ("WEEKDAY", "HOLIDAY"):
        why = "weekday" if rule_reason == "WEEKDAY" else "public holiday"
        return f'<div class="tk-side-text"><span class="st red"><span class="dot red"></span>Changes blocked today ({why})</span>{day}</div>'
    return '<div class="tk-side-text"><span class="st slate"><span class="dot slate"></span>Rule status unknown</span></div>'


def kpi_row():
    try:
        k = db.kpis()
    except db.FriendlyDbError as e:
        error_card(e, "Cannot reach the TrueKm database")
        st.markdown('<p class="tk-muted">Start Oracle (<code>docker start oracle-xe</code>) and set <code>TKM_DB_PASSWORD</code>, '
                    'then reload this page.</p>', unsafe_allow_html=True)
        st.stop()
    stats = [("Inspections", k["inspections"], "Recorded MOT tests"), ("Vehicles", k["vehicles"], "In the registry"),
             ("Open alerts", k["open_alerts"], "Awaiting compliance review"),
             ("Confirmed fraud", k["confirmed_frauds"], "Decided by compliance"),
             ("Denied today", k["denied_today"], "Blocked change attempts")]
    st.markdown('<div class="tk-stats">' + "".join(
        f'<div class="tk-stat"><div class="k">{a}</div><div class="v">{int(n):,}</div><div class="c">{c}</div></div>'
        for a, n, c in stats) + "</div>", unsafe_allow_html=True)


# ================================================================ 1. buyer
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
            " The alert is open and has not yet been decided."
    return "teal", "Mileage verified", "Every recorded reading is at least as high as the one before it. No unresolved rollback signs."


def risk_html(score, level):
    """Score as a number plus a thin 0–100 bar with ticks at the MEDIUM (20) and HIGH (50) thresholds."""
    kind = "red" if level == "HIGH" else "amber" if level == "MEDIUM" else "teal"
    color = {"red": RED, "amber": AMBER, "teal": TEAL}[kind]
    pct = max(0, min(100, int(score)))
    return (f'<div class="tk-risk"><div class="k">Rollback risk</div>'
            f'<div class="num">{pct}<small> / 100</small><span class="lvl" style="color:{color}">{esc(str(level).title())}</span></div>'
            f'<div class="tk-bar"><div class="fill" style="width:{pct}%;background:{color}"></div>'
            f'<div class="tick" style="left:20%"></div><div class="tick" style="left:50%"></div></div>'
            f'<div class="tk-scale"><span style="left:0">0</span><span style="left:20%">20</span><span style="left:50%">50</span>'
            f'<span style="left:100%">100</span></div>'
            f'<div class="tk-muted" style="font-size:12px;margin-top:4px">25 per open alert, 50 per confirmed fraud. '
            f'Medium from 20, high from 50.</div></div>')


def mileage_chart(hist):
    d = hist.dropna(subset=["odometer_reading"]).copy()
    d["test_date"] = pd.to_datetime(d["test_date"])
    d["drop"] = d["previous_reading"] - d["odometer_reading"]
    d["hover"] = [
        f"<b>{fmt_date(r.test_date)}</b><br>Inspection {int(r.inspection_id)} · {esc(r.test_type_name)}<br>"
        f"Reading {miles(r.odometer_reading)}<br>Status {esc(LABEL.get(r.inspection_status, r.inspection_status))}"
        + (f"<br>Drop −{int(r.drop):,} {UNIT} from {miles(r.previous_reading)}"
           if r.inspection_status == "FLAGGED" and pd.notna(r.drop) else "")
        for r in d.itertuples()]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["test_date"], y=d["odometer_reading"], mode="lines+markers",
                             line=dict(color=NAVY, width=2), marker=dict(size=8, color=NAVY, line=dict(color=WHITE, width=2)),
                             hovertext=d["hover"], hoverinfo="text", name="Reading"))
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
                                   font=dict(color=c, size=12, family=FONT), bgcolor=WHITE)
    fig.update_yaxes(tickformat=",", rangemode="tozero", title=None)
    fig.update_xaxes(title=None)
    return plotly_layout(fig, 320)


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
    html_table(out, cell_class={"Date": "nowrap"})


def page_buyer():
    page_title("Check a vehicle", "Enter a vehicle ID to see its inspection history and verified mileage. This page is read-only.")
    if "buyer_search" not in st.session_state:
        st.session_state["buyer_search"] = st.query_params.get("vid", "")
    c1, c2 = st.columns([5, 1], vertical_alignment="bottom")
    vid_text = c1.text_input("Vehicle ID", key="buyer_search", placeholder=f"DfT or TrueKm vehicle ID, e.g. {EXAMPLE_VID}")
    c2.button("Search", type="primary", key="buyer_go", width="stretch")
    vid_text = (vid_text or "").strip()
    if not vid_text:
        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
        empty_state("No vehicle selected",
                    "Enter the vehicle ID from the seller's documents or the MOT certificate. The report shows every recorded "
                    f"odometer reading, any rollback alert and its review status. Example: <code>{EXAMPLE_VID}</code>.")
        st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)
        if st.button(f"Open example report ({EXAMPLE_VID})", key="buyer_try"):
            st.session_state["buyer_search"] = EXAMPLE_VID
            st.rerun()
        return
    if not vid_text.isdigit() or len(vid_text) > 12:
        st.markdown(f'<div class="tk-panel l-amber"><div class="pt">Invalid vehicle ID</div><div class="pm">A vehicle ID is a whole '
                    f'number, for example <code>{EXAMPLE_VID}</code>.</div></div>', unsafe_allow_html=True)
        return
    try:
        found = db.resolve_vehicle(int(vid_text))
        if not found:
            empty_state(f"No vehicle with ID {vid_text}", "Check the number, or use the DfT vehicle ID printed on the MOT certificate.")
            return
        vid, how = found
        hist, score, level, last = db.vehicle_report(vid)
        info = db.vehicle_info(vid)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    kind, vtext, vexplain = verdict_of(hist)
    r = info.iloc[0] if not info.empty else None
    title = f"{r['make_name']} {r['model_name']}".title() if r is not None else f"Vehicle {vid}"
    meta = [f"Vehicle ID {esc(vid_text)}", f"TrueKm ID {vid}"]
    if r is not None:
        meta += [f"First use {fmt_date(r['first_use_date'])}", esc(str(r["fuel_type_name"]).title())]
    n_flag = int(hist["inspection_status"].eq("FLAGGED").sum())
    n_open = int(hist["alert_status"].eq("OPEN").sum())
    n_fraud = int(hist["alert_status"].eq("CONFIRMED_FRAUD").sum())
    dl = [("Inspections", f"{len(hist)}"), ("Flagged readings", f"{n_flag}"), ("Open alerts", f"{n_open}"),
          ("Confirmed fraud", f"{n_fraud}"), ("Last valid reading", miles(last))]
    st.markdown(
        f'<div class="tk-label">Vehicle report</div><div class="tk-card"><div class="tk-report-head"><div>'
        f'<div class="tk-vtitle">{esc(title)}</div><div class="tk-vmeta">{"<span class=sep>·</span>".join(meta)}</div>'
        f'<div class="tk-verdict {kind}"><div class="t">{esc(vtext)}</div><div class="d">{esc(vexplain)}</div></div>'
        f'</div>{risk_html(score, level)}</div>'
        f'<div class="tk-divider"><div class="tk-dl" style="--cols:5">'
        + "".join(f'<div><div class="k">{k}</div><div class="v">{esc(v)}</div></div>' for k, v in dl)
        + '</div></div></div>', unsafe_allow_html=True)
    label("Odometer readings")
    with st.container(border=True):
        st.plotly_chart(mileage_chart(hist), config=PLOT_CFG, key="mileage")
        st.markdown(f'<div class="tk-muted" style="font-size:12px;display:flex;gap:20px;padding:0 0 4px 8px">'
                    f'<span class="st slate"><span class="dot" style="background:{NAVY}"></span>Recorded reading ({UNIT})</span>'
                    f'<span class="st slate"><span class="dot amber"></span>Flagged: lower than the previous valid reading</span>'
                    f'</div>', unsafe_allow_html=True)
    label("Inspection history")
    history_table(hist)


# ================================================================ 2. inspector
def next_monday(d):
    return d + dt.timedelta(days=(7 - d.weekday()) % 7 or 7)


def page_inspector():
    page_title("Record an inspection",
               "Submits the reading through <code>truekm_pkg.record_inspection</code>. The database sets the status "
               "(Verified or Flagged) and the change policy decides whether the write is allowed today.")
    try:
        types, outcomes = db.lookups()
        inspectors = db.users("INSPECTOR")
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if inspectors.empty:
        empty_state("No active inspector", "Add an active INSPECTOR user in APP_USER to record inspections.")
        return
    tnames = dict(zip(types["test_type_code"], types["test_type_name"]))
    onames = dict(zip(outcomes["test_outcome_code"], outcomes["outcome_name"]))
    unames = dict(zip(inspectors["user_id"], inspectors["username"]))
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        with st.form("record_form", border=True):
            st.markdown('<div class="tk-label first" style="margin-bottom:16px">Inspection details</div>', unsafe_allow_html=True)
            a, b = st.columns(2, gap="medium")
            with a:
                vid_in = st.text_input("Vehicle ID", value=EXAMPLE_VID, placeholder=f"e.g. {EXAMPLE_VID}")
                helptext("DfT or TrueKm vehicle ID, digits only.")
            with b:
                tdate = st.date_input("Test date", value=dt.date.today(), max_value=dt.date.today(), format="DD/MM/YYYY")
                helptext("Cannot be in the future.")
            c, d = st.columns(2, gap="medium")
            with c:
                tlist = list(tnames)
                ttype = st.selectbox("Test type", tlist, index=tlist.index("NT") if "NT" in tlist else 0,
                                     format_func=lambda x: f"{tnames[x]} ({x})")
                helptext("MOT test category.")
            with d:
                olist = list(onames)
                outc = st.selectbox("Outcome", olist, index=olist.index("P") if "P" in olist else 0,
                                    format_func=lambda x: f"{onames[x]} ({x})")
                helptext("Result of the test.")
            e, f = st.columns(2, gap="medium")
            with e:
                reading = st.number_input(f"Odometer reading ({UNIT})", min_value=0, max_value=999999, value=5000, step=100)
                helptext("0 to 999,999. A value below the last valid reading is flagged.")
            with f:
                tclass = st.number_input("Test class", min_value=1, max_value=99, value=4, step=1)
                helptext("MOT class, e.g. 4 for cars and light vans.")
            g, h = st.columns(2, gap="medium")
            with g:
                postcode = st.text_input("Postcode area", value="AB", max_chars=2)
                helptext("One or two letters, e.g. AB, B, SW.")
            with h:
                who = st.selectbox("Recorded by", list(unames), format_func=lambda x: unames[x])
                helptext("Active inspector account.")
            with st.expander("Presentation options", expanded=False):
                rehearse = st.toggle("Rehearsal: roll back after showing the result (nothing is kept)", value=False)
                simulate = st.toggle(f"Simulate a weekday (test clock set to {next_monday(dt.date.today()):%a %d %b})", value=False)
                st.markdown('<div class="tk-help" style="margin:0">The weekday simulation sets the session test clock of '
                            '<code>truekm_security_pkg</code> for this one call only.</div>', unsafe_allow_html=True)
            go_btn = st.form_submit_button("Record inspection", type="primary")
    with right:
        if go_btn:
            st.session_state["insp_result"] = submit_inspection(vid_in, ttype, outc, tdate, tclass, reading, postcode, who,
                                                                rehearse, simulate)
        res = st.session_state.get("insp_result")
        st.markdown('<div class="tk-label first">Result</div>', unsafe_allow_html=True)
        if res is None:
            empty_state("No inspection submitted yet",
                        "The outcome appears here after you submit the form. A reading lower than the vehicle's last valid "
                        "reading is recorded as Flagged and opens an odometer alert for compliance review.")
        else:
            render_inspection_result(res)


def submit_inspection(vid_in, ttype, outc, tdate, tclass, reading, postcode, who, rehearse, simulate):
    vid_in, postcode = (vid_in or "").strip(), (postcode or "").strip().upper()
    if not vid_in.isdigit():
        return {"kind": "invalid", "msg": f"Vehicle ID must be a whole number, e.g. {EXAMPLE_VID}."}
    if not (postcode.isalpha() and 1 <= len(postcode) <= 2):
        return {"kind": "invalid", "msg": "Postcode area must be one or two letters, e.g. AB."}
    try:
        found = db.resolve_vehicle(int(vid_in))
        if not found:
            return {"kind": "invalid", "msg": f"No vehicle with ID {vid_in}."}
        clock = next_monday(dt.date.today()) if simulate else None
        iid, stat, alert = db.record_inspection(found[0], ttype, outc, tdate, int(tclass), int(reading), postcode, int(who),
                                                commit=not rehearse, clock=clock)
        return {"kind": "ok", "iid": iid, "status": stat, "alert": alert, "reading": int(reading), "vid": vid_in,
                "rehearse": rehearse}
    except db.FriendlyDbError as e:
        if e.code in (20101, 20102):
            try:
                aud = db.latest_denial("INSPECTION")
                audit_id = int(aud.iloc[0]["audit_id"]) if not aud.empty else None
            except db.FriendlyDbError:
                audit_id = None
            return {"kind": "denied", "code": e.code, "msg": e.message, "audit_id": audit_id}
        return {"kind": "error", "err": e}


def render_inspection_result(res):
    if res["kind"] == "invalid":
        st.markdown(f'<div class="tk-panel l-amber"><div class="pt">Check the form</div><div class="pm">{esc(res["msg"])}</div></div>',
                    unsafe_allow_html=True)
    elif res["kind"] == "error":
        show_error(res["err"])
    elif res["kind"] == "denied":
        aud = (f'Logged to audit trail as entry <b>#{res["audit_id"]}</b> (result: Denied).' if res["audit_id"]
               else "Logged to the audit trail (result: Denied).")
        st.markdown(f'<div class="tk-panel l-red"><div class="pt">Change blocked by policy</div>'
                    f'<div class="pm">The database refused the write. Nothing was saved.</div>'
                    f'<div class="msg">ORA-{res["code"]}: {esc(res["msg"])}</div>'
                    f'<div class="pm" style="margin-top:0">{aud}</div></div>', unsafe_allow_html=True)
    else:
        flagged = res["status"] == "FLAGGED"
        kind = "amber" if flagged else "teal"
        line = ["Recorded", f"Inspection #{res['iid']}", f"Status: {status(res['status'])}"]
        dl = [("Vehicle", res["vid"]), ("Reading", miles(res["reading"]))]
        if flagged and res["alert"]:
            aid, _ast, prev, pdate = res["alert"]
            line[-1] = f"Status: {status('FLAGGED')} <span class='st amber'>(alert #{int(aid)})</span>"
            dl += [("Previous valid reading", miles(prev)), ("Previous reading date", fmt_date(pdate)),
                   ("Drop", f"−{int(prev) - res['reading']:,} {UNIT}"), ("Alert", f"#{int(aid)} · open")]
        expl = ("The reading is lower than the last valid reading, so the trigger flagged it and opened an odometer alert "
                "for compliance review." if flagged else "The reading is consistent with the vehicle's history.")
        foot = ("Rehearsal: the transaction was rolled back after the result was read. Nothing was kept." if res["rehearse"]
                else "Committed. The vehicle report and the totals now include this inspection.")
        st.markdown(f'<div class="tk-panel l-{kind}"><div class="pt">Recorded<span class="tk-muted" style="font-weight:400;margin:0 6px">·</span>Inspection #{res["iid"]}</div>'
                    f'<div class="pl">{line[-1]}</div><div class="pm">{expl}</div><div class="tk-dl" style="--cols:2;margin-top:16px">'
                    + "".join(f'<div><div class="k">{k}</div><div class="v">{esc(v)}</div></div>' for k, v in dl)
                    + f'</div><div class="foot">{foot}</div></div>', unsafe_allow_html=True)


# ================================================================ 3. compliance
def alerts_table(df, decided=None):
    decided = decided or {}
    out = pd.DataFrame({
        "#Alert": df["alert_id"].map(lambda x: f"{int(x)}"),
        "#Vehicle": df["vehicle_id"].map(lambda x: f"{int(x)}"),
        "Raised": df["created_at"].map(fmt_date),
        f"#Previous ({UNIT})": df["prev_reading"].map(lambda x: miles(x, unit=False)),
        "Previous date": df["prev_date"].map(fmt_date),
        f"#New ({UNIT})": df["flagged_reading"].map(lambda x: miles(x, unit=False)),
        "New date": df["flagged_date"].map(fmt_date),
        f"#Drop ({UNIT})": df["drop_km"].map(lambda x: f"<span class='neg'>−{int(x):,}</span>"),
        "Status": [status(decided.get(int(a), s)) + (" <span class='tk-muted'>(rehearsal)</span>" if int(a) in decided else "")
                   for a, s in zip(df["alert_id"], df["status"])],
    })
    html_table(out, cell_class={"Raised": "nowrap", "Previous date": "nowrap sub", "New date": "nowrap sub"})


def alert_detail(r, off, rehearse, decided):
    aid = int(r.alert_id)
    st.markdown(
        f'<div class="pl" style="font-size:15px;font-weight:600;color:#0F172A">Alert #{aid}'
        f'<span class="tk-muted" style="font-weight:400"> · vehicle {int(r.vehicle_id)} · raised {fmt_date(r.created_at)}</span></div>'
        f'<div class="tk-compare">'
        f'<div><div class="k">Previous valid reading</div><div class="v">{miles(r.prev_reading)}</div>'
        f'<div class="s">{fmt_date(r.prev_date)} · inspection {int(r.prev_inspection)}</div></div>'
        f'<div><div class="k">New reading</div><div class="v">{miles(r.flagged_reading)}</div>'
        f'<div class="s">{fmt_date(r.flagged_date)} · inspection {int(r.flagged_inspection)}</div></div>'
        f'<div><div class="k">Drop</div><div class="v neg">−{int(r.drop_km):,} {UNIT}</div>'
        f'<div class="s">{(r.drop_km / r.prev_reading * 100 if r.prev_reading else 0):.1f}% of the previous reading</div></div>'
        f'</div>', unsafe_allow_html=True)
    if aid in decided:
        d = decided[aid]
        k = "red" if d == "CONFIRMED_FRAUD" else "slate"
        st.markdown(f'<div class="tk-panel l-{k}"><div class="pl">Decision recorded<span class="sep">·</span>Alert #{aid}'
                    f'<span class="sep">·</span>New status: {status(d)}</div><div class="foot" style="border:none;padding-top:0;'
                    f'margin-top:6px">Rehearsal: the decision ran through <code>truekm_pkg.review_alert</code> and was rolled back.'
                    f'</div></div>', unsafe_allow_html=True)
        return
    st.markdown('<div class="tk-muted" style="margin-bottom:12px">Close the alert if the lower reading was a data-entry '
                'error, or confirm it as odometer fraud. The decision is recorded with your user ID.</div>',
                unsafe_allow_html=True)
    b1, b2, _ = st.columns([1.3, 1, 2])
    typo = b1.button("Close as data-entry error", key=f"typo_{aid}", width="stretch")
    fraud = b2.button("Confirm fraud", key=f"fraud_{aid}", type="primary", width="stretch")
    if typo or fraud:
        decision = "CLOSED_TYPO" if typo else "CONFIRMED_FRAUD"
        try:
            res = db.review_alert(aid, decision, int(off), commit=not rehearse)
            if rehearse:
                decided[aid] = res
            st.session_state["last_decision"] = (aid, res, rehearse)
            st.rerun()
        except db.FriendlyDbError as e:
            show_error(e)


def page_compliance():
    page_title("Review odometer alerts",
               "Each alert pairs a flagged reading with the higher valid reading before it. Decisions are recorded through "
               "<code>truekm_pkg.review_alert</code>.")
    try:
        officers = db.users("COMPLIANCE_OFFICER")
        oa = db.open_alerts()
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if officers.empty:
        empty_state("No active compliance officer", "Add an active COMPLIANCE_OFFICER user in APP_USER.")
        return
    decided = st.session_state.setdefault("decisions", {})
    onames = dict(zip(officers["user_id"], officers["username"]))
    t1, _t2 = st.columns([1, 2])
    off = t1.selectbox("Reviewing as", list(onames), format_func=lambda x: onames[x])
    rehearse = bool(st.session_state.get("cmp_rehearse", False))
    last = st.session_state.get("last_decision")
    if last and not last[2]:
        st.markdown(f'<div class="tk-panel l-{"red" if last[1] == "CONFIRMED_FRAUD" else "slate"}" style="margin:8px 0 16px 0">'
                    f'<div class="pl">Decision saved<span class="sep">·</span>Alert #{last[0]}<span class="sep">·</span>'
                    f'New status: {status(last[1])}</div></div>', unsafe_allow_html=True)
    tab_open, tab_typo, tab_fraud = st.tabs([f"Open ({len(oa)})", "Closed as data-entry error", "Confirmed fraud"])
    with tab_open:
        if oa.empty:
            empty_state("No open alerts", "New alerts appear here when an inspection is flagged.")
        else:
            alerts_table(oa, decided)
            label("Alert detail")
            ids = [int(x) for x in oa["alert_id"]]
            rows = {int(r.alert_id): r for r in oa.itertuples()}
            sel = st.selectbox("Select an alert", ids, key="cmp_sel",
                               format_func=lambda a: f"Alert #{a} · vehicle {int(rows[a].vehicle_id)} · "
                                                     f"−{int(rows[a].drop_km):,} {UNIT}")
            with st.container(border=True):
                alert_detail(rows[sel], off, rehearse, decided)
    for tab, stat in ((tab_typo, "CLOSED_TYPO"), (tab_fraud, "CONFIRMED_FRAUD")):
        with tab:
            try:
                df = db.alerts_by_status(stat)
            except db.FriendlyDbError as e:
                show_error(e)
                continue
            if df.empty:
                empty_state("No alerts", f"Alerts decided as “{LABEL[stat]}” are listed here.")
            else:
                alerts_table(df)
    st.markdown('<div style="height:24px"></div>', unsafe_allow_html=True)
    with st.expander("Presentation options", expanded=False):
        st.toggle("Rehearsal: roll back each decision (nothing is kept)", value=False, key="cmp_rehearse")


# ================================================================ 4. audit
def page_audit():
    page_title("Audit log",
               "Every change attempt on the protected tables, written by the database triggers with the result and the reason.")
    try:
        log = db.audit_log(5000)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if log.empty:
        empty_state("The audit log is empty", "Record an inspection or review an alert to create the first entries.")
        return
    log["username"] = log["username"].fillna("unknown")
    f1, f2, f3, f4 = st.columns([2, 2, 2, 1], vertical_alignment="bottom")
    res_f = f1.multiselect("Result", ["ALLOWED", "DENIED"], placeholder="All results", format_func=lambda x: LABEL[x])
    tab_f = f2.multiselect("Table", sorted(log["table_name"].dropna().unique()), placeholder="All tables")
    usr_f = f3.multiselect("User", sorted(log["username"].unique()), placeholder="All users")
    f4.button("Refresh", width="stretch", key="audit_refresh")
    v = log
    if res_f:
        v = v[v["result"].isin(res_f)]
    if tab_f:
        v = v[v["table_name"].isin(tab_f)]
    if usr_f:
        v = v[v["username"].isin(usr_f)]
    if v.empty:
        empty_state("No entries match these filters", "Clear a filter to see more attempts.")
        return
    n_all, n_den = len(v), int((v["result"] == "DENIED").sum())
    stats = [("Attempts", f"{n_all:,}", INK), ("Allowed", f"{n_all - n_den:,}", INK), ("Denied", f"{n_den:,}", RED),
             ("Denied share", f"{n_den / n_all * 100:.1f}%", INK)]
    with st.container(border=True):
        st.markdown('<div class="tk-dl" style="--cols:4;padding:4px 8px 12px 8px;border-bottom:1px solid #F1F5F9;margin-bottom:12px">'
                    + "".join(f'<div><div class="k">{k}</div><div class="v" style="font-size:20px;font-weight:600;color:{c}">{v}</div></div>'
                              for k, v, c in stats) + '</div>', unsafe_allow_html=True)
        v2 = v.assign(d=pd.to_datetime(v["action_date"]).dt.normalize())
        byd = v2.groupby(["d", "result"]).size().unstack(fill_value=0).reindex(columns=["ALLOWED", "DENIED"], fill_value=0).sort_index()
        days = [x.strftime("%a %d %b") for x in byd.index]
        st.markdown('<div style="display:flex;justify-content:space-between;padding:4px 8px 0 8px">'
                    '<span style="font-size:13px;font-weight:600;color:#0F172A">Allowed vs denied by day</span>'
                    f'<span class="tk-muted" style="font-size:12px;display:flex;gap:16px">'
                    f'<span class="st slate"><span class="dot" style="background:{MUTED}"></span>Allowed</span>'
                    f'<span class="st slate"><span class="dot red"></span>Denied</span></span></div>', unsafe_allow_html=True)
        fig = go.Figure([go.Bar(x=days, y=byd[c], name=LABEL[c], marker_color=MUTED if c == "ALLOWED" else RED,
                                marker_line=dict(color=WHITE, width=1),
                                hovertemplate="%{x}: %{y:,} " + LABEL[c].lower() + "<extra></extra>") for c in byd.columns])
        plotly_layout(fig, 200).update_layout(barmode="group", bargap=.6, bargroupgap=.1)
        fig.update_xaxes(type="category")
        fig.update_yaxes(tickformat=",d")
        st.plotly_chart(fig, config=PLOT_CFG, key="byday")
    shown = v.head(300)
    label(f"Entries · showing {len(shown):,} of {len(v):,}")
    out = pd.DataFrame({
        "Timestamp": pd.to_datetime(shown["action_date"]).dt.strftime("%Y-%m-%d %H:%M:%S"),
        "User": shown["username"].map(esc),
        "Table": shown["table_name"].map(esc),
        "Operation": shown["operation"].map(esc),
        "Result": shown["result"].map(status),
        "Reason": shown["reason"].map(lambda x: esc(LABEL.get(x, x)) if isinstance(x, str) else "—"),
        "Detail": shown["detail"].map(lambda x: esc(x) if isinstance(x, str) else "—"),
        "#Entry": shown["audit_id"].map(lambda x: f"{int(x)}"),
    }).reset_index(drop=True)
    html_table(out, max_height=560, dense=True,
               cell_class={"Timestamp": "nowrap mono", "Table": "mono", "Operation": "nowrap", "Detail": "sub"})


# ================================================================ 5. about
def page_about():
    page_title("How it works", "From the open MOT dataset to a verified mileage report. Business rules live in the database; "
                               "this application only calls them.")
    steps = [("Source data", "Anonymised MOT test results published by the Department for Transport (data.gov.uk)."),
             ("Oracle 21c pluggable database", "Staging, cleaning and loading into a normalised (3NF) schema in "
                                               f"<code>{db.PDB_NAME}</code>."),
             ("truekm_pkg", "PL/SQL package: <code>record_inspection</code>, <code>review_alert</code>, "
                            "<code>vehicle_history_report</code>, <code>rollback_risk_score</code>."),
             ("Triggers and change policy", "Flag a reading lower than the last valid one and open an alert; deny changes on "
                                            "weekdays and public holidays (<code>truekm_security_pkg</code>)."),
             ("Audit trail", "Every attempt, allowed or denied, is written to <code>AUDIT_LOG</code> with the user, table, "
                             "operation and reason."),
             ("This application", "Streamlit and python-oracledb. Bind variables and procedure calls only; commit after "
                                  "success, roll back on any error.")]
    label("Request path", first=True)
    st.markdown('<div class="tk-steps">' + "".join(
        f'<div class="tk-step"><div class="n">{i:02d}</div><div class="t">{esc(t)}</div><div class="d">{d}</div></div>'
        for i, (t, d) in enumerate(steps, 1)) + "</div>", unsafe_allow_html=True)
    label("Data pipeline")
    img = HERE.parent / "docs" / "pipeline" / "data_pipeline.png"
    if img.exists():
        st.markdown(f'<div class="tk-card" style="padding:16px"><img src="data:image/png;base64,{_b64(img)}" '
                    f'alt="TrueKm data pipeline" style="width:100%;height:auto;display:block"></div>', unsafe_allow_html=True)
    else:
        empty_state("Pipeline diagram not found", "Expected docs/pipeline/data_pipeline.png.")
    label("Status conventions")
    st.markdown(f'<div class="tk-card"><div class="tk-dl" style="--cols:3">'
                f'<div><div class="v">{status("VERIFIED")}</div><div class="k">Reading consistent with history; change allowed</div></div>'
                f'<div><div class="v">{status("FLAGGED")}</div><div class="k">Lower than the previous valid reading; alert open</div></div>'
                f'<div><div class="v">{status("CONFIRMED_FRAUD")}</div><div class="k">Fraud confirmed or change denied by policy</div></div>'
                f'</div></div>', unsafe_allow_html=True)


# ================================================================ 6. insights
@st.cache_data(ttl=300, show_spinner=False)
def insight_data(name):
    """Read-only window-function queries of db.py, cached for 5 minutes."""
    return getattr(db, "insight_" + name)()


def insight_head(text, question, first=False):
    label(text, first=first)
    st.markdown(f'<div style="font-size:14px;font-weight:600;color:{INK};margin:0 0 4px 0">{esc(question)}</div>',
                unsafe_allow_html=True)


def insight_foot(takeaway, function, snippet):
    st.markdown(f'<div style="font-size:14px;color:{BODY};line-height:1.5;margin:4px 0 8px 0">{esc(takeaway)}</div>',
                unsafe_allow_html=True)
    with st.expander("Window function used"):
        st.markdown(f'<div class="tk-help" style="margin:0 0 8px 0"><code>{esc(function)}</code></div>', unsafe_allow_html=True)
        st.code(snippet, language="sql")


def bar_layout(fig, height, horizontal=False):
    plotly_layout(fig, height).update_layout(bargap=.45)
    axis = fig.update_xaxes if horizontal else fig.update_yaxes
    axis(tickformat=",")
    if horizontal:   # horizontal bars: gridlines on the value axis, none on the category axis
        fig.update_xaxes(showgrid=True, gridcolor=GRID, showline=False)
        fig.update_yaxes(showgrid=False, showline=True, linecolor=BORDER, autorange="reversed")
    return fig


def page_insights():
    page_title("Insights", "Five window-function analyses from Phase V, read-only and computed live from the database. "
                           "Results are cached for five minutes.")
    try:
        lag, rank, run = insight_data("lag"), insight_data("rank"), insight_data("running")
        ntile, lead = insight_data("ntile"), insight_data("lead")
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if lag.empty or rank.empty or run.empty or ntile.empty or lead.empty:
        empty_state("Not enough data for the insights", "One of the analyses returned no rows.")
        return

    # 1. LAG
    insight_head("1 · Mileage drops", "Which vehicles show a reading lower than their previous reading, and how big is each drop?", first=True)
    d = lag.assign(drop=-lag["change_miles"],
                   name=lag["make_name"].str.title() + " " + lag["model_name"].str.title().str.slice(0, 18)
                        + " (" + lag["vehicle_id"].astype(str) + ")")
    fig = go.Figure(go.Bar(x=d["name"], y=d["drop"], marker_color=NAVY, customdata=d[["previous_reading", "odometer_reading"]],
                           hovertemplate="%{x}<br>%{customdata[0]:,} to %{customdata[1]:,} " + UNIT + "<br>drop %{y:,} " + UNIT
                                         + "<extra></extra>"))
    bar_layout(fig, 300).update_xaxes(tickangle=-30, tickfont=dict(size=10, color=SLATE))
    fig.update_yaxes(title=dict(text=f"Drop ({UNIT})", font=dict(size=11, color=SLATE)))
    st.plotly_chart(fig, config=PLOT_CFG, key="ins_lag")
    top = d.iloc[0]
    big = int((d["drop"] >= 10000).sum())
    insight_foot(f"{len(d)} readings are lower than the previous one; the largest is {top['make_name'].title()} "
                 f"{top['model_name'].title()} (vehicle {int(top['vehicle_id'])}), down {int(top['drop']):,} {UNIT}. "
                 f"{big} of the drops exceed 10,000 {UNIT}.",
                 "LAG(odometer_reading) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id)",
                 "SELECT vehicle_id, odometer_reading,\n"
                 "       LAG(odometer_reading) OVER (PARTITION BY vehicle_id\n"
                 "                                   ORDER BY test_date, inspection_id) AS previous_reading\n"
                 "FROM   inspection;   -- keep rows where odometer_reading - previous_reading < 0")

    # 2. RANK
    insight_head("2 · Alert rate by make", "Which makes have the highest share of flagged readings? (makes with at least 50 tests)")
    r = rank.assign(name=rank["make_name"].str.title())
    fig = go.Figure(go.Bar(x=r["alerts_per_1000"], y=r["name"], orientation="h", marker_color=NAVY,
                           customdata=r[["flagged", "inspections", "failed_pct"]],
                           hovertemplate="%{y}<br>%{x} alerts per 1,000 tests<br>%{customdata[0]} alerts in %{customdata[1]:,} tests"
                                         "<br>failure rate %{customdata[2]}%<extra></extra>"))
    bar_layout(fig, 330, horizontal=True)
    fig.update_xaxes(title=dict(text="Flagged readings per 1,000 tests", font=dict(size=11, color=SLATE)))
    st.plotly_chart(fig, config=PLOT_CFG, key="ins_rank")
    t = r.iloc[0]
    ties = int((r["alert_rank"] == r["alert_rank"].max()).sum())
    insight_foot(f"{t['name']} has the highest alert rate ({t['alerts_per_1000']:.1f} per 1,000 tests, {int(t['flagged'])} alert in "
                 f"{int(t['inspections']):,} tests). Each make has only 0 to 3 alerts, so the order can change with one more.",
                 "RANK() OVER (ORDER BY flagged / inspections DESC)",
                 "SELECT make_name, flagged / inspections AS alert_rate,\n"
                 "       RANK() OVER (ORDER BY flagged / inspections DESC) AS alert_rank\n"
                 "FROM   make_totals\nWHERE  inspections >= 50;   -- minimum sample size")

    # 3. running total
    insight_head("3 · Growth of the inspection history", "How many inspections are recorded, and how fast does the history grow?")
    m = run.assign(month=pd.to_datetime(run["month_start"]))
    fig = go.Figure(go.Scatter(x=m["month"], y=m["running_total"], mode="lines", line=dict(color=NAVY, width=2),
                               customdata=m["inspections"],
                               hovertemplate="%{x|%b %Y}<br>total %{y:,}<br>%{customdata:,} in the month<extra></extra>"))
    plotly_layout(fig, 280)
    fig.update_yaxes(tickformat=",", rangemode="tozero")
    fig.update_xaxes(tickformat="%b %Y")
    st.plotly_chart(fig, config=PLOT_CFG, key="ins_run")
    total = int(m["running_total"].iloc[-1])
    half = m[m["running_total"] >= total / 2].iloc[0]["month"]
    peak = m.loc[m["inspections"].idxmax()]
    insight_foot(f"{total:,} inspections over {len(m)} months; the running total passes half in {half:%B %Y} and the busiest month is "
                 f"{peak['month']:%B %Y} with {int(peak['inspections']):,} tests.",
                 "SUM(inspections) OVER (ORDER BY month_start)",
                 "SELECT month_start, inspections,\n"
                 "       SUM(inspections) OVER (ORDER BY month_start) AS running_total\n"
                 "FROM   monthly_inspections;")

    # 4. NTILE
    insight_head("4 · Annual mileage quartiles", "How many miles per year does a vehicle drive, and where are the quartile boundaries?")
    q = ntile.assign(label="Quartile " + ntile["quartile"].astype(int).astype(str))
    fig = go.Figure(go.Bar(x=q["label"], y=q["median_miles_year"], marker_color=NAVY,
                           customdata=q[["vehicles", "max_miles_year"]],
                           hovertemplate="%{x}<br>median %{y:,.0f} " + UNIT + " a year<br>%{customdata[0]} vehicles<extra></extra>"))
    bar_layout(fig, 280).update_xaxes(type="category")
    fig.update_yaxes(title=dict(text=f"Median {UNIT} per year", font=dict(size=11, color=SLATE)))
    st.plotly_chart(fig, config=PLOT_CFG, key="ins_ntile")
    c1, c3 = int(ntile.iloc[0]["max_miles_year"]), int(ntile.iloc[2]["max_miles_year"])
    neg = int(ntile["negatives"].sum())
    insight_foot(f"The middle half of the {int(ntile['vehicles'].sum()):,} vehicles drives {c1:,} to {c3:,} {UNIT} a year; "
                 f"{neg} vehicles show a negative annual mileage, a net drop between first and last reading.",
                 "NTILE(4) OVER (ORDER BY miles_per_year)",
                 "SELECT vehicle_id, miles_per_year,\n"
                 "       NTILE(4) OVER (ORDER BY miles_per_year) AS quartile\n"
                 "FROM   vehicle_miles_per_year;")

    # 5. LEAD
    insight_head("5 · Time between tests", "How long is it until the next test of the same vehicle?")
    g = lead[lead["gap_days"] <= 800]
    fig = go.Figure(go.Histogram(x=g["gap_days"], xbins=dict(start=0, end=800, size=20), marker=dict(color=NAVY, line=dict(color=WHITE, width=1)),
                                 hovertemplate="%{x} days<br>%{y:,} tests<extra></extra>"))
    plotly_layout(fig, 280).update_layout(bargap=0)
    fig.update_yaxes(tickformat=",", title=dict(text="Tests", font=dict(size=11, color=SLATE)))
    fig.update_xaxes(title=dict(text="Days to the next test", font=dict(size=11, color=SLATE)))
    st.plotly_chart(fig, config=PLOT_CFG, key="ins_lead")
    gaps = lead["gap_days"].astype(float)
    late = int((gaps > 548).sum())
    insight_foot(f"The typical gap is {int(gaps.median())} days (about a year); {late:,} of {len(gaps):,} gaps are longer than 18 months, "
                 f"up to {int(gaps.max()):,} days, where a rollback has the most room to hide.",
                 "LEAD(test_date) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id)",
                 "SELECT vehicle_id, test_date,\n"
                 "       LEAD(test_date) OVER (PARTITION BY vehicle_id\n"
                 "                             ORDER BY test_date, inspection_id) - test_date AS gap_days\n"
                 "FROM   inspection;")


# ================================================================ navigation
PAGES = {
    "buyer": st.Page(page_buyer, title="Check a vehicle", url_path="buyer", default=True),
    "inspector": st.Page(page_inspector, title="Record inspection", url_path="inspector"),
    "compliance": st.Page(page_compliance, title="Review alerts", url_path="compliance"),
    "audit": st.Page(page_audit, title="Audit log", url_path="audit"),
    "insights": st.Page(page_insights, title="Insights", url_path="insights"),
    "about": st.Page(page_about, title="How it works", url_path="about"),
}
ROLE_PAGES = {"Admin": ["buyer", "inspector", "compliance", "audit", "insights", "about"], "Buyer": ["buyer", "about"],
              "Inspector": ["inspector", "buyer", "audit", "about"], "Compliance officer": ["compliance", "buyer", "audit", "insights", "about"]}

with st.sidebar:
    st.markdown('<div class="tk-side-label">Role</div>', unsafe_allow_html=True)
    role = st.selectbox("Role", ROLES, key="role", label_visibility="collapsed")
    st.markdown('<div class="tk-side-label">Change policy</div>' + rule_html(), unsafe_allow_html=True)
    st.markdown(f'<div class="tk-side-label">Database</div><div class="tk-side-text">Schema {esc(db.settings()["user"])}'
                f'<small>Every write goes through truekm_pkg</small></div>', unsafe_allow_html=True)

nav = st.navigation([PAGES[p] for p in ROLE_PAGES[role]], position="sidebar")
icon_tag = f'<img src="data:image/png;base64,{_b64(icon_img)}" alt="">' if icon_img else ""
conn_html = (f'<span class="dot ok"></span>Connected — <span class="mono">{db.PDB_NAME}</span>' if connected
             else f'<span class="dot down"></span>Disconnected — <span class="mono">{db.PDB_NAME}</span>')
st.markdown(f'<div class="tk-top"><div class="tk-crumb">{icon_tag}<span class="prod">TrueKm</span><span class="sep">/</span>'
            f'<span>{esc(role)}</span><span class="sep">/</span><span class="cur">{esc(nav.title)}</span></div>'
            f'<div class="tk-status">{conn_html}</div></div>', unsafe_allow_html=True)
kpi_row()
try:
    nav.run()
except db.FriendlyDbError as e:
    show_error(e)
except Exception:  # noqa: BLE001  no raw tracebacks in front of the audience
    error_card(None)
st.markdown(f'<div class="tk-foot">TrueKm · Patrick Ndizeye · 20251SEN120 · Group C · {db.PDB_NAME}</div>',
            unsafe_allow_html=True)
