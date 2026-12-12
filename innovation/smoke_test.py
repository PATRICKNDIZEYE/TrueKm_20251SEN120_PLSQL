# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: smoke test of every page's DB call against the real PDB. Writes are rolled back (commit=False), so the data
# stays at its original counts. Run: TKM_DB_PASSWORD=... innovation/.venv/bin/python innovation/smoke_test.py
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db  # noqa: E402

fails = []


def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info else ""))
    if not cond:
        fails.append(name)


def counts():
    return db.query("SELECT (SELECT COUNT(*) FROM inspection) i, (SELECT COUNT(*) FROM odometer_alert) a FROM dual").iloc[0].tolist()


# "today" = the database's own effective date (truekm_security_pkg), so the test does not depend on host/DB clock drift
TODAY = db.query("SELECT TRUNC(truekm_security_pkg.effective_date()) AS d FROM dual").iloc[0]["d"].date()
before = counts()
k = db.kpis()
check("KPI header", k["inspections"] > 0 and k["vehicles"] > 0 and k["denied_today"] >= 0, str(k))
check("header pill: ping", db.ping() is True)
reason, day = db.rule_status()
check("sidebar badge: rule_status", reason in (None, "WEEKDAY", "HOLIDAY"), f"{day}: {reason or 'allowed'}")

vid, how = db.resolve_vehicle(543620007)
check("resolve 543620007", vid is not None, f"vehicle_id={vid} via {how}")
hist, score, level, last = db.vehicle_report(vid)
drop = (hist["odometer_reading"].diff() < 0).any() or (hist["inspection_status"] == "FLAGGED").any()
check("buyer: history has flagged/drop", drop, f"{len(hist)} rows, risk {score} {level}, last valid {last}")
check("buyer: history 123123 -> 12324", {123123, 12324} <= set(hist["odometer_reading"].dropna().astype(int)))
check("buyer: vehicle_info", not db.vehicle_info(vid).empty)
try:
    db.vehicle_report(-5)
    check("unknown vehicle raises friendly error", False)
except db.FriendlyDbError as e:
    check("unknown vehicle -> ORA-20001 message", e.code == 20001, e.message)

oa = db.open_alerts()
check("review: open alerts listed", len(oa) == k["open_alerts"], f"{len(oa)} open")
check("users by role", not db.users("INSPECTOR").empty and not db.users("COMPLIANCE_OFFICER").empty)
t, o = db.lookups()
check("lookups", not t.empty and not o.empty)

# write path 1: lower reading on a vehicle -> FLAGGED (rolled back afterwards)
insp = int(db.users("INSPECTOR").iloc[0]["user_id"])
try:
    iid, status, alert = db.record_inspection(vid, "NT", "P", TODAY, 4, 1000, "AB", insp, commit=False)
    check("record_inspection returns status", status in ("VERIFIED", "FLAGGED"), f"id {iid} {status}")
    check("lower reading is FLAGGED with alert", status == "FLAGGED" and alert is not None, str(alert))
except db.FriendlyDbError as e:
    # weekday/holiday trigger denial is a valid, clearly shown outcome
    check("record_inspection denied cleanly by a business rule", e.code is not None and 20000 <= e.code <= 20999, f"ORA-{e.code}: {e.message}")

# inspector denial card: same call with the package test clock on a Monday -> trigger denies (ORA-20101), audited
monday = TODAY + dt.timedelta(days=(7 - TODAY.weekday()) % 7 or 7)
try:
    db.record_inspection(vid, "NT", "P", TODAY, 4, 1000, "AB", insp, commit=False, clock=monday)
    check("simulated weekday is denied", False, "it succeeded")
except db.FriendlyDbError as e:
    check("simulated weekday -> ORA-20101 denial", e.code == 20101, f"ORA-{e.code}: {e.message}")
    den = db.latest_denial("INSPECTION")
    check("denial written to AUDIT_LOG", not den.empty and den.iloc[0]["reason"] == "WEEKDAY", f"audit_id {int(den.iloc[0]['audit_id'])}")

# business-rule error through the app path (invalid reading)
try:
    db.record_inspection(vid, "NT", "P", TODAY, 4, -1, "AB", insp, commit=False)
    check("invalid reading rejected", False)
except db.FriendlyDbError as e:
    check("invalid reading -> ORA-20xxx text", e.code is not None and 20000 <= e.code <= 20999, f"ORA-{e.code}: {e.message}")

# write path 2: review an open alert, rolled back
if len(oa):
    off = int(db.users("COMPLIANCE_OFFICER").iloc[0]["user_id"])
    try:
        res = db.review_alert(int(oa.iloc[0]["alert_id"]), "CLOSED_TYPO", off, commit=False)
        check("review_alert returns status", res == "CLOSED_TYPO", res)
    except db.FriendlyDbError as e:
        check("review_alert denied cleanly by a business rule", e.code is not None and 20000 <= e.code <= 20999, f"ORA-{e.code}: {e.message}")

log = db.audit_log(10)
cnt = db.audit_counts()
check("audit log query", log is not None and cnt is not None, f"{len(log)} rows")

# Insights page: the five Phase V window-function queries (read-only)
for name, fn in [("LAG", db.insight_lag), ("RANK", db.insight_rank), ("SUM OVER", db.insight_running),
                 ("NTILE", db.insight_ntile), ("LEAD", db.insight_lead)]:
    df = fn()
    check(f"insights: {name} returns rows", len(df) > 0, f"{len(df)} rows")
check("insights: RANK top 10 makes", len(db.insight_rank()) == 10)
check("insights: NTILE 4 quartiles", len(db.insight_ntile()) == 4)

after = counts()
check("data unchanged (rolled back)", before == after, f"before {before} after {after}")
print("RESULT:", "ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
