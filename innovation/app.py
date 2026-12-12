# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: Phase VII innovation - Streamlit user interface for TrueKm (buyer check, inspection form, alert review, audit log),
# in the TrueKm brand (assets/brand/). Every database call lives in db.py (bind variables / callproc only).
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
NAVY, TEAL, AMBER, RED, SLATE, LIGHT, WHITE = "#0B1F3A", "#14B8A6", "#F59E0B", "#EF4444", "#64748B", "#F1F5F9", "#FFFFFF"
UNIT = "mi"  # the DfT MOT odometer readings are in miles (TKM_CONFIG MIN/MAX_READING)
EXAMPLE_VID = "543620007"


def _brand(name):
    p = BRAND / name
    return p if p.exists() else None


st.set_page_config(page_title="TrueKm – Verified Mileage", page_icon=str(_brand("favicon.png") or "✅"), layout="wide",
                   initial_sidebar_state="expanded")


@st.cache_data
def _b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def esc(x):
    return html.escape("" if x is None else str(x))


# ================================================================ CSS
st.markdown("""
<style>
.msr { font-family: 'Material Symbols Rounded' !important; font-weight: normal; font-style: normal; line-height: 1;
       letter-spacing: normal; text-transform: none; display: inline-block; white-space: nowrap; direction: ltr;
       -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga'; -webkit-font-smoothing: antialiased; }
/* Streamlit chrome */
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"], [data-testid="stStatusWidget"] { display: none !important; }
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.6rem !important; padding-bottom: 3rem !important; max-width: 1360px; }
[data-testid="stSidebar"] { border-right: 1px solid #E2E8F0; }
[data-testid="stSidebarNav"] a span { font-weight: 500; }
code { color: #0B1F3A !important; background: #F1F5F9 !important; border-radius: 6px; }
/* header */
.tk-header { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .2rem 0 1.1rem 0;
             border-bottom: 1px solid #E2E8F0; margin-bottom: 1.2rem; flex-wrap: wrap; }
.tk-brand { display: flex; align-items: center; gap: 1.1rem; }
.tk-brand img { height: 46px; }
.tk-brand .tk-tag { color: #64748B; font-size: .95rem; border-left: 2px solid #E2E8F0; padding-left: 1.1rem; font-weight: 500; }
.tk-wordmark { font-size: 1.9rem; font-weight: 800; color: #0B1F3A; letter-spacing: -0.02em; }
.tk-wordmark span { color: #14B8A6; }
.tk-conn { display: inline-flex; align-items: center; gap: .5rem; background: #F1F5F9; border: 1px solid #E2E8F0; border-radius: 999px;
           padding: .38rem .9rem; font-size: .82rem; color: #0B1F3A; font-weight: 500; }
.tk-conn code { background: none; color: #0B1F3A; font-size: .8rem; padding: 0; }
.tk-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; box-shadow: 0 0 0 3px rgba(20,184,166,.18); }
.tk-dot.ok { background: #14B8A6; } .tk-dot.down { background: #EF4444; box-shadow: 0 0 0 3px rgba(239,68,68,.18); }
/* page title */
.tk-title { display: flex; align-items: center; gap: .75rem; margin: .4rem 0 .2rem 0; }
.tk-title .msr { font-size: 30px; color: #14B8A6; background: rgba(20,184,166,.12); border-radius: 12px; padding: 8px; }
.tk-title h2 { margin: 0; padding: 0; font-size: 1.55rem; font-weight: 700; color: #0B1F3A; }
.tk-sub { color: #64748B; margin: 0 0 1.1rem 0; font-size: .95rem; }
/* KPI cards */
.tk-kpis { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px; margin-bottom: 1.4rem; }
@media (max-width: 1100px) { .tk-kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 700px)  { .tk-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.tk-kpi { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 14px 16px; display: flex; gap: 12px;
          align-items: center; box-shadow: 0 1px 2px rgba(11,31,58,.04); }
.tk-kpi .msr { font-size: 24px; border-radius: 10px; padding: 9px; }
.tk-kpi .num { font-size: 1.6rem; font-weight: 700; color: #0B1F3A; line-height: 1.1; }
.tk-kpi .cap { font-size: .78rem; color: #64748B; font-weight: 500; }
.ic-navy  { color: #0B1F3A; background: rgba(11,31,58,.08); }
.ic-teal  { color: #0F766E; background: rgba(20,184,166,.14); }
.ic-amber { color: #B45309; background: rgba(245,158,11,.16); }
.ic-red   { color: #DC2626; background: rgba(239,68,68,.13); }
.ic-slate { color: #475569; background: rgba(100,116,139,.13); }
/* generic card */
.tk-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 20px 22px; box-shadow: 0 1px 3px rgba(11,31,58,.05); margin-bottom: 14px; }
.tk-card h4 { margin: 0 0 .4rem 0; font-size: 1rem; font-weight: 700; color: #0B1F3A; }
.tk-h4 { font-size: 1rem; font-weight: 700; color: #0B1F3A; margin: 0 0 .5rem 0; display: flex; align-items: center; gap: .4rem; }
.tk-h4 .msr { color: #14B8A6; font-size: 20px; }
.tk-muted { color: #64748B; font-size: .88rem; }
.tk-section { font-size: .78rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: #64748B; margin: 1.3rem 0 .6rem 0; }
/* pills */
.pill { display: inline-flex; align-items: center; gap: .35rem; border-radius: 999px; padding: .18rem .66rem; font-size: .74rem;
        font-weight: 700; letter-spacing: .02em; white-space: nowrap; }
.pill::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.p-teal { background: rgba(20,184,166,.14); color: #0F766E; } .p-amber { background: rgba(245,158,11,.17); color: #B45309; }
.p-red { background: rgba(239,68,68,.13); color: #DC2626; } .p-slate { background: rgba(100,116,139,.14); color: #475569; }
.p-navy { background: rgba(11,31,58,.09); color: #0B1F3A; }
/* verdict */
.tk-verdict { border-radius: 18px; padding: 22px 24px; color: #0B1F3A; border: 1px solid #E2E8F0; background: #FFFFFF; height: 100%;
              box-shadow: 0 1px 3px rgba(11,31,58,.05); }
.tk-verdict.v-teal { border-top: 6px solid #14B8A6; } .tk-verdict.v-amber { border-top: 6px solid #F59E0B; } .tk-verdict.v-red { border-top: 6px solid #EF4444; }
.tk-badge { display: inline-flex; align-items: center; gap: .6rem; padding: .7rem 1.2rem; border-radius: 12px; font-size: 1.25rem;
            font-weight: 800; letter-spacing: .03em; color: #FFFFFF; }
.tk-badge .msr { font-size: 28px; }
.b-teal { background: #14B8A6; } .b-amber { background: #F59E0B; } .b-red { background: #EF4444; }
.tk-vtitle { font-size: 1.45rem; font-weight: 800; margin: 1rem 0 .1rem 0; color: #0B1F3A; }
.tk-facts { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 10px; margin-top: 1rem; }
.tk-fact { background: #F1F5F9; border-radius: 12px; padding: 10px 12px; }
.tk-fact .k { font-size: .72rem; color: #64748B; font-weight: 600; text-transform: uppercase; letter-spacing: .05em; }
.tk-fact .v { font-size: 1rem; font-weight: 700; color: #0B1F3A; margin-top: 2px; }
.tk-explain { margin-top: 1rem; font-size: .92rem; color: #334155; }
/* tables */
.tk-table-wrap { border: 1px solid #E2E8F0; border-radius: 14px; overflow: auto; background: #FFFFFF; }
.tk-table { width: 100%; border-collapse: collapse; font-size: .88rem; }
.tk-table th { position: sticky; top: 0; background: #F8FAFC; color: #64748B; font-size: .72rem; text-transform: uppercase; letter-spacing: .06em;
               text-align: left; padding: 10px 14px; border-bottom: 1px solid #E2E8F0; font-weight: 700; z-index: 1; }
.tk-table td { padding: 10px 14px; border-bottom: 1px solid #F1F5F9; color: #0B1F3A; vertical-align: middle; }
.tk-table tr:last-child td { border-bottom: none; }
.tk-table tr.row-flag td { background: rgba(245,158,11,.06); }
.tk-table tr.row-fraud td { background: rgba(239,68,68,.06); }
.tk-table td.nowrap, .tk-table td:nth-child(2) { white-space: nowrap; }
.tk-table .num { text-align: right; font-variant-numeric: tabular-nums; }
.tk-down { color: #DC2626; font-weight: 700; } .tk-up { color: #0F766E; font-weight: 600; }
/* result cards */
.tk-result { border-radius: 18px; padding: 22px 24px; border: 1px solid; }
.tk-result.r-teal { background: rgba(20,184,166,.07); border-color: rgba(20,184,166,.45); }
.tk-result.r-amber { background: rgba(245,158,11,.08); border-color: rgba(245,158,11,.5); }
.tk-result.r-red { background: rgba(239,68,68,.06); border-color: rgba(239,68,68,.45); }
.tk-result h3 { margin: 0 0 .8rem 0; font-size: 1.25rem; font-weight: 800; color: #0B1F3A; display: flex; align-items: center; gap: .5rem; padding: 0; }
.tk-result .msg { font-size: 1rem; color: #0B1F3A; margin: .7rem 0; padding: .8rem 1rem; background: #FFFFFF; border-radius: 10px; border: 1px solid #E2E8F0; }
.tk-big { font-size: 2.2rem; font-weight: 800; color: #0B1F3A; line-height: 1.1; }
.tk-kv { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 12px 22px; margin-top: 1rem; }
.tk-kv div .k { font-size: .72rem; color: #64748B; text-transform: uppercase; font-weight: 700; letter-spacing: .05em; }
.tk-kv div .v { font-size: 1.05rem; font-weight: 700; color: #0B1F3A; }
.st-key-buyer_try { margin-top: .8rem; }
.tk-paths { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 14px; }
.tk-paths .tk-card { margin: 0; }
.tk-card p.tk-muted { font-size: .9rem !important; line-height: 1.5; }
.tk-empty { text-align: center; padding: 38px 20px; border: 2px dashed #E2E8F0; border-radius: 16px; color: #64748B; background: #FFFFFF; }
.tk-empty .msr { font-size: 42px; color: #14B8A6; }
.tk-empty .tk-et { color: #0B1F3A; font-size: 1.05rem; font-weight: 700; margin: .4rem 0 .2rem 0; }
.tk-empty b { color: #0B1F3A; }
/* alert cards */
.tk-alert-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: .8rem; }
.tk-alert-head b { font-size: 1.05rem; }
.tk-readings { display: grid; grid-template-columns: 1fr auto 1fr; gap: 10px; align-items: center; }
.tk-reading { border-radius: 12px; padding: 10px 14px; }
.tk-reading.prev { background: #F1F5F9; } .tk-reading.new { background: rgba(245,158,11,.12); }
.tk-reading .k { font-size: .7rem; color: #64748B; text-transform: uppercase; font-weight: 700; letter-spacing: .05em; }
.tk-reading .v { font-size: 1.3rem; font-weight: 800; color: #0B1F3A; font-variant-numeric: tabular-nums; }
.tk-reading .d { font-size: .78rem; color: #64748B; }
.tk-drop { text-align: center; margin: .7rem 0 .9rem 0; }
.tk-drop span { background: rgba(239,68,68,.12); color: #DC2626; font-weight: 800; border-radius: 999px; padding: .3rem .9rem; font-size: .9rem; }
/* sidebar */
.tk-rule { border-radius: 12px; padding: 10px 12px; font-size: .84rem; font-weight: 700; display: flex; gap: .5rem; align-items: center; }
.tk-rule .msr { font-size: 20px; }
.tk-rule small { display: block; font-weight: 500; color: #64748B; font-size: .74rem; }
.tk-rule.ok { background: rgba(20,184,166,.13); color: #0F766E; }
.tk-rule.blocked { background: rgba(239,68,68,.11); color: #DC2626; }
.tk-rule.holiday { background: rgba(245,158,11,.15); color: #B45309; }
.tk-side-label { font-size: .72rem; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: .07em; margin: .9rem 0 .3rem 0; }
/* buttons and inputs */
.stButton > button, .stFormSubmitButton > button { border-radius: 10px; font-weight: 600; padding: .5rem 1rem; }
[class*="st-key-fraud_"] button { background: #EF4444 !important; border-color: #EF4444 !important; color: #FFFFFF !important; }
[class*="st-key-fraud_"] button:hover { background: #DC2626 !important; }
[class*="st-key-typo_"] button { border-color: #14B8A6 !important; color: #0F766E !important; }
.st-key-buyer_search [data-baseweb="input"] { height: 3.25rem; border-radius: 12px; }
.st-key-buyer_search input { font-size: 1.2rem !important; padding-left: 1rem !important; }
.st-key-buyer_go button { height: 3.25rem; font-size: 1.05rem; width: 100%; white-space: nowrap; }
.tk-mini { display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; margin: .5rem 0 .3rem 0; }
[data-testid="stForm"] { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 1.4rem 1.5rem; box-shadow: 0 1px 3px rgba(11,31,58,.05); }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px; }
.tk-arch { display: flex; align-items: stretch; gap: 6px; margin: .6rem 0 1rem 0; }
.tk-arch .box { flex: 1 1 0; min-width: 0; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 14px; text-align: center; }
.tk-arch .box .msr { font-size: 28px; color: #14B8A6; }
.tk-arch .box b { display: block; color: #0B1F3A; margin-top: 4px; } .tk-arch .box span.t { font-size: .78rem; color: #64748B; }
.tk-arch .arrow { align-self: center; color: #64748B; font-size: 22px; }
.tk-foot { color: #94A3B8; font-size: .78rem; margin-top: 2.5rem; border-top: 1px solid #E2E8F0; padding-top: .8rem; }
</style>
""", unsafe_allow_html=True)


# ================================================================ helpers
STATUS_KIND = {"VERIFIED": "teal", "FLAGGED": "amber", "OPEN": "amber", "CLOSED_TYPO": "slate", "CONFIRMED_FRAUD": "red",
               "ALLOWED": "teal", "DENIED": "red", "WEEKDAY": "red", "HOLIDAY": "amber"}
LABEL = {"CLOSED_TYPO": "CLOSED · TYPO", "CONFIRMED_FRAUD": "CONFIRMED FRAUD"}


def pill(text, kind=None):
    if text is None or (isinstance(text, float) and pd.isna(text)) or text == "":
        return '<span class="tk-muted">–</span>'
    kind = kind or STATUS_KIND.get(str(text), "navy")
    return f'<span class="pill p-{kind}">{esc(LABEL.get(str(text), text))}</span>'


def icon(name, cls=""):
    return f'<span class="msr {cls}">{name}</span>'


def miles(n):
    return "–" if n is None or pd.isna(n) else f"{int(n):,} {UNIT}"


def fmt_date(d):
    return "–" if d is None or pd.isna(d) else pd.Timestamp(d).strftime("%d %b %Y")


def page_title(icon_name, title, sub):
    st.markdown(f'<div class="tk-title">{icon(icon_name)}<h2>{esc(title)}</h2></div><p class="tk-sub">{sub}</p>',
                unsafe_allow_html=True)


def html_table(df, row_class=None, max_height=None):
    """df holds ready-made HTML cell strings (escape plain values before)."""
    head = "".join(f"<th class='{'num' if c.startswith('#') else ''}'>{c.lstrip('#')}</th>" for c in df.columns)
    rows = []
    for i, r in df.iterrows():
        cls = row_class(i) if row_class else ""
        cells = "".join(f"<td class='{'num' if c.startswith('#') else ''}'>{r[c]}</td>" for c in df.columns)
        rows.append(f"<tr class='{cls}'>{cells}</tr>")
    style = f"max-height:{max_height}px" if max_height else ""
    st.markdown(f"<div class='tk-table-wrap' style='{style}'><table class='tk-table'><thead><tr>{head}</tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table></div>", unsafe_allow_html=True)


def empty_state(icon_name, title, text):
    st.markdown(f'<div class="tk-empty">{icon(icon_name)}<div class="tk-et">{esc(title)}</div>{text}</div>', unsafe_allow_html=True)


def error_card(err, title="Something went wrong"):
    """Clear message instead of a stack trace. ORA-20xxx text is the PL/SQL / trigger business rule."""
    if isinstance(err, db.FriendlyDbError):
        code = f'<span class="pill p-red">ORA-{err.code}</span>' if err.code else ""
        msg = err.message
    else:
        code, msg = "", "Unexpected error in the app. Please try again."
    st.markdown(f'<div class="tk-result r-red"><h3>{icon("error", "")} {esc(title)} {code}</h3>'
                f'<div class="msg">{esc(msg)}</div></div>', unsafe_allow_html=True)


def show_error(err):
    """Kept for smoke_test_rule.py: same business-rule message format as before, inside a branded card."""
    if isinstance(err, db.FriendlyDbError) and err.code and 20000 <= err.code <= 20999:
        error_card(err, "Business rule")
    else:
        error_card(err, "Database error")


def plotly_layout(fig, height):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor=WHITE, plot_bgcolor=WHITE,
                      font=dict(family="Inter, -apple-system, Helvetica, Arial, sans-serif", color=NAVY, size=13),
                      hoverlabel=dict(bgcolor=WHITE, bordercolor="#E2E8F0", font=dict(color=NAVY, size=13)),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0", tickfont=dict(color=SLATE))
    fig.update_yaxes(gridcolor="#EEF2F6", zeroline=False, tickfont=dict(color=SLATE))
    return fig


PLOT_CFG = {"displayModeBar": False, "responsive": True}


@st.cache_data(ttl=20, show_spinner=False)
def cached_status():
    """(connected, rule reason, day label) for the header pill and the sidebar badge, refreshed every 20 s."""
    if not db.ping():
        return False, None, None
    try:
        reason, day = db.rule_status()
        return True, reason, day
    except db.FriendlyDbError:
        return True, "UNKNOWN", None


# ================================================================ header, sidebar
connected, rule_reason, rule_day = cached_status()
logo = _brand("truekm_logo.png")
brand_html = (f'<img src="data:image/png;base64,{_b64(logo)}" alt="TrueKm">' if logo
              else '<div class="tk-wordmark">True<span>Km</span></div>')
conn_html = (f'<span class="tk-conn"><span class="tk-dot ok"></span>Connected · <code>{db.PDB_NAME}</code></span>' if connected
             else f'<span class="tk-conn"><span class="tk-dot down"></span>Disconnected · <code>{db.PDB_NAME}</code></span>')
st.markdown(f'<div class="tk-header"><div class="tk-brand">{brand_html}<div class="tk-tag">Verified vehicle mileage · '
            f'Odometer fraud detection</div></div>{conn_html}</div>', unsafe_allow_html=True)

if logo:
    st.logo(str(logo), size="large", icon_image=str(_brand("truekm_icon.png") or logo))

ROLES = ["Admin", "Buyer", "Inspector", "Compliance officer"]


def rule_badge():
    if rule_reason is None and connected:
        return (f'<div class="tk-rule ok">{icon("event_available")}<div>Changes ALLOWED today (weekend)'
                f'<small>{esc(rule_day)} · truekm_security_pkg</small></div></div>')
    if rule_reason == "HOLIDAY":
        return (f'<div class="tk-rule holiday">{icon("event_busy")}<div>Changes BLOCKED today (holiday)'
                f'<small>{esc(rule_day)} · truekm_security_pkg</small></div></div>')
    if rule_reason == "WEEKDAY":
        return (f'<div class="tk-rule blocked">{icon("block")}<div>Changes BLOCKED today (weekday)'
                f'<small>{esc(rule_day)} · truekm_security_pkg</small></div></div>')
    return f'<div class="tk-rule blocked">{icon("cloud_off")}<div>Rule status unavailable<small>database not reachable</small></div></div>'


# ================================================================ KPI row
def kpi_row():
    try:
        k = db.kpis()
    except db.FriendlyDbError as e:
        error_card(e, "Cannot reach the TrueKm database")
        st.markdown('<p class="tk-muted">Start Oracle (<code>docker start oracle-xe</code>) and set <code>TKM_DB_PASSWORD</code>, '
                    'then reload this page.</p>', unsafe_allow_html=True)
        st.stop()
    cards = [("fact_check", "ic-navy", f"{int(k['inspections']):,}", "Inspections"),
             ("directions_car", "ic-teal", f"{int(k['vehicles']):,}", "Vehicles"),
             ("notifications_active", "ic-amber", f"{int(k['open_alerts']):,}", "Open alerts"),
             ("gpp_bad", "ic-red", f"{int(k['confirmed_frauds']):,}", "Confirmed frauds"),
             ("block", "ic-slate", f"{int(k['denied_today']):,}", "Denied today")]
    st.markdown('<div class="tk-kpis">' + "".join(
        f'<div class="tk-kpi">{icon(i, c)}<div><div class="num">{n}</div><div class="cap">{cap}</div></div></div>'
        for i, c, n, cap in cards) + "</div>", unsafe_allow_html=True)


# ================================================================ 1. buyer
def verdict_of(hist):
    alerts = set(hist["alert_status"].dropna())
    if "CONFIRMED_FRAUD" in alerts:
        return "red", "gpp_bad", "ODOMETER FRAUD CONFIRMED", \
            "A compliance officer confirmed that this odometer was rolled back. Do not rely on the displayed mileage."
    if "OPEN" in alerts:
        return "amber", "warning", "ROLLBACK SUSPECTED – UNDER REVIEW", \
            "A reading lower than an earlier one was recorded. The alert is open and is being reviewed by compliance."
    return "teal", "verified", "MILEAGE VERIFIED", \
        "Every recorded reading is at least as high as the one before it. No unresolved rollback signs."


def risk_gauge(score, level):
    color = RED if level == "HIGH" else AMBER if level == "MEDIUM" else TEAL
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score, number=dict(suffix=" / 100", font=dict(size=34, color=NAVY)),
        title=dict(text=f"Rollback risk · <b style='color:{color}'>{esc(level)}</b>", font=dict(size=15, color=SLATE)),
        gauge=dict(axis=dict(range=[0, 100], tickvals=[0, 20, 50, 100], tickfont=dict(color=SLATE, size=11)),
                   bar=dict(color=NAVY, thickness=0.28), bgcolor=WHITE, borderwidth=0,
                   steps=[dict(range=[0, 20], color="rgba(20,184,166,.28)"), dict(range=[20, 50], color="rgba(245,158,11,.32)"),
                          dict(range=[50, 100], color="rgba(239,68,68,.28)")],
                   threshold=dict(line=dict(color=color, width=5), thickness=0.9, value=score))))
    plotly_layout(fig, 270).update_layout(margin=dict(l=30, r=30, t=60, b=5))
    return fig


def mileage_chart(hist):
    d = hist.dropna(subset=["odometer_reading"]).copy()
    d["test_date"] = pd.to_datetime(d["test_date"])
    d["drop"] = d["previous_reading"] - d["odometer_reading"]
    d["hover"] = [
        f"<b>{fmt_date(r.test_date)}</b><br>Inspection {int(r.inspection_id)} · {esc(r.test_type_name)}<br>"
        f"Reading <b>{miles(r.odometer_reading)}</b><br>Status {esc(r.inspection_status)}"
        + (f"<br><span style='color:{RED}'><b>Drop −{int(r.drop):,} {UNIT}</b> from {miles(r.previous_reading)}</span>"
           if r.inspection_status == "FLAGGED" and pd.notna(r.drop) else "")
        for r in d.itertuples()]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["test_date"], y=d["odometer_reading"], mode="lines", line=dict(color=NAVY, width=3, shape="linear"),
                             hoverinfo="skip", showlegend=False))
    ok = d[d["inspection_status"] != "FLAGGED"]
    fig.add_trace(go.Scatter(x=ok["test_date"], y=ok["odometer_reading"], mode="markers", name="Verified reading",
                             marker=dict(size=12, color=TEAL, line=dict(color=WHITE, width=2)),
                             hovertext=ok["hover"], hoverinfo="text"))
    fl = d[d["inspection_status"] == "FLAGGED"]
    for idx in fl.index:  # the drop itself in red: segment from the reading before to the flagged one
        pos = d.index.get_loc(idx)
        if pos > 0:
            seg = d.iloc[[pos - 1, pos]]
            fig.add_trace(go.Scatter(x=seg["test_date"], y=seg["odometer_reading"], mode="lines", hoverinfo="skip",
                                     showlegend=False, line=dict(color=RED, width=4, dash="dot")))
    if not fl.empty:
        fraud = fl["alert_status"].eq("CONFIRMED_FRAUD")
        fig.add_trace(go.Scatter(x=fl["test_date"], y=fl["odometer_reading"], mode="markers", name="Flagged (rollback)",
                                 marker=dict(size=24, color=[RED if f else AMBER for f in fraud], symbol="diamond",
                                             line=dict(color=WHITE, width=3)),
                                 hovertext=fl["hover"], hoverinfo="text"))
        for r in fl.itertuples():
            if pd.notna(r.drop):
                fig.add_annotation(x=r.test_date, y=r.odometer_reading, text=f"<b>−{int(r.drop):,} {UNIT}</b>", showarrow=True,
                                   arrowhead=2, arrowsize=1.2, arrowwidth=2, arrowcolor=RED, ax=-90, ay=-55,
                                   font=dict(color=WHITE, size=15), bgcolor=RED, borderpad=6, bordercolor=RED)
    fig.update_yaxes(title=f"Odometer ({UNIT})", tickformat=",", rangemode="tozero")
    fig.update_xaxes(title=None)
    return plotly_layout(fig, 380)


def history_table(hist):
    h = hist.copy()
    h["change"] = h["odometer_reading"] - h["previous_reading"]
    out = pd.DataFrame({
        "Date": [fmt_date(x) for x in h["test_date"]],
        "#Inspection": h["inspection_id"].map(lambda x: f"{int(x)}"),
        "Test": h["test_type_name"].map(esc),
        "Outcome": h["outcome_name"].map(esc),
        "#Reading": h["odometer_reading"].map(miles),
        "#Change": [("–" if pd.isna(c) else f"<span class='tk-down'>−{int(-c):,}</span>" if c < 0 else f"<span class='tk-up'>+{int(c):,}</span>")
                    for c in h["change"]],
        "Status": h["inspection_status"].map(pill),
        "Alert": [pill(s) + (f" <span class='tk-muted'>#{int(a)}</span>" if pd.notna(a) else "")
                  if pd.notna(a) else pill(None) for a, s in zip(h["alert_id"], h["alert_status"])],
    })
    flags = list(h["inspection_status"])
    frauds = list(h["alert_status"])
    html_table(out, row_class=lambda i: "row-fraud" if frauds[i] == "CONFIRMED_FRAUD" else "row-flag" if flags[i] == "FLAGGED" else "")


def page_buyer():
    page_title("travel_explore", "Check a vehicle", "Enter a vehicle ID to see its verified mileage history. Read-only: nothing is changed.")
    if "buyer_search" not in st.session_state:
        st.session_state["buyer_search"] = st.query_params.get("vid", "")
    c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
    vid_text = c1.text_input("Vehicle ID", key="buyer_search", placeholder=f"e.g. {EXAMPLE_VID}  (DfT vehicle id or TrueKm vehicle id)",
                             label_visibility="collapsed")
    c2.button("Check vehicle", type="primary", key="buyer_go", icon=":material/search:")
    vid_text = (vid_text or "").strip()
    if not vid_text:
        empty_state("directions_car", "Which vehicle are you buying?",
                    f"Type the vehicle ID from the seller's documents. Try <code>{EXAMPLE_VID}</code>: a Ford Transit with a suspicious drop.")
        _, mid, _ = st.columns([2, 1, 2])
        if mid.button(f"Try {EXAMPLE_VID}", key="buyer_try", width="stretch"):
            st.session_state["buyer_search"] = EXAMPLE_VID
            st.rerun()
        return
    if not vid_text.isdigit() or len(vid_text) > 12:
        st.markdown(f'<div class="tk-result r-amber"><h3>{icon("edit")} Check the vehicle ID</h3>'
                    f'A vehicle ID is a whole number, for example <code>{EXAMPLE_VID}</code>.</div>', unsafe_allow_html=True)
        return
    try:
        found = db.resolve_vehicle(int(vid_text))
        if not found:
            empty_state("search_off", f"No vehicle with ID {vid_text}",
                        "Check the number, or try the DfT vehicle id printed on the MOT certificate.")
            return
        vid, how = found
        hist, score, level, last = db.vehicle_report(vid)
        info = db.vehicle_info(vid)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    kind, vicon, vtext, vexplain = verdict_of(hist)
    r = info.iloc[0] if not info.empty else None
    title = f"{r['make_name']} {r['model_name']}".title() if r is not None else f"Vehicle {vid}"
    facts = [("Make", r["make_name"].title() if r is not None else "–"), ("Model", r["model_name"].title() if r is not None else "–"),
             ("Fuel", r["fuel_type_name"].title() if r is not None else "–"),
             ("First use", fmt_date(r["first_use_date"]) if r is not None else "–"),
             ("Inspections", f"{len(hist)}"), ("Last valid reading", miles(last))]
    left, right = st.columns([3, 2], gap="medium")
    with left:
        st.markdown(
            f'<div class="tk-verdict v-{kind}"><span class="tk-badge b-{kind}">{icon(vicon)} {esc(vtext)}</span>'
            f'<div class="tk-vtitle">{esc(title)}</div><div class="tk-muted">Vehicle ID {esc(vid_text)} · TrueKm id {vid} '
            f'(matched on {esc(how)})</div><div class="tk-facts">'
            + "".join(f'<div class="tk-fact"><div class="k">{k}</div><div class="v">{esc(v)}</div></div>' for k, v in facts)
            + f'</div><div class="tk-explain">{esc(vexplain)}</div></div>', unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            st.plotly_chart(risk_gauge(score, level), config=PLOT_CFG, key="gauge")
            n_open = int(hist["alert_status"].eq("OPEN").sum())
            n_fraud = int(hist["alert_status"].eq("CONFIRMED_FRAUD").sum())
            n_flag = int(hist["inspection_status"].eq("FLAGGED").sum())
            st.markdown(f'<div class="tk-mini">{pill(f"{n_flag} flagged reading(s)", "amber" if n_flag else "teal")}'
                        f'{pill(f"{n_open} open alert(s)", "amber" if n_open else "slate")}'
                        f'{pill(f"{n_fraud} confirmed fraud", "red" if n_fraud else "slate")}</div>', unsafe_allow_html=True)
            st.markdown('<div class="tk-muted" style="text-align:center;margin-top:-6px">Score from <code>truekm_pkg</code>: '
                        '25 per open alert, 50 per confirmed fraud. 20+ = MEDIUM, 50+ = HIGH.</div>', unsafe_allow_html=True)
    st.markdown('<div class="tk-section">Mileage over time</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.plotly_chart(mileage_chart(hist), config=PLOT_CFG, key="mileage")
    st.markdown('<div class="tk-section">Inspection history</div>', unsafe_allow_html=True)
    history_table(hist)


# ================================================================ 2. inspector
def next_monday(d):
    return d + dt.timedelta(days=(7 - d.weekday()) % 7 or 7)


def page_inspector():
    page_title("assignment_add", "Record an inspection",
               "Calls <code>truekm_pkg.record_inspection</code>. The database decides VERIFIED or FLAGGED, and the Phase VI triggers "
               "decide whether a change is allowed today.")
    try:
        types, outcomes = db.lookups()
        inspectors = db.users("INSPECTOR")
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if inspectors.empty:
        empty_state("person_off", "No active inspector", "Add an active INSPECTOR user in APP_USER to record inspections.")
        return
    tnames = dict(zip(types["test_type_code"], types["test_type_name"]))
    onames = dict(zip(outcomes["test_outcome_code"], outcomes["outcome_name"]))
    unames = dict(zip(inspectors["user_id"], inspectors["username"]))
    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.form("record_form", border=False):
            st.markdown("<div class='tk-h4' style='font-size:1.15rem;margin-bottom:.8rem'>Inspection details</div>", unsafe_allow_html=True)
            a, b = st.columns(2)
            vid_in = a.text_input("Vehicle ID", value=EXAMPLE_VID, placeholder=f"e.g. {EXAMPLE_VID}",
                                  help="DfT vehicle id or TrueKm vehicle id (whole number).")
            tdate = b.date_input("Test date", value=dt.date.today(), max_value=dt.date.today(), format="DD/MM/YYYY",
                                 help="Cannot be in the future.")
            c, d = st.columns(2)
            tlist = list(tnames)
            ttype = c.selectbox("Test type", tlist, index=tlist.index("NT") if "NT" in tlist else 0,
                                format_func=lambda x: f"{tnames[x]} ({x})")
            olist = list(onames)
            outc = d.selectbox("Outcome", olist, index=olist.index("P") if "P" in olist else 0,
                               format_func=lambda x: f"{onames[x]} ({x})")
            e1, e2, e3 = st.columns(3)
            reading = e1.number_input(f"Odometer reading ({UNIT})", min_value=0, max_value=999999, value=5000, step=100,
                                      help="0 – 999,999. Lower than the previous valid reading ⇒ FLAGGED.")
            tclass = e2.number_input("Test class", min_value=1, max_value=99, value=4, step=1, help="MOT class, e.g. 4 = cars and vans.")
            postcode = e3.text_input("Postcode area", value="AB", max_chars=2, help="1–2 letters, e.g. AB, B, SW.")
            who = st.selectbox("Recorded by", list(unames), format_func=lambda x: unames[x])
            with st.expander("Demo options", icon=":material/science:"):
                rehearse = st.toggle("Rehearsal: roll back after showing the result (nothing is kept)", value=False)
                simulate = st.toggle(f"Simulate a weekday (test clock → {next_monday(dt.date.today()):%a %d %b})", value=False,
                                     help="Sets truekm_security_pkg's session test clock for this one call, so the real "
                                          "trigger denial can be shown on a weekend.")
            go_btn = st.form_submit_button("Record inspection", type="primary", icon=":material/save:", width="stretch")
    with right:
        if not go_btn:
            st.session_state.setdefault("insp_result", None)
        else:
            st.session_state["insp_result"] = submit_inspection(vid_in, ttype, outc, tdate, tclass, reading, postcode, who,
                                                                rehearse, simulate)
        res = st.session_state.get("insp_result")
        if res is None:
            empty_state("fact_check", "The result appears here",
                        "Fill in the form and press <b>Record inspection</b>. A reading lower than the vehicle's last valid "
                        "reading is FLAGGED and opens an odometer alert automatically.")
        else:
            render_inspection_result(res)


def submit_inspection(vid_in, ttype, outc, tdate, tclass, reading, postcode, who, rehearse, simulate):
    vid_in, postcode = (vid_in or "").strip(), (postcode or "").strip().upper()
    if not vid_in.isdigit():
        return {"kind": "invalid", "msg": "Vehicle ID must be a whole number, e.g. 543620007."}
    if not (postcode.isalpha() and 1 <= len(postcode) <= 2):
        return {"kind": "invalid", "msg": "Postcode area must be 1 or 2 letters, e.g. AB."}
    try:
        found = db.resolve_vehicle(int(vid_in))
        if not found:
            return {"kind": "invalid", "msg": f"No vehicle with ID {vid_in}."}
        clock = next_monday(dt.date.today()) if simulate else None
        iid, status, alert = db.record_inspection(found[0], ttype, outc, tdate, int(tclass), int(reading), postcode, int(who),
                                                  commit=not rehearse, clock=clock)
        st.toast(f"Inspection {iid} recorded: {status}" + (" (rehearsal, rolled back)" if rehearse else ""),
                 icon=":material/check_circle:" if status == "VERIFIED" else ":material/warning:")
        return {"kind": "ok", "iid": iid, "status": status, "alert": alert, "reading": int(reading), "vid": vid_in,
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
        st.markdown(f'<div class="tk-result r-amber"><h3>{icon("edit_note")} Please check the form</h3>'
                    f'<div class="msg">{esc(res["msg"])}</div></div>', unsafe_allow_html=True)
    elif res["kind"] == "error":
        show_error(res["err"])
    elif res["kind"] == "denied":
        aud = f"audit entry <b>#{res['audit_id']}</b>" if res["audit_id"] else "the audit log"
        st.markdown(f'<div class="tk-result r-red"><h3>{icon("block")} Blocked by TrueKm rule</h3>'
                    f'<span class="pill p-red">ORA-{res["code"]}</span> <span class="pill p-red">DENIED</span>'
                    f'<div class="msg">{esc(res["msg"])}</div>'
                    f'<div class="tk-muted">{icon("history_edu")} Nothing was saved. The attempt was written to '
                    f'<code>AUDIT_LOG</code> as DENIED ({aud}), see the Audit log page.</div></div>', unsafe_allow_html=True)
    else:
        flagged = res["status"] == "FLAGGED"
        kind = "amber" if flagged else "teal"
        head = "Rollback detected" if flagged else "Inspection recorded"
        kv = [("Inspection id", f"#{res['iid']}"), ("Vehicle", res["vid"]), ("Reading", miles(res["reading"]))]
        extra = ""
        if flagged and res["alert"]:
            aid, ast, prev, pdate = res["alert"]
            kv.append(("Alert id", f"#{int(aid)}"))
            extra = (f'<div class="msg">Odometer alert <b>#{int(aid)}</b> opened ({esc(ast)}): previous valid reading '
                     f'<b>{miles(prev)}</b> on {fmt_date(pdate)}, new reading <b>{miles(res["reading"])}</b> '
                     f'<span class="tk-down">(−{int(prev) - res["reading"]:,} {UNIT})</span>.</div>')
        note = ('<div class="tk-muted">Rehearsal mode: the transaction was rolled back, nothing was kept.</div>' if res["rehearse"]
                else '<div class="tk-muted">Committed. The buyer report and the KPIs now include it.</div>')
        st.markdown(f'<div class="tk-result r-{kind}"><h3>{icon("check_circle" if not flagged else "warning")} {head}</h3>'
                    f'<span class="tk-badge b-{kind}">{icon("verified" if not flagged else "flag")} {res["status"]}</span>'
                    f'<div class="tk-kv">' + "".join(f'<div><div class="k">{k}</div><div class="v">{esc(v)}</div></div>' for k, v in kv)
                    + f'</div>{extra}{note}</div>', unsafe_allow_html=True)


# ================================================================ 3. compliance
def alert_card_html(r, decided=None):
    right = pill(decided) if decided else pill("OPEN")
    return (f'<div class="tk-alert-head"><div><b>Alert #{int(r.alert_id)}</b> <span class="tk-muted">· vehicle {int(r.vehicle_id)}'
            f' · raised {fmt_date(r.created_at)}</span></div>{right}</div>'
            f'<div class="tk-readings"><div class="tk-reading prev"><div class="k">Previous reading</div>'
            f'<div class="v">{miles(r.prev_reading)}</div><div class="d">{fmt_date(r.prev_date)} · insp. {int(r.prev_inspection)}</div></div>'
            f'<div class="msr" style="font-size:26px;color:{SLATE}">arrow_forward</div>'
            f'<div class="tk-reading new"><div class="k">New reading (flagged)</div><div class="v">{miles(r.flagged_reading)}</div>'
            f'<div class="d">{fmt_date(r.flagged_date)} · insp. {int(r.flagged_inspection)}</div></div></div>'
            f'<div class="tk-drop"><span>▼ −{int(r.drop_km):,} {UNIT}</span></div>')


def page_compliance():
    page_title("policy", "Review odometer alerts",
               "Each alert pairs a reading with the higher one before it. Decide with <code>truekm_pkg.review_alert</code>.")
    try:
        officers = db.users("COMPLIANCE_OFFICER")
        oa = db.open_alerts()
    except db.FriendlyDbError as e:
        show_error(e)
        return
    decided = st.session_state.setdefault("decisions", {})
    t1, t2 = st.columns([2, 3], vertical_alignment="bottom")
    if officers.empty:
        empty_state("person_off", "No active compliance officer", "Add an active COMPLIANCE_OFFICER user in APP_USER.")
        return
    onames = dict(zip(officers["user_id"], officers["username"]))
    off = t1.selectbox("Reviewing as", list(onames), format_func=lambda x: onames[x])
    rehearse = t2.toggle("Rehearsal: roll back each decision (nothing is kept)", value=False, key="cmp_rehearse")
    tab_open, tab_typo, tab_fraud = st.tabs([f"Open ({len(oa)})", "Closed as typo", "Confirmed fraud"])
    with tab_open:
        if oa.empty:
            empty_state("task_alt", "All clear", "There are no open odometer alerts. New ones appear when an inspection is FLAGGED.")
        cols = st.columns(2, gap="medium")
        for i, r in enumerate(oa.itertuples()):
            aid = int(r.alert_id)
            with cols[i % 2].container(border=True):
                st.markdown(alert_card_html(r, decided.get(aid)), unsafe_allow_html=True)
                if aid in decided:
                    st.markdown(f'<div class="tk-muted" style="text-align:center;margin-top:.6rem">Decision recorded: '
                                f'{pill(decided[aid])} (rehearsal, rolled back)</div>', unsafe_allow_html=True)
                    continue
                b1, b2 = st.columns(2)
                typo = b1.button("Close as typo", key=f"typo_{aid}", icon=":material/edit_note:", width="stretch")
                fraud = b2.button("Confirm fraud", key=f"fraud_{aid}", icon=":material/gpp_bad:", width="stretch")
                if typo or fraud:
                    decision = "CLOSED_TYPO" if typo else "CONFIRMED_FRAUD"
                    try:
                        res = db.review_alert(aid, decision, int(off), commit=not rehearse)
                        st.toast(f"Alert {aid} is now {res}" + (" (rehearsal)" if rehearse else ""),
                                 icon=":material/gpp_bad:" if res == "CONFIRMED_FRAUD" else ":material/check_circle:")
                        if rehearse:
                            decided[aid] = res
                        st.session_state["last_decision"] = (aid, res, rehearse)
                        st.rerun()
                    except db.FriendlyDbError as e:
                        show_error(e)
    last = st.session_state.get("last_decision")
    if last and not last[2]:
        st.markdown(f'<div class="tk-result r-teal" style="margin-top:.8rem"><h3>{icon("task_alt")} Alert #{last[0]} decided</h3>'
                    f'New status {pill(last[1])}. It moved to the matching tab.</div>', unsafe_allow_html=True)
    for tab, status in ((tab_typo, "CLOSED_TYPO"), (tab_fraud, "CONFIRMED_FRAUD")):
        with tab:
            try:
                df = db.alerts_by_status(status)
            except db.FriendlyDbError as e:
                show_error(e)
                continue
            if df.empty:
                empty_state("inbox", "Nothing here yet", f"Alerts decided as {LABEL[status]} will be listed here.")
                continue
            cols = st.columns(2, gap="medium")
            for i, r in enumerate(df.itertuples()):
                with cols[i % 2].container(border=True):
                    st.markdown(alert_card_html(r, status), unsafe_allow_html=True)


# ================================================================ 4. audit
def page_audit():
    page_title("shield_lock", "Audit log",
               "Every change attempt on the protected tables, written by the Phase VI triggers, ALLOWED or DENIED.")
    try:
        log = db.audit_log(5000)
    except db.FriendlyDbError as e:
        show_error(e)
        return
    if log.empty:
        empty_state("history", "The audit log is empty so far", "Record an inspection or review an alert to create the first entries.")
        return
    log["username"] = log["username"].fillna("unknown")
    f1, f2, f3, f4 = st.columns([2, 2, 2, 1], vertical_alignment="bottom")
    res_f = f1.multiselect("Result", ["ALLOWED", "DENIED"], placeholder="All results")
    tab_f = f2.multiselect("Table", sorted(log["table_name"].dropna().unique()), placeholder="All tables")
    usr_f = f3.multiselect("User", sorted(log["username"].unique()), placeholder="All users")
    f4.button("Refresh", icon=":material/refresh:", width="stretch", key="audit_refresh")
    v = log
    if res_f:
        v = v[v["result"].isin(res_f)]
    if tab_f:
        v = v[v["table_name"].isin(tab_f)]
    if usr_f:
        v = v[v["username"].isin(usr_f)]
    if v.empty:
        empty_state("filter_alt_off", "No entries match these filters", "Clear a filter to see more attempts.")
        return
    n_all, n_den = len(v), int((v["result"] == "DENIED").sum())
    c1, c2, c3 = st.columns([1.1, 1.6, 1.6], gap="medium")
    with c1.container(border=True):
        fig = go.Figure(go.Pie(labels=["ALLOWED", "DENIED"], values=[n_all - n_den, n_den], hole=.68, sort=False,
                               marker=dict(colors=[TEAL, RED], line=dict(color=WHITE, width=3)), textinfo="none",
                               hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>"))
        fig.add_annotation(text=f"<b>{n_all:,}</b><br><span style='font-size:12px;color:{SLATE}'>attempts</span>", showarrow=False,
                           font=dict(size=24, color=NAVY))
        plotly_layout(fig, 260).update_layout(title=dict(text="Allowed vs denied", font=dict(size=14)), showlegend=True,
                                              legend=dict(y=-0.08, yanchor="top", x=.5, xanchor="center"))
        st.plotly_chart(fig, config=PLOT_CFG, key="donut")
    with c2.container(border=True):
        byu = v.groupby(["username", "result"]).size().unstack(fill_value=0).reindex(columns=["ALLOWED", "DENIED"], fill_value=0)
        byu = byu.loc[byu.sum(axis=1).sort_values().index]
        fig = go.Figure([go.Bar(y=byu.index, x=byu[c], name=c, orientation="h", marker_color=TEAL if c == "ALLOWED" else RED,
                                hovertemplate="%{y}: %{x:,} " + c + "<extra></extra>") for c in byu.columns])
        plotly_layout(fig, 260).update_layout(barmode="stack", title=dict(text="By user", font=dict(size=14)), bargap=.35,
                                              legend=dict(traceorder="normal", y=-0.2, yanchor="top", x=.5, xanchor="center"))
        fig.update_xaxes(showgrid=True, gridcolor="#EEF2F6"); fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, config=PLOT_CFG, key="byuser")
    with c3.container(border=True):
        v2 = v.assign(day=pd.to_datetime(v["action_date"]).dt.strftime("%a %d %b"), d=pd.to_datetime(v["action_date"]).dt.normalize())
        byd = v2.groupby(["d", "day", "result"]).size().unstack(fill_value=0).reindex(columns=["ALLOWED", "DENIED"], fill_value=0)
        byd = byd.sort_index()
        days = [x[1] for x in byd.index]
        fig = go.Figure([go.Bar(x=days, y=byd[c], name=c, marker_color=TEAL if c == "ALLOWED" else RED,
                                hovertemplate="%{x}: %{y:,} " + c + "<extra></extra>") for c in byd.columns])
        plotly_layout(fig, 260).update_layout(barmode="stack", title=dict(text="By day (effective date)", font=dict(size=14)), bargap=.45,
                                              legend=dict(traceorder="normal", y=-0.2, yanchor="top", x=.5, xanchor="center"))
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, config=PLOT_CFG, key="byday")
    shown = v.head(300)
    st.markdown(f'<div class="tk-section">Latest attempts · showing {len(shown):,} of {len(v):,}</div>', unsafe_allow_html=True)
    out = pd.DataFrame({
        "#ID": shown["audit_id"].map(lambda x: f"{int(x)}"),
        "When": pd.to_datetime(shown["action_date"]).dt.strftime("%Y-%m-%d %H:%M"),
        "User": shown["username"].map(esc),
        "Table": shown["table_name"].map(lambda x: f"<code>{esc(x)}</code>"),
        "Operation": shown["operation"].map(esc),
        "Result": shown["result"].map(pill),
        "Reason": shown["reason"].map(lambda x: pill(x) if isinstance(x, str) and x in STATUS_KIND else esc(x) if isinstance(x, str) else "–"),
        "Detail": shown["detail"].map(lambda x: f"<span class='tk-muted'>{esc(x)}</span>" if isinstance(x, str) else "–"),
    }).reset_index(drop=True)
    html_table(out, max_height=520)


# ================================================================ 5. about
def page_about():
    page_title("info", "How TrueKm works", "From the open MOT dataset to a verified mileage report, with the rules kept in the database.")
    steps = [("cloud_download", "DfT MOT data", "anonymised test results"), ("database", "Oracle 21c PDB", "staging → clean → 3NF"),
             ("functions", "truekm_pkg", "record · review · report"), ("bolt", "Triggers", "rollback flag · weekday rule"),
             ("shield_lock", "AUDIT_LOG", "ALLOWED / DENIED"), ("web", "This app", "Streamlit + python-oracledb")]
    st.markdown('<div class="tk-arch">' + '<div class="arrow msr">arrow_forward</div>'.join(
        f'<div class="box">{icon(i)}<b>{t}</b><span class="t">{s}</span></div>' for i, t, s in steps) + "</div>",
        unsafe_allow_html=True)
    st.markdown('<div class="tk-section">Data pipeline</div>', unsafe_allow_html=True)
    img = HERE.parent / "docs" / "pipeline" / "data_pipeline.png"
    if img.exists():
        st.markdown(f'<div class="tk-card" style="padding:12px"><img src="data:image/png;base64,{_b64(img)}" '
                    f'alt="TrueKm data pipeline" style="width:100%;height:auto;display:block;border-radius:10px"></div>',
                    unsafe_allow_html=True)
    else:
        empty_state("image_not_supported", "Pipeline diagram not found", "Expected docs/pipeline/data_pipeline.png.")
    st.markdown('<div class="tk-section">Request path</div>', unsafe_allow_html=True)
    cards = [("web", "app.py → db.py", "The pages only draw. db.py holds every call: python-oracledb, bind variables and callproc only. "
                                         "Commit after success, rollback on any error."),
             ("functions", "truekm_pkg", "record_inspection, review_alert, vehicle_history_report, rollback_risk_score: every "
                                         "business rule lives in PL/SQL."),
             ("bolt", "Triggers + security pkg", "Flag a reading lower than the last valid one, open an alert, and deny changes on "
                                                 "weekdays and public holidays."),
             ("shield_lock", "AUDIT_LOG", "Every attempt, ALLOWED or DENIED, with the user, table, operation and reason.")]
    st.markdown('<div class="tk-paths">' + "".join(
        f'<div class="tk-card"><div class="tk-h4">{icon(i, "")} {esc(t)}</div><p class="tk-muted" style="margin:0">{esc(x)}</p></div>'
        for i, t, x in cards) + "</div>", unsafe_allow_html=True)
    st.markdown(f'<div class="tk-section">Brand colours</div><div class="tk-muted">{pill("VERIFIED")} teal = verified / good · '
                f'{pill("FLAGGED")} amber = flagged / alert · {pill("DENIED")} red = fraud / denied · navy = primary '
                f'(assets/brand/).</div>', unsafe_allow_html=True)


# ================================================================ navigation
PAGES = {
    "buyer": st.Page(page_buyer, title="Check a vehicle", icon=":material/travel_explore:", url_path="buyer", default=True),
    "inspector": st.Page(page_inspector, title="Record inspection", icon=":material/assignment_add:", url_path="inspector"),
    "compliance": st.Page(page_compliance, title="Review alerts", icon=":material/policy:", url_path="compliance"),
    "audit": st.Page(page_audit, title="Audit log", icon=":material/shield_lock:", url_path="audit"),
    "about": st.Page(page_about, title="How it works", icon=":material/info:", url_path="about"),
}
ROLE_PAGES = {"Admin": ["buyer", "inspector", "compliance", "audit", "about"], "Buyer": ["buyer", "about"],
              "Inspector": ["inspector", "buyer", "audit", "about"], "Compliance officer": ["compliance", "buyer", "audit", "about"]}

with st.sidebar:
    st.markdown('<div class="tk-side-label">Acting as</div>', unsafe_allow_html=True)
    role = st.selectbox("Role", ROLES, key="role", label_visibility="collapsed",
                        help="Shows the pages for this role. The database account stays PATRICK_ADMIN (see README, Security).")
    st.markdown('<div class="tk-side-label">Today\'s change rule</div>' + rule_badge(), unsafe_allow_html=True)
    st.markdown(f'<div class="tk-side-label">Database</div><div class="tk-muted" style="font-size:.78rem">'
                f'<code>{db.PDB_NAME}</code><br>schema {esc(db.settings()["user"])}</div>', unsafe_allow_html=True)

nav = st.navigation([PAGES[p] for p in ROLE_PAGES[role]], position="sidebar")
kpi_row()
try:
    nav.run()
except db.FriendlyDbError as e:
    show_error(e)
except Exception:  # noqa: BLE001  no raw tracebacks in front of the audience
    error_card(None)
st.markdown(f'<div class="tk-foot">TrueKm · Patrick Ndizeye · 20251SEN120 · Group C · PDB {db.PDB_NAME}</div>',
            unsafe_allow_html=True)
