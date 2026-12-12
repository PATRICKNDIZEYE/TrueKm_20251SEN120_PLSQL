# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: visual building blocks of the TrueKm app: CSS, panels with a menu, metric cells with sparklines / bar strips,
# stacked bars, HTML tables, segmented filters, pagination and the Plotly chart style. No database access here.
import functools
import html
import logging
import time

import pandas as pd
import streamlit as st

log = logging.getLogger("truekm")

# Brand: navy primary, teal positive accent; amber / red only for status. Neutral greys everywhere else.
NAVY, TEAL, AMBER, RED = "#0B1F3A", "#0F766E", "#B45309", "#B91C1C"
INK, BODY, MUTED, FAINT = "#111827", "#4B5563", "#6B7280", "#9CA3AF"
BORDER, LINE, GRID, BG, WHITE = "#E5E7EB", "#F0F1F3", "#F1F2F4", "#F5F6F8", "#FFFFFF"
NAVY_SOFT, TEAL_SOFT, SLATE = "#9AA5B6", "#5EAAA3", "#94A3B8"
FONT = "Inter, -apple-system, 'SF Pro Text', 'Segoe UI', system-ui, sans-serif"
UNIT = "mi"   # the DfT MOT odometer readings are in miles

STATUS_KIND = {"VERIFIED": "teal", "FLAGGED": "amber", "OPEN": "amber", "CLOSED_TYPO": "slate", "CONFIRMED_FRAUD": "red",
               "ALLOWED": "teal", "DENIED": "red", "WEEKDAY": "red", "HOLIDAY": "amber"}
OPERATION = {"INSERT": "Insert", "UPDATE": "Update", "DELETE": "Delete", "CLOCK_ON": "Test clock set",
             "CLOCK_OFF": "Test clock cleared"}
LABEL = {"VERIFIED": "Verified", "FLAGGED": "Flagged", "OPEN": "Open", "CLOSED_TYPO": "Closed",
         "CONFIRMED_FRAUD": "Confirmed fraud", "ALLOWED": "Allowed", "DENIED": "Denied", "WEEKDAY": "Weekday",
         "HOLIDAY": "Public holiday"}

CSS = """
<style>
/* ---------- base: Inter everywhere except Streamlit's icon font (Material Symbols spans keep their own family) */
.stApp { background: #F5F6F8; color: #111827; }
.tk-num, .tk-table, .tk-m .v, .tk-kv .v, .tk-risk .num, .tk-pager, .tk-cmp .v, .tk-list .n, .tk-strip-legend,
[data-testid="stMarkdownContainer"] table { font-variant-numeric: tabular-nums; font-feature-settings: 'tnum' 1; }
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"], [data-testid="stStatusWidget"],
[data-testid="stToolbarActions"], [data-testid="stMainMenu"] { display: none !important; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display: none !important; }

/* ---------- top bar */
header[data-testid="stHeader"] { background: #FFFFFF; border-bottom: 1px solid #E5E7EB; height: 56px; z-index: 999990; }
header[data-testid="stHeader"] [data-testid="stToolbar"] { height: 56px; padding: 0 20px; }
[data-testid="stHeaderLogo"] { height: 28px !important; max-height: 28px !important; width: auto !important; max-width: none !important; }
header [data-testid="stToolbar"] > div > div:first-child, header [data-testid="stToolbar"] > div > div:first-child * { max-width: none !important; width: auto !important; }
header [data-testid="stToolbar"] > div { height: 56px; align-items: center; }
header .rc-overflow { flex: 1 1 auto; justify-content: center; height: 56px; align-items: stretch; gap: 2px; margin: 0 380px 0 250px; }
[data-testid="stTopNavLinkContainer"] { height: 56px; display: flex; align-items: stretch; }
[data-testid="stTopNavLink"] { background: transparent !important; border-radius: 0 !important; padding: 0 12px !important;
    height: 56px; display: flex; align-items: center; border-bottom: 2px solid transparent; }
[data-testid="stTopNavLink"] span { font-size: 13.5px !important; font-weight: 500 !important; color: #6B7280 !important; }
[data-testid="stTopNavLink"]:hover span { color: #111827 !important; }
[data-testid="stTopNavLink"][aria-current="page"] { border-bottom: 2px solid #0B1F3A; }
[data-testid="stTopNavLink"][aria-current="page"] span { color: #111827 !important; font-weight: 600 !important; }

/* role switcher, pinned into the top bar next to the logo */
.st-key-tk_role { position: fixed; top: 11px; left: 124px; width: 196px !important; z-index: 999995; }
.st-key-tk_role [data-baseweb="select"] > div { min-height: 34px; height: 34px; background: #FFFFFF; border-color: #E5E7EB; }
.st-key-tk_role [data-baseweb="select"] div[value], .st-key-tk_role [data-baseweb="select"] span { font-size: 13px; font-weight: 600; }
.st-key-tk_role::before { content: ""; position: absolute; left: -14px; top: 8px; height: 18px; border-left: 1px solid #E5E7EB; }
/* status, primary action and avatar on the right of the top bar */
.st-key-tk_right { position: fixed; top: 11px; right: 20px; width: auto !important; z-index: 999995; }
.st-key-tk_right a[data-testid="stPageLink-NavLink"] { background: #0B1F3A; border-radius: 8px; padding: 0 14px; height: 34px;
    display: flex; align-items: center; }
.st-key-tk_right a[data-testid="stPageLink-NavLink"] p, .st-key-tk_right a[data-testid="stPageLink-NavLink"] span { color: #FFFFFF !important;
    font-size: 13px; font-weight: 600; }
.st-key-tk_right a[data-testid="stPageLink-NavLink"]:hover { background: #152E52; }
.tk-hs { display: flex; align-items: center; gap: 14px; font-size: 12.5px; color: #4B5563; white-space: nowrap; }
.tk-hs .conn { display: inline-flex; align-items: center; gap: 6px; cursor: default; }
.tk-pol { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border: 1px solid #E5E7EB; border-radius: 999px;
    font-weight: 500; background: #FFFFFF; cursor: default; }
.tk-avatar { width: 32px; height: 32px; border-radius: 50%; background: #0B1F3A; color: #FFFFFF; font-size: 12px; font-weight: 600;
    display: flex; align-items: center; justify-content: center; letter-spacing: .02em; }

/* ---------- page frame */
.block-container, [data-testid="stMainBlockContainer"] { max-width: 1440px !important; padding: 64px 28px 24px 28px !important; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] { gap: 14px; }
p, li { font-size: 13.5px; }
code { color: #111827 !important; background: #F3F4F6 !important; border-radius: 4px; font-size: 12px !important; }

/* sub-bar: page title, period / filters, last update */
.st-key-tk_sub { border-bottom: 1px solid #E5E7EB; padding: 0 0 10px 0; margin-bottom: 4px; min-height: 44px; }
.tk-title { font-size: 18px; font-weight: 600; color: #111827; letter-spacing: -0.01em; white-space: nowrap; margin-right: 8px; }
.tk-upd { font-size: 12.5px; color: #6B7280; white-space: nowrap; display: inline-flex; align-items: center; gap: 6px; }
.st-key-tk_sub [data-testid="stWidgetLabel"] { display: none; }
.st-key-tk_sub [data-baseweb="select"] > div { min-height: 32px; height: 32px; background: #FFFFFF; font-size: 13px; }
.st-key-tk_sub [data-testid="stTextInput"] input { height: 32px; font-size: 13px; }
.st-key-tk_sub [data-baseweb="input"] { background: #FFFFFF; }

/* ---------- panels: panels in one row share the row height */
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) { align-items: stretch; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] { height: 100%; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > :last-child { flex-grow: 1; }
[data-testid="stMain"] [data-testid="stVerticalBlock"] > * { flex-shrink: 0; }
/* Streamlit pulls markdown up by -1rem to cancel paragraph margins; custom HTML blocks have none, so keep their full height */
[data-testid="stMarkdownContainer"]:not(:has(> p)) { margin-bottom: 0 !important; }
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-pn_"]) { display: flex; flex-direction: column; }
[data-testid="stLayoutWrapper"] > [class*="st-key-pn_"] { flex-grow: 1; }
[class*="st-key-pn_"] { flex-shrink: 0; background: #FFFFFF; border: 1px solid #E5E7EB !important; border-radius: 10px !important;
    padding: 16px 20px 16px 20px !important; gap: 12px !important; }
.tk-pt { font-size: 15px; font-weight: 600; color: #111827; letter-spacing: -0.005em; line-height: 32px; white-space: nowrap; }
.tk-ps { font-size: 12.5px; color: #6B7280; margin-top: -10px; line-height: 1.45; }
[class*="st-key-pn_"] [data-testid="stPopover"] button, [class*="st-key-pn_"] .stPopover button { border: none !important;
    background: transparent !important; min-height: 28px !important; height: 28px; width: 28px; padding: 0 !important; color: #6B7280; }
[class*="st-key-pn_"] [data-testid="stPopover"] button:hover { background: #F3F4F6 !important; }
[class*="st-key-pn_"] [data-testid="stPopover"] button [data-testid="stIconMaterial"] { font-size: 20px; }
[class*="st-key-pn_"] [data-testid="stPopover"] button svg:last-child { display: none; }
.tk-foot-note { font-size: 12.5px; color: #4B5563; line-height: 1.5; border-top: 1px solid #F0F1F3; padding-top: 10px; }

/* ---------- metric groups */
.tk-mrow { display: grid; grid-template-columns: repeat(var(--n, 3), minmax(0, 1fr)); }
.tk-m { padding: 2px 20px 4px 20px; border-left: 1px solid #F0F1F3; min-width: 0; }
.tk-m:first-child { border-left: none; padding-left: 0; }
.tk-m:last-child { padding-right: 0; }
.tk-m .k { font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: #6B7280; white-space: nowrap; }
.tk-m .v { font-size: 24px; font-weight: 600; color: #111827; margin-top: 6px; line-height: 1.15; letter-spacing: -0.01em; white-space: nowrap; }
.tk-m .v .d { font-size: 12px; font-weight: 600; margin-left: 6px; letter-spacing: 0; }
.d.up { color: #0F766E; } .d.down { color: #B91C1C; } .d.flat { color: #6B7280; }
.tk-m .c { font-size: 12px; color: #6B7280; margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tk-m svg { display: block; margin-top: 10px; }
.tk-m .stack { margin-top: 14px; }

/* stacked progress bar */
.tk-stack { display: flex; gap: 2px; height: 8px; border-radius: 4px; overflow: hidden; background: #F1F2F4; }
.tk-stack > div { height: 100%; }
.tk-stack.thick { height: 10px; margin-top: 6px; }
.tk-list { display: flex; flex-direction: column; margin-top: 10px; }
.tk-list .row { display: grid; grid-template-columns: 1fr auto 52px; gap: 12px; align-items: center; padding: 7px 0;
    border-top: 1px solid #F0F1F3; font-size: 13px; color: #111827; }
.tk-list .row:first-child { border-top: none; }
.tk-list .row .n { text-align: right; font-weight: 500; }
.tk-list .row .p { text-align: right; color: #6B7280; font-variant-numeric: tabular-nums; }
.tk-sq { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 8px; vertical-align: 1px; }

/* status dots and text */
.dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: #94A3B8; flex: none; }
.dot.ok, .dot.teal { background: #0F766E; } .dot.down, .dot.red { background: #B91C1C; } .dot.amber { background: #B45309; }
.dot.slate { background: #94A3B8; } .dot.navy { background: #0B1F3A; }
.st { display: inline-flex; align-items: center; gap: 6px; font-weight: 500; white-space: nowrap; }
.st.teal { color: #0F766E; } .st.amber { color: #B45309; } .st.red { color: #B91C1C; } .st.slate { color: #4B5563; }
.tk-muted { color: #6B7280; }

/* ---------- tables */
.tk-table-wrap { overflow-x: auto; margin: 0 -4px; }
.tk-table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 0 !important; }
.tk-table th { color: #6B7280; font-size: 12px; font-weight: 500; text-align: left; padding: 8px 10px; border: none !important;
    border-bottom: 1px solid #E5E7EB !important; white-space: nowrap; background: #FFFFFF; }
.tk-table td { padding: 10px 10px; border: none !important; border-bottom: 1px solid #F0F1F3 !important; color: #111827;
    vertical-align: middle; }
.tk-table tr:last-child td { border-bottom: none !important; }
.tk-table tr:hover td { background: #FAFAFB; }
.tk-table th.num, .tk-table td.num { text-align: right; white-space: nowrap; }
.tk-table td.nowrap { white-space: nowrap; }
.tk-table td.sub { color: #6B7280; }
.tk-table td.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #4B5563; }
.tk-table td .s2 { display: block; font-size: 12px; color: #6B7280; margin-top: 1px; }
.tk-table a { color: #0B1F3A; text-decoration: none; font-weight: 500; }
.tk-table a:hover { text-decoration: underline; }
.tk-table.dense td { padding: 7px 10px; }
.neg { color: #B91C1C; } .pos { color: #4B5563; }
.tk-empty { padding: 28px 8px; text-align: center; color: #6B7280; font-size: 13px; }
.tk-empty .t { font-size: 14px; font-weight: 600; color: #111827; margin-bottom: 4px; }

/* segmented filter tabs (st.segmented_control) and search */
[class*="st-key-seg_"] [data-testid="stWidgetLabel"] { display: none; }
[class*="st-key-seg_"] [data-testid="stButtonGroup"] > div { gap: 2px; }
[class*="st-key-seg_"] button { border: none !important; background: transparent !important; min-height: 30px !important;
    padding: 0 10px !important; border-radius: 6px !important; color: #6B7280 !important; box-shadow: none !important; }
[class*="st-key-seg_"] button p { font-size: 13px !important; font-weight: 500 !important; }
[class*="st-key-seg_"] button[kind="segmented_controlActive"] { background: #F3F4F6 !important; color: #111827 !important; }
[class*="st-key-seg_"] button[kind="segmented_controlActive"] p { color: #111827 !important; font-weight: 600 !important; }
[class*="st-key-q_"] [data-testid="stWidgetLabel"] { display: none; }
[class*="st-key-q_"] [data-baseweb="input"] { background: #FFFFFF; border-radius: 8px !important; }
[class*="st-key-q_"] input { height: 32px; font-size: 13px; }
[class*="st-key-f_"] [data-testid="stWidgetLabel"] { display: none; }
[class*="st-key-f_"] [data-baseweb="select"] > div { min-height: 32px; height: 32px; background: #FFFFFF; font-size: 13px; }
/* chart-type toggle (icons only) */
[class*="st-key-ct_"] [data-testid="stWidgetLabel"] { display: none; }
[class*="st-key-ct_"] button { min-height: 28px !important; height: 28px; padding: 0 8px !important; }

/* pagination */
[class*="st-key-pg_"] { border-top: 1px solid #F0F1F3; padding-top: 10px; }
[class*="st-key-pg_"] [data-testid="stWidgetLabel"] { display: none; }
[class*="st-key-pg_"] [data-baseweb="select"] > div { min-height: 30px; height: 30px; width: 72px; font-size: 13px; background: #FFFFFF; }
[class*="st-key-pg_"] .stButton button { min-height: 30px; height: 30px; width: 30px; padding: 0; border-color: #E5E7EB;
    background: #FFFFFF; }
.tk-pager { font-size: 13px; color: #4B5563; white-space: nowrap; }
.tk-pager b { color: #111827; font-weight: 600; border: 1px solid #E5E7EB; border-radius: 6px; padding: 4px 10px; margin-right: 6px; }
.tk-small { font-size: 12.5px; color: #6B7280; white-space: nowrap; }

/* ---------- widgets */
.stButton > button, .stFormSubmitButton > button { border-radius: 8px; font-weight: 500; font-size: 13.5px; min-height: 36px;
    padding: 0 14px; box-shadow: none; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"] { background: #0B1F3A; border-color: #0B1F3A; color: #FFFFFF; }
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primaryFormSubmit"]:hover { background: #152E52; border-color: #152E52; }
.stButton > button[kind="secondary"] { background: #FFFFFF; border: 1px solid #D1D5DB; color: #111827; }
.stButton > button[kind="tertiary"] { color: #4B5563; }
[class*="st-key-fraud_"] button { background: #B91C1C !important; border-color: #B91C1C !important; color: #FFFFFF !important; }
[class*="st-key-fraud_"] button:hover { background: #991B1B !important; border-color: #991B1B !important; }
[data-testid="stWidgetLabel"] p { font-size: 12.5px !important; font-weight: 500; color: #374151; }
[data-testid="stForm"] { border: none; padding: 0; }
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"] { border-radius: 8px !important; }
[data-testid="stCaptionContainer"] p { font-size: 12px; color: #6B7280; }

/* ---------- vehicle report */
.tk-vtitle { font-size: 20px; font-weight: 600; color: #111827; letter-spacing: -0.01em; }
.tk-vmeta { font-size: 13px; color: #4B5563; margin-top: 2px; }
.tk-vmeta .sep { color: #D1D5DB; margin: 0 8px; }
.tk-verdict { display: flex; gap: 10px; align-items: flex-start; border-radius: 8px; padding: 10px 12px; margin-top: 14px;
    border: 1px solid #E5E7EB; background: #FAFAFB; }
.tk-verdict .bar { width: 3px; align-self: stretch; border-radius: 2px; flex: none; }
.tk-verdict .t { font-size: 14px; font-weight: 600; }
.tk-verdict .d { font-size: 13px; color: #4B5563; margin-top: 2px; line-height: 1.5; }
.tk-verdict.teal .t { color: #0F766E; } .tk-verdict.amber .t { color: #B45309; } .tk-verdict.red .t { color: #B91C1C; }
.tk-risk .num { font-size: 32px; font-weight: 600; color: #111827; line-height: 1.1; letter-spacing: -0.01em; }
.tk-risk .num small { font-size: 14px; color: #6B7280; font-weight: 500; }
.tk-risk .lvl { font-size: 12.5px; font-weight: 600; margin-left: 8px; }
.tk-bar { position: relative; height: 6px; background: #F1F2F4; border-radius: 3px; margin: 12px 0 4px 0; }
.tk-bar .fill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 3px; }
.tk-bar .tick { position: absolute; top: -3px; width: 1px; height: 12px; background: #9CA3AF; }
.tk-scale { position: relative; height: 16px; font-size: 11px; color: #9CA3AF; }
.tk-scale span { position: absolute; transform: translateX(-50%); }
.tk-scale span:first-child { transform: none; } .tk-scale span:last-child { transform: translateX(-100%); }
.tk-kv { display: grid; grid-template-columns: repeat(var(--n, 2), minmax(0, 1fr)); gap: 14px 20px; }
.tk-kv .k { font-size: 12px; color: #6B7280; }
.tk-kv .v { font-size: 14px; color: #111827; font-weight: 500; margin-top: 2px; }
.tk-cmp { display: grid; grid-template-columns: 1fr 1fr 1fr; border: 1px solid #E5E7EB; border-radius: 8px; }
.tk-cmp > div { padding: 12px 14px; border-left: 1px solid #E5E7EB; }
.tk-cmp > div:first-child { border-left: none; }
.tk-cmp .k { font-size: 12px; color: #6B7280; }
.tk-cmp .v { font-size: 18px; font-weight: 600; color: #111827; margin-top: 2px; }
.tk-cmp .v.neg { color: #B91C1C; }
.tk-cmp .s { font-size: 12px; color: #6B7280; margin-top: 2px; }

/* result / message panels */
.tk-msg { border: 1px solid #E5E7EB; border-radius: 8px; padding: 12px 14px; background: #FFFFFF; display: flex; gap: 10px; }
.tk-msg .bar { width: 3px; border-radius: 2px; flex: none; }
.tk-msg .t { font-size: 14px; font-weight: 600; color: #111827; }
.tk-msg .d { font-size: 13px; color: #4B5563; margin-top: 3px; line-height: 1.5; }
.tk-msg .meta { font-size: 12px; color: #6B7280; margin-top: 6px; }

/* activity list */
.tk-act { display: flex; flex-direction: column; }
.tk-act .row { display: grid; grid-template-columns: 14px 1fr auto; gap: 10px; align-items: start; padding: 8px 0; border-top: 1px solid #F0F1F3; }
.tk-act .row:first-child { border-top: none; padding-top: 2px; }
.tk-act .row .dot { margin-top: 6px; }
.tk-act .a { font-size: 13px; color: #111827; }
.tk-act .b { font-size: 12px; color: #6B7280; margin-top: 1px; }
.tk-act .r { font-size: 12px; color: #6B7280; white-space: nowrap; text-align: right; }

/* plotly legend chips */
.tk-legend { display: flex; gap: 16px; font-size: 12px; color: #4B5563; align-items: center; }
.tk-legend span { display: inline-flex; align-items: center; gap: 6px; }
.tk-legend i { display: inline-block; width: 10px; height: 2px; border-radius: 1px; }
.tk-legend i.sq { width: 8px; height: 8px; border-radius: 2px; }

.tk-foot { color: #9CA3AF; font-size: 12px; margin-top: 8px; padding-top: 10px; text-align: center; }
</style>
"""


def esc(x):
    return html.escape("" if x is None else str(x))


def is_na(x):
    return x is None or (not isinstance(x, str) and pd.isna(x))


ACRONYM_MAKES = {"BMW", "KIA", "MG", "DAF", "LDV", "DS", "VW", "LEVC"}


def make(name):
    """Make / model as people write it: 'FORD TRANSIT' -> 'Ford Transit'; 'BMW', model codes like '320D' unchanged."""
    return " ".join(w if w in ACRONYM_MAKES or any(c.isdigit() for c in w) else w.title()
                    for w in str(name or "").split())


def fmt_int(n):
    return "—" if is_na(n) else f"{int(n):,}"


def miles(n, unit=True):
    if is_na(n):
        return "—"
    return f"{int(n):,} {UNIT}" if unit else f"{int(n):,}"


def fmt_date(d, fmt="%d %b %Y"):
    return "—" if is_na(d) else pd.Timestamp(d).strftime(fmt)


def ago(when):
    secs = max(0, int((pd.Timestamp.now() - pd.Timestamp(when)).total_seconds()))
    if secs < 60:
        return "just now"
    if secs < 3600:
        return f"{secs // 60} min ago"
    return f"{secs // 3600} h ago"


def status(text, kind=None, label=None):
    """Status as coloured text with a small dot (never colour alone: the label is always shown)."""
    if is_na(text) or text == "":
        return '<span class="tk-muted">—</span>'
    kind = kind or STATUS_KIND.get(str(text), "slate")
    return f'<span class="st {kind}"><span class="dot {kind}"></span>{esc(label or LABEL.get(str(text), text))}</span>'


def md(html_text, width="stretch"):
    st.markdown(html_text, unsafe_allow_html=True, width=width)


def spacer():
    """Takes the free space in a horizontal container (pushes the next items to the right)."""
    md('<div style="height:1px"></div>')


# ---------------------------------------------------------------- timing (log only, never in the UI)
def timed(name):
    """Log how long a page / fragment run takes (logger 'truekm')."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            t = time.perf_counter()
            try:
                return fn(*a, **kw)
            finally:
                log.info("render %-20s %6.0f ms", name, (time.perf_counter() - t) * 1000)
        return wrapper
    return deco


# ---------------------------------------------------------------- panels
def panel(key, title, subtitle=None, menu=None, tools=None):
    """A white bordered panel with a title, an optional tools slot (e.g. a chart-type toggle) and a ⋮ menu.
    menu(container) draws the menu items; tools(container) draws controls left of the menu. Returns the panel."""
    box = st.container(border=True, key=f"pn_{key}")
    with box:
        head = st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"ph_{key}")
        with head:
            md(f'<div class="tk-pt">{esc(title)}</div>')
            if tools:
                tools()
            if menu:
                with st.popover("", icon=":material/more_vert:", help="Panel menu"):
                    menu()
        if subtitle:
            md(f'<div class="tk-ps">{subtitle}</div>')
    return box


# ---------------------------------------------------------------- sparklines and bar strips (inline SVG, no JS)
def sparkline(values, color=NAVY, width=180, height=34, fill=True):
    v = [float(x) for x in values]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rng = (hi - lo) or 1.0
    step = width / (len(v) - 1)
    pts = [(i * step, height - 3 - (x - lo) / rng * (height - 6)) for i, x in enumerate(v)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f'<polygon points="0,{height} {line} {width},{height}" fill="{color}" opacity=".08"/>' if fill else ""
    lx, ly = pts[-1]
    return (f'<svg width="100%" height="{height}" viewBox="0 0 {width} {height}" preserveAspectRatio="none">{area}'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2" vector-effect="non-scaling-stroke" '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="2.5" fill="{color}"/></svg>')


def bar_strip(values, color=NAVY, last_color=None, width=180, height=34, labels=None):
    """Thin vertical bars, one per period (months or days), with a 2px gap; the latest bar can be highlighted."""
    v = [max(0.0, float(x)) for x in values]
    if not v:
        return ""
    hi = max(v) or 1.0
    n = len(v)
    gap = 2.0
    w = (width - gap * (n - 1)) / n
    out = []
    for i, x in enumerate(v):
        h = max(2.0, x / hi * (height - 2)) if x > 0 else 2.0
        c = (last_color or color) if i == n - 1 else color
        op = "1" if x > 0 else ".25"
        tip = f"<title>{esc(labels[i])}: {int(x):,}</title>" if labels else ""
        out.append(f'<rect x="{i * (w + gap):.1f}" y="{height - h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="1" '
                   f'fill="{c if x > 0 else FAINT}" opacity="{op}">{tip}</rect>')
    return f'<svg width="100%" height="{height}" viewBox="0 0 {width} {height}" preserveAspectRatio="none">{"".join(out)}</svg>'


def stack_bar(parts, thick=False):
    """parts = [(value, colour, label)]; a 2px gap between segments; empty segments are skipped."""
    total = sum(p[0] for p in parts) or 1
    segs = "".join(f'<div style="flex:{p[0] / total:.4f} 0 0;background:{p[1]}" title="{esc(p[2])}: {p[0]:,}"></div>'
                   for p in parts if p[0] > 0)
    return f'<div class="tk-stack{" thick" if thick else ""}">{segs}</div>'


def delta(cur, prev, suffix=""):
    if not prev:
        return ""
    ch = (cur - prev) / prev * 100
    cls, arrow = ("up", "↑") if ch > 0.05 else ("down", "↓") if ch < -0.05 else ("flat", "→")
    return f'<span class="d {cls}">{arrow} {abs(ch):.1f}%{suffix}</span>'


def metric(label, value, sub="", visual="", d=""):
    return (f'<div class="tk-m"><div class="k">{esc(label)}</div><div class="v">{value}{d}</div>'
            f'<div class="c">{sub}</div>{visual}</div>')


def metric_row(cells, style=""):
    md(f'<div class="tk-mrow" style="--n:{len(cells)};{style}">{"".join(cells)}</div>')


# ---------------------------------------------------------------- tables
def html_table(df, cell_class=None, dense=False):
    """df holds ready-made HTML cell strings (escape plain values first). Columns starting with '#' are numeric
    (right-aligned, tabular numerals)."""
    def cls(c):
        return "num" if c.startswith("#") else (cell_class or {}).get(c, "")
    head = "".join(f"<th class='{'num' if c.startswith('#') else ''}'>{c.lstrip('#')}</th>" for c in df.columns)
    rows = ["<tr>" + "".join(f"<td class='{cls(c)}'>{r[c]}</td>" for c in df.columns) + "</tr>"
            for r in df.to_dict("records")]
    md(f"<div class='tk-table-wrap'><table class='tk-table{' dense' if dense else ''}'><thead><tr>{head}</tr></thead>"
       f"<tbody>{''.join(rows)}</tbody></table></div>")


def empty(title, text=""):
    md(f'<div class="tk-empty"><div class="t">{esc(title)}</div>{text}</div>')


def segmented(key, options, default, fmt=None):
    """Segmented filter tabs (All / Open / ...). Returns the selected option (never None)."""
    val = st.segmented_control("Filter", options, default=default, key=f"seg_{key}", format_func=fmt,
                               label_visibility="collapsed")
    return val if val is not None else default


def search(key, placeholder="Search"):
    return st.text_input("Search", key=f"q_{key}", placeholder=placeholder, label_visibility="collapsed",
                         icon=":material/search:", width=220)


def pager(key, signature=None, default_size=10):
    """Current (page, size) for OFFSET / FETCH. The page resets to 1 when the filters or the page size change."""
    ss = st.session_state
    pk, sigk = f"_pg_{key}", f"_pgsig_{key}"
    size = int(ss.get(f"pgsize_{key}") or default_size)
    sig = (signature, size)
    if ss.get(sigk) != sig:
        ss[sigk], ss[pk] = sig, 1
    return int(ss.get(pk, 1)), size


def pager_bar(key, total, page, size, sizes=(10, 25, 50)):
    """'Show by N', 'x–y of n' and '‹ 1 / 4 ›' under a table."""
    ss = st.session_state
    pages = max(1, -(-int(total) // int(size)))
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"pg_{key}"):
        md('<span class="tk-small">Show by</span>', "content")
        st.selectbox("Rows", list(sizes), key=f"pgsize_{key}", label_visibility="collapsed", width=76)
        first = (page - 1) * size + 1 if total else 0
        md(f'<span class="tk-small">{first:,}–{min(page * size, total):,} of {total:,}</span>', "content")
        spacer()

        def go(d):
            ss[f"_pg_{key}"] = min(max(1, ss.get(f"_pg_{key}", 1) + d), pages)
        st.button("", icon=":material/chevron_left:", key=f"pgprev_{key}", disabled=page <= 1, on_click=go, args=(-1,))
        md(f'<span class="tk-pager"><b>{page}</b>/ {pages}</span>', "content")
        st.button("", icon=":material/chevron_right:", key=f"pgnext_{key}", disabled=page >= pages, on_click=go, args=(1,))


# ---------------------------------------------------------------- Plotly style
PLOT_CFG = {"displayModeBar": False, "responsive": True}


def plot_style(fig, height, legend=False):
    fig.update_layout(height=height, margin=dict(l=4, r=8, t=8, b=4), paper_bgcolor=WHITE, plot_bgcolor=WHITE,
                      font=dict(family=FONT, color=BODY, size=12),
                      hoverlabel=dict(bgcolor=WHITE, bordercolor=BORDER, font=dict(family=FONT, color=INK, size=12)),
                      showlegend=legend, hovermode="closest",
                      legend=dict(orientation="h", x=0, y=-0.16, xanchor="left", yanchor="top",
                                  font=dict(family=FONT, size=12, color=BODY), itemclick="toggle",
                                  itemdoubleclick="toggleothers", bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(showgrid=False, showline=True, linecolor=BORDER, ticks="", tickfont=dict(color=MUTED, size=11),
                     title=None)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False, showline=False, ticks="",
                     tickfont=dict(color=MUTED, size=11), title=None, tickformat=",")
    return fig
