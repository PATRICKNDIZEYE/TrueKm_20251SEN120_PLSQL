# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: smoke test of every tab's database call against the real PDB. Writes are rolled back (commit=False), so the
# data stays at its original counts. Run: TKM_DB_PASSWORD=... innovation/.venv/bin/python innovation/smoke_test.py
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.getLogger("streamlit.runtime.caching.cache_data_api").disabled = True   # "no runtime" notes outside `streamlit run`
import db  # noqa: E402

db.log.setLevel(logging.WARNING)

fails = []


def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info else ""))
    if not cond:
        fails.append(name)


def counts():
    return db.query("SELECT (SELECT COUNT(*) FROM inspection) i, (SELECT COUNT(*) FROM odometer_alert) a FROM dual",
                    rows=1).iloc[0].tolist()


# "today" = the database's own effective date (truekm_security_pkg), so the test does not depend on host/DB clock drift
hs = db.header_status()
TODAY = hs["today"]
before = counts()
check("connection pool (1-4 sessions)", db.pool().min == 1 and db.pool().max == 4, f"open {db.pool().opened}")
check("header: policy state", hs["reason"] in (None, "WEEKDAY", "HOLIDAY"), f"{hs['day']}: {hs['reason'] or 'writes allowed'}")
check("header: connected PDB", hs["con_name"] == db.PDB_NAME, hs["con_name"])

s = db.dashboard_summary()
check("dashboard: one-query summary", s["inspections"] > 0 and s["vehicles"] > 0 and s["denied_today"] >= 0,
      {k: s[k] for k in ("inspections", "vehicles", "open_alerts", "confirmed_fraud", "denied_today")})
check("dashboard: 24 monthly points", len(s["monthly"]) == 24 and s["monthly"]["inspections"].sum() > 0,
      f"{s['monthly']['month'].iloc[0]:%b %Y} - {s['monthly']['month'].iloc[-1]:%b %Y}")
check("dashboard: outcomes and 14 audit days", not s["outcomes"].empty and len(s["daily_audit"]) == 14)

al, total = db.alerts_page(None, "", 1, 10)
check("alerts: page 1 (OFFSET/FETCH)", len(al) == min(10, total) and total == s["open_alerts"] + s["closed_alerts"] + s["confirmed_fraud"],
      f"{len(al)} of {total}")
al2, total2 = db.alerts_page(None, "", 2, 10)
check("alerts: page 2 continues page 1", total2 == total and set(al2["alert_id"]).isdisjoint(al["alert_id"]), f"{len(al2)} rows")
oa, n_open = db.alerts_page("OPEN", "", 1, 50)
check("alerts: open filter", n_open == s["open_alerts"], f"{n_open} open")
hit, n_hit = db.alerts_page(None, "543620007", 1, 10)
check("alerts: search by DfT vehicle id", n_hit >= 1 and 543620007 in set(hit["dft_vehicle_id"]), f"{n_hit} match")

rep = db.vehicle_lookup(543620007)
check("vehicle lookup 543620007", rep is not None, f"vehicle_id={rep['info']['vehicle_id']}, risk {rep['score']} {rep['level']}")
hist = rep["history"]
check("vehicle: history has a flagged reading", (hist["inspection_status"] == "FLAGGED").any(), f"{len(hist)} rows")
check("vehicle: history 123123 -> 12324", {123123, 12324} <= set(hist["odometer_reading"].dropna().astype(int)))
check("vehicle: unknown id -> None", db.vehicle_lookup(999999999999) is None)
vid, how = db.resolve_vehicle(543620007)
check("resolve 543620007 by DfT id", vid == int(rep["info"]["vehicle_id"]) and how == "dft_vehicle_id")
try:
    db.vehicle_report(-5)
    check("unknown vehicle raises friendly error", False)
except db.FriendlyDbError as e:
    check("unknown vehicle -> ORA-20001 message", e.code == 20001, e.message)

types, outcomes, users = db.form_options()
check("form options", not types.empty and not outcomes.empty and {"INSPECTOR", "COMPLIANCE_OFFICER"} <= set(users["role"]))
check("latest inspections", len(db.latest_inspections(5)) == 5)

# write path 1: lower reading on a vehicle -> FLAGGED (rolled back afterwards)
insp = int(users[users["role"] == "INSPECTOR"].iloc[0]["user_id"])
try:
    iid, status, alert = db.record_inspection(vid, "NT", "P", TODAY, 4, 1000, "AB", insp, commit=False)
    check("record_inspection returns status", status in ("VERIFIED", "FLAGGED"), f"id {iid} {status}")
    check("lower reading is FLAGGED with alert", status == "FLAGGED" and alert is not None, str(alert))
except db.FriendlyDbError as e:
    # weekday/holiday trigger denial is a valid, clearly shown outcome
    check("record_inspection denied cleanly by a business rule", e.code is not None and 20000 <= e.code <= 20999, f"ORA-{e.code}: {e.message}")

# business-rule error through the app path (invalid reading)
try:
    db.record_inspection(vid, "NT", "P", TODAY, 4, -1, "AB", insp, commit=False)
    check("invalid reading rejected", False)
except db.FriendlyDbError as e:
    check("invalid reading -> ORA-20xxx text", e.code is not None and 20000 <= e.code <= 20999, f"ORA-{e.code}: {e.message}")

# write path 2: review an open alert, rolled back
if len(oa):
    off = int(users[users["role"] == "COMPLIANCE_OFFICER"].iloc[0]["user_id"])
    try:
        res = db.review_alert(int(oa.iloc[0]["alert_id"]), "CLOSED_TYPO", off, commit=False)
        check("review_alert returns status", res == "CLOSED_TYPO", res)
    except db.FriendlyDbError as e:
        check("review_alert denied cleanly by a business rule", e.code is not None and 20000 <= e.code <= 20999, f"ORA-{e.code}: {e.message}")

page1, n_log = db.audit_page(page=1, size=25)
check("audit: page of 25 (OFFSET/FETCH)", len(page1) == min(25, n_log), f"{n_log} entries")
den, n_den = db.audit_page(result="DENIED", page=1, size=25)
check("audit: denied filter", n_den > 0 and set(den["result"]) == {"DENIED"}, f"{n_den} denied")
byday = db.audit_by_day()
check("audit: by-day totals match", int(byday["allowed"].sum() + byday["denied"].sum()) == n_log)
tables, ops, who = db.audit_filter_options()
check("audit: filter options", "INSPECTION" in tables and "INSERT" in ops and len(who) > 0)
check("dashboard: recent activity", len(db.recent_audit(6)) == 6)

# Insights tab: the five window-function queries (read-only), run in parallel on the pool
ins = db.insights()
for name in ("lag", "rank", "running", "ntile", "lead"):
    check(f"insights: {name} returns rows", len(ins[name]) > 0, f"{len(ins[name])} rows")
check("insights: RANK top 10 makes", len(ins["rank"]) == 10)
check("insights: NTILE 4 quartiles", len(ins["ntile"]) == 4)

after = counts()
check("data unchanged (rolled back)", before == after, f"before {before} after {after}")
print("RESULT:", "ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
