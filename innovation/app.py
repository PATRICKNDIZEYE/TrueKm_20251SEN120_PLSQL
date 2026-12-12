# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: Phase VII innovation - Streamlit user interface for TrueKm (buyer check, inspection form, alert review, audit log).
import datetime as dt

import altair as alt
import pandas as pd
import streamlit as st

import db

st.set_page_config(page_title="TrueKm", page_icon="🚗", layout="wide")

st.title("🚗 TrueKm")
st.caption(f"Vehicle inspection history and odometer fraud detection · PDB {db.PDB_NAME} · schema {db.settings()['user']}")


def show_error(err):
    """Clear message instead of a stack trace. ORA-20xxx text is the PL/SQL / trigger business rule."""
    if isinstance(err, db.FriendlyDbError) and err.code and 20000 <= err.code <= 20999:
        st.error(f"Business rule (ORA-{err.code}): {err.message}")
    else:
        st.error(err.message if isinstance(err, db.FriendlyDbError) else str(err))


# ---------------------------------------------------------------- KPI header
try:
    k = db.kpis()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Inspections", f"{int(k['inspections']):,}")
    c2.metric("Vehicles", f"{int(k['vehicles']):,}")
    c3.metric("Open alerts", int(k["open_alerts"]))
    c4.metric("Confirmed frauds", int(k["confirmed_frauds"]))
except db.FriendlyDbError as e:
    show_error(e)
    st.stop()

PAGES = ["Buyer: check a vehicle", "Inspector: record inspection", "Compliance: review alerts", "Audit log"]
_q = st.query_params.get("page", "")          # ?page=1..4 opens a page directly (used for the screenshots)
page = st.sidebar.radio("TrueKm", PAGES, index=int(_q) - 1 if _q in ("1", "2", "3", "4") else 0)
st.sidebar.caption(f"PDB {db.PDB_NAME}")

# ---------------------------------------------------------------- 1. buyer
if page == PAGES[0]:
    st.subheader("Check a vehicle (read-only)")
    vid_text = st.text_input("Vehicle ID (dft_vehicle_id or vehicle_id)", value="543620007", key="buyer_vid")
    if st.button("Check vehicle", type="primary", key="buyer_go") or vid_text:
        try:
            if not vid_text.strip().isdigit():
                st.warning("Enter a whole number.")
            else:
                found = db.resolve_vehicle(int(vid_text))
                if not found:
                    st.warning(f"No vehicle with id {vid_text}.")
                else:
                    vid, how = found
                    hist, score, level, last = db.vehicle_report(vid)
                    for c in hist.columns:
                        if str(hist[c].dtype).startswith('datetime'):
                            hist[c] = hist[c].dt.strftime('%Y-%m-%d')
                    info = db.vehicle_info(vid)
                    if not info.empty:
                        r = info.iloc[0]
                        st.write(f"**{r['make_name']} {r['model_name']}** · {r['fuel_type_name']} · first used {r['first_use_date']:%Y-%m-%d}"
                                 f" · vehicle_id {vid} (matched on {how})")
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Rollback risk score", score)
                    m2.metric("Risk level", level)
                    m3.metric("Latest reading on record", f"{int(last):,} km" if last is not None else "none")
                    if level == "HIGH":
                        st.error("HIGH risk: this vehicle has odometer rollback alerts.")
                    elif level == "MEDIUM":
                        st.warning("MEDIUM risk: check the flagged readings below.")
                    else:
                        st.success("LOW risk: no unresolved rollback signs.")
                    show = hist.drop(columns=["risk_score", "risk_level"])
                    st.dataframe(show, width='stretch', hide_index=True)
                    chart_df = hist.dropna(subset=["odometer_reading"]).copy()
                    chart_df["flagged"] = chart_df["inspection_status"].eq("FLAGGED")
                    chart_df["test_date"] = pd.to_datetime(chart_df["test_date"])
                    base = alt.Chart(chart_df).encode(
                        x=alt.X("test_date:T", title="Test date"),
                        y=alt.Y("odometer_reading:Q", title="Odometer reading", scale=alt.Scale(zero=False)),
                        tooltip=["inspection_id", "test_date:T", "odometer_reading", "inspection_status", "alert_status"])
                    line = base.mark_line(color="#4c78a8")
                    pts = base.mark_point(filled=True, size=110).encode(
                        color=alt.Color("flagged:N", scale=alt.Scale(domain=[False, True], range=["#4c78a8", "#d62728"]),
                                        legend=alt.Legend(title="FLAGGED")))
                    st.altair_chart((line + pts).properties(height=320, title="Mileage over time (red = FLAGGED)"),
                                    use_container_width=True)
                    al = hist.dropna(subset=["alert_id"])
                    if al.empty:
                        st.info("No alerts for this vehicle.")
                    else:
                        st.markdown("**Alerts**")
                        st.dataframe(al[["alert_id", "alert_status", "inspection_id", "test_date", "odometer_reading", "previous_reading"]]
                                     .rename(columns={"inspection_id": "flagged_inspection"}),
                                     width='stretch', hide_index=True)
        except db.FriendlyDbError as e:
            show_error(e)

# ---------------------------------------------------------------- 2. inspector
if page == PAGES[1]:
    st.subheader("Record an inspection (truekm_pkg.record_inspection)")
    try:
        types, outcomes = db.lookups()
        inspectors = db.users("INSPECTOR")
    except db.FriendlyDbError as e:
        show_error(e)
        types = outcomes = inspectors = None
    if inspectors is not None and not inspectors.empty:
        with st.form("record_form"):
            a, b = st.columns(2)
            vid_in = a.text_input("Vehicle ID (dft_vehicle_id or vehicle_id)", value="543620007")
            tdate = b.date_input("Test date", value=dt.date.today(), max_value=dt.date.today())
            c, d = st.columns(2)
            ttype = c.selectbox("Test type", types["test_type_code"], format_func=lambda x: f"{x} - {types.set_index('test_type_code').loc[x, 'test_type_name']}")
            outc = d.selectbox("Outcome", outcomes["test_outcome_code"], index=list(outcomes["test_outcome_code"]).index("P") if "P" in set(outcomes["test_outcome_code"]) else 0,
                               format_func=lambda x: f"{x} - {outcomes.set_index('test_outcome_code').loc[x, 'outcome_name']}")
            e1, e2, e3 = st.columns(3)
            tclass = e1.number_input("Test class", min_value=1, max_value=99, value=4, step=1)
            reading = e2.number_input("Odometer reading", min_value=0, value=5000, step=1)
            postcode = e3.text_input("Postcode area (2 letters)", value="AB", max_chars=2)
            who = st.selectbox("Recorded by", inspectors["user_id"],
                               format_func=lambda x: inspectors.set_index("user_id").loc[x, "username"])
            go = st.form_submit_button("Record inspection", type="primary")
        if go:
            try:
                if not vid_in.strip().isdigit():
                    st.warning("Vehicle ID must be a whole number.")
                else:
                    found = db.resolve_vehicle(int(vid_in))
                    if not found:
                        st.warning(f"No vehicle with id {vid_in}.")
                    else:
                        iid, status, alert = db.record_inspection(found[0], ttype, outc, tdate, int(tclass), int(reading),
                                                                  postcode.strip().upper(), int(who))
                        if status == "VERIFIED":
                            st.success(f"Inspection {iid} recorded: VERIFIED")
                        else:
                            st.warning(f"Inspection {iid} recorded: FLAGGED. Reading is lower than the previous valid reading.")
                            if alert:
                                st.error(f"Alert {alert[0]} is {alert[1]}: previous reading {int(alert[2]):,} on {alert[3]:%Y-%m-%d}, new reading {int(reading):,}.")
            except db.FriendlyDbError as e:
                show_error(e)
    elif inspectors is not None:
        st.warning("No active INSPECTOR user in APP_USER.")

# ---------------------------------------------------------------- 3. compliance
if page == PAGES[2]:
    st.subheader("Open alerts (truekm_pkg.review_alert)")
    try:
        oa = db.open_alerts()
        for c in ("prev_date", "flagged_date"):
            oa[c] = oa[c].dt.strftime('%Y-%m-%d')
        officers = db.users("COMPLIANCE_OFFICER")
    except db.FriendlyDbError as e:
        show_error(e)
        oa = officers = None
    if oa is not None:
        if oa.empty:
            st.success("No open alerts.")
        else:
            st.caption("Previous reading (higher) vs flagged reading (lower), side by side.")
            st.dataframe(oa.drop(columns=["status"]), width='stretch', hide_index=True)
            if officers is not None and not officers.empty:
                with st.form("review_form"):
                    r1, r2, r3 = st.columns(3)
                    aid = r1.selectbox("Alert", oa["alert_id"],
                                       format_func=lambda x: f"#{x}: vehicle {oa.set_index('alert_id').loc[x, 'vehicle_id']}")
                    dec = r2.selectbox("Decision", ["CLOSED_TYPO", "CONFIRMED_FRAUD"])
                    off = r3.selectbox("Reviewer", officers["user_id"],
                                       format_func=lambda x: officers.set_index("user_id").loc[x, "username"])
                    sub = st.form_submit_button("Submit decision", type="primary")
                if sub:
                    try:
                        res = db.review_alert(int(aid), dec, int(off))
                        st.success(f"Alert {aid} is now {res}.")
                    except db.FriendlyDbError as e:
                        show_error(e)

# ---------------------------------------------------------------- 4. audit
if page == PAGES[3]:
    st.subheader("Audit log: latest attempts (ALLOWED / DENIED)")
    st.button("Refresh", key="audit_refresh")
    try:
        log = db.audit_log(50)
        counts = db.audit_counts()
        if log.empty:
            st.info("The audit log is empty so far.")
        else:
            st.dataframe(log, width='stretch', hide_index=True)
            ch = alt.Chart(counts).mark_bar().encode(
                x=alt.X("operation:N", title="Operation"), y=alt.Y("attempts:Q", title="Attempts"),
                color=alt.Color("result:N", scale=alt.Scale(domain=["ALLOWED", "DENIED"], range=["#2ca02c", "#d62728"])),
                tooltip=["result", "operation", "attempts"]).properties(height=260, title="Attempts by result")
            st.altair_chart(ch, use_container_width=True)
    except db.FriendlyDbError as e:
        show_error(e)

st.divider()
st.caption(f"TrueKm · Patrick Ndizeye · 20251SEN120 · Group C · PDB {db.PDB_NAME}")
