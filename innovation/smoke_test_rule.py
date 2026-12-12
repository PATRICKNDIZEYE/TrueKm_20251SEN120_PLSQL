# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
# Purpose: proves the app against the REAL Phase VI triggers. Run 1: test clock on Monday 2026-12-14 -> record_inspection must be denied with the clean
# ORA-20101 text the app shows. Run 2: clock cleared (real date) -> on a non-holiday weekend record_inspection must succeed (rolled back).
# The test clock is session-level, so db.connect is wrapped to set the clock right after every connection; nothing in db.py/app.py is changed.
# Run: TKM_DB_PASSWORD=... python3 -I innovation/smoke_test_rule.py   (the password is only read from the environment)
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db  # noqa: E402

CLOCK = None  # None = real clock
_real_connect = db.connect


def connect_with_clock():
    conn = _real_connect()
    if CLOCK:
        cur = conn.cursor()
        cur.execute("BEGIN truekm_security_pkg.set_test_clock(TO_DATE(:d,'YYYY-MM-DD')); END;", {"d": CLOCK})
    return conn


db.connect = connect_with_clock


def app_message(err):
    """Same text app.py show_error() puts in st.error() for a business-rule error."""
    if err.code and 20000 <= err.code <= 20999:
        return f"Business rule (ORA-{err.code}): {err.message}"
    return err.message


def counts():
    return db.query("SELECT (SELECT COUNT(*) FROM inspection) i, (SELECT COUNT(*) FROM odometer_alert) a FROM dual").iloc[0].tolist()


def last_audit():
    return db.query("""SELECT audit_id, db_user, operation, result, reason FROM
                       (SELECT * FROM audit_log WHERE table_name = 'INSPECTION' ORDER BY audit_id DESC) WHERE ROWNUM <= 1""").iloc[0].tolist()


fails = []


def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info else ""))
    if not cond:
        fails.append(name)


before = counts()
print("DB user:", db.settings()["user"], "| counts before (inspection, alert):", before)
vid, _ = db.resolve_vehicle(543620007)
insp = int(db.users("INSPECTOR").iloc[0]["user_id"])
real_today = dt.date.today()
print("Real date:", real_today.strftime("%a %Y-%m-%d"))

# Run 1: simulated weekday
CLOCK = "2026-12-14"
print(f"\n== RUN 1: test clock {CLOCK} (Monday) ==")
try:
    db.record_inspection(vid, "NT", "P", real_today, 4, 1000, "AB", insp, commit=False)
    check("weekday record_inspection denied", False, "it succeeded")
except db.FriendlyDbError as e:
    print("APP SHOWS (st.error):", app_message(e))
    check("weekday denied with ORA-20101 WEEKDAY text", e.code == 20101 and "weekdays" in e.message, f"ORA-{e.code}")
    check("message is clean (no stack trace / no ORA-06512)", "ORA-06512" not in e.message and "\n" not in e.message)
CLOCK = None
a = last_audit()
print("AUDIT_LOG latest INSPECTION row (id, user, operation, result, reason):", a)
check("attempt audited as DENIED by the app's DB user", a[1] == db.settings()["user"].upper() and a[3] == "DENIED" and a[4] == "WEEKDAY")

# Run 2: real clock
print(f"\n== RUN 2: clock cleared, real date {real_today:%a %Y-%m-%d} ==")
try:
    iid, status, alert = db.record_inspection(vid, "NT", "P", real_today, 4, 1000, "AB", insp, commit=False)
    check("real-clock record_inspection succeeds (rolled back)", status in ("VERIFIED", "FLAGGED"), f"id {iid} {status}")
except db.FriendlyDbError as e:
    print("APP SHOWS (st.error):", app_message(e))
    ok = real_today.weekday() < 5 or e.code == 20102
    check(f"real-clock denial is only expected on a weekday/holiday ({real_today:%a})", ok, f"ORA-{e.code}")
a = last_audit()
print("AUDIT_LOG latest INSPECTION row:", a)

after = counts()
check("data unchanged (rolled back)", before == after, f"before {before} after {after}")
print("RESULT:", "ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
