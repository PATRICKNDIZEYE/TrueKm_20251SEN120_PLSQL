# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
# Purpose: proves the app's write path against the REAL Phase VI triggers. Run 1: on a dedicated session the test sets the
# package test clock to Monday 2026-12-14 directly with SQL, then calls db.record_inspection on that session -> it must be
# denied with the clean ORA-20101 text and audited as DENIED. Run 2: real clock on the pooled session -> on a non-holiday
# weekend the call must succeed (rolled back). The test clock never touches the app's pool.
# Run: TKM_DB_PASSWORD=... innovation/.venv/bin/python innovation/smoke_test_rule.py   (the password is only read from the environment)
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.getLogger("streamlit.runtime.caching.cache_data_api").disabled = True   # "no runtime" notes outside `streamlit run`
import db  # noqa: E402

db.log.setLevel(logging.WARNING)

CLOCK = "2026-12-14"   # a Monday


def counts():
    return db.query("SELECT (SELECT COUNT(*) FROM inspection) i, (SELECT COUNT(*) FROM odometer_alert) a FROM dual",
                    rows=1).iloc[0].tolist()


def last_audit():
    return db.query("""SELECT audit_id, db_user, operation, result, reason FROM audit_log
                       WHERE table_name = :t ORDER BY audit_id DESC FETCH FIRST 1 ROWS ONLY""",
                    {"t": "INSPECTION"}, rows=1).iloc[0].tolist()


def policy_text(msg):
    """Same sentence app.py shows under 'Change blocked by policy'."""
    text = msg.split(":", 1)[1].strip() if msg.lower().startswith("truekm rule:") else msg
    return text[:1].upper() + text[1:]


fails = []


def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info else ""))
    if not cond:
        fails.append(name)


before = counts()
print("DB user:", db.settings()["user"], "| counts before (inspection, alert):", before)
vid, _ = db.resolve_vehicle(543620007)
_, _, users = db.form_options()
insp = int(users[users["role"] == "INSPECTOR"].iloc[0]["user_id"])
real_today = db.header_status()["today"]
print("Database date:", real_today.strftime("%a %Y-%m-%d"))

# Run 1: test clock set by SQL on a dedicated (non-pooled) session
print(f"\n== RUN 1: test clock {CLOCK} (Monday), set with SQL on a dedicated session ==")
conn = db.connect()
try:
    conn.cursor().execute("BEGIN truekm_security_pkg.set_test_clock(TO_DATE(:d, 'YYYY-MM-DD')); END;", {"d": CLOCK})
    try:
        db.record_inspection(vid, "NT", "P", real_today, 4, 1000, "AB", insp, commit=False, conn=conn)
        check("weekday record_inspection denied", False, "it succeeded")
    except db.FriendlyDbError as e:
        print("APP SHOWS: Change blocked by policy:", policy_text(e.message), f"(ORA-{e.code})")
        check("weekday denied with ORA-20101 WEEKDAY text", e.code == 20101 and "weekdays" in e.message, f"ORA-{e.code}")
        check("message is clean (no stack trace / no ORA-06512)", "ORA-06512" not in e.message and "\n" not in e.message)
    conn.cursor().execute("BEGIN truekm_security_pkg.clear_test_clock; END;")
finally:
    conn.close()
a = last_audit()
print("AUDIT_LOG latest INSPECTION row (id, user, operation, result, reason):", a)
check("attempt audited as DENIED by the app's DB user", a[1] == db.settings()["user"].upper() and a[3] == "DENIED" and a[4] == "WEEKDAY",
      f"audit entry #{a[0]}")

# Run 2: real clock on the app's pool
print(f"\n== RUN 2: real date {real_today:%a %Y-%m-%d}, pooled session ==")
try:
    iid, status, alert = db.record_inspection(vid, "NT", "P", real_today, 4, 1000, "AB", insp, commit=False)
    check("real-clock record_inspection succeeds (rolled back)", status in ("VERIFIED", "FLAGGED"), f"id {iid} {status}")
except db.FriendlyDbError as e:
    print("APP SHOWS: Change blocked by policy:", policy_text(e.message), f"(ORA-{e.code})")
    ok = real_today.weekday() < 5 or e.code == 20102
    check(f"real-clock denial is only expected on a weekday/holiday ({real_today:%a})", ok, f"ORA-{e.code}")
a = last_audit()
print("AUDIT_LOG latest INSPECTION row:", a)
db.header_status.clear()
check("pool session has no test clock left", db.header_status()["today"] == real_today)

after = counts()
check("data unchanged (rolled back)", before == after, f"before {before} after {after}")
print("RESULT:", "ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
