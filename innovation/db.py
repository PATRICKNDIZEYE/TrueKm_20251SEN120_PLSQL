# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: all database access of the TrueKm Streamlit app. Bind variables / callproc only, no string-built SQL.
# The app only CALLS the PL/SQL package truekm_pkg; business rules (and the Phase VI triggers) stay in the database.
import os
import re
from contextlib import contextmanager

import oracledb
import pandas as pd

PDB_NAME = "c_20251sen120_patrick_tkm_db"


class FriendlyDbError(Exception):
    """A database error reduced to the message a user should read (no stack trace)."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code        # e.g. 20012, or None
        self.message = message


def _setting(name, default=None):
    """Environment variable first, then .streamlit/secrets.toml (section [oracle]); never a hard-coded password."""
    env = os.environ.get("TKM_DB_" + name.upper())
    if env:
        return env
    try:
        import streamlit as st
        return st.secrets["oracle"][name]
    except Exception:
        return default


def settings():
    return {
        "user": _setting("user", "PATRICK_ADMIN"),
        "password": _setting("password"),
        "host": _setting("host", "localhost"),
        "port": int(_setting("port", 1521)),
        "service": _setting("service", PDB_NAME),
    }


def connect():
    s = settings()
    if not s["password"]:
        raise FriendlyDbError(None, "No database password configured. Set TKM_DB_PASSWORD or fill .streamlit/secrets.toml.")
    try:
        return oracledb.connect(user=s["user"], password=s["password"],
                                dsn=f"{s['host']}:{s['port']}/{s['service']}")
    except oracledb.Error as exc:
        raise friendly(exc, "Cannot connect to the PDB. Is Docker/Oracle running? ") from None


_ORA = re.compile(r"ORA-(\d{5}): ([^\n]*)")


def friendly(exc, prefix=""):
    """Turn an oracledb error into a FriendlyDbError. Prefers the first ORA-20xxx text (PL/SQL / trigger rule)."""
    text = str(exc)
    matches = _ORA.findall(text)
    for code, msg in matches:
        if code.startswith("20"):
            return FriendlyDbError(int(code), msg.strip())
    if matches:
        code, msg = matches[0]
        return FriendlyDbError(int(code), prefix + f"ORA-{code}: {msg.strip()}")
    return FriendlyDbError(None, prefix + text.splitlines()[0] if text else prefix + "database error")


@contextmanager
def session():
    """Open a connection; COMMIT after the block succeeds, ROLLBACK on any error (the package never commits)."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except oracledb.Error as exc:
        conn.rollback()
        raise friendly(exc) from None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _df(cur):
    cols = [d[0].lower() for d in cur.description]
    return pd.DataFrame(cur.fetchall(), columns=cols)


def query(sql, params=None):
    with session() as conn:
        cur = conn.cursor()
        cur.execute(sql, params or {})
        return _df(cur)


# ---------------------------------------------------------------- read paths
def ping():
    """True when the PDB answers (header connection pill)."""
    try:
        return int(query("SELECT 1 AS ok FROM dual").iloc[0]["ok"]) == 1
    except FriendlyDbError:
        return False


def rule_status():
    """Today's Phase VI rule from truekm_security_pkg: (reason, day label). reason None = changes allowed,
    'WEEKDAY' / 'HOLIDAY' = the triggers deny INSERT/UPDATE/DELETE today."""
    df = query("""SELECT truekm_security_pkg.restriction_reason() AS reason,
                         TO_CHAR(truekm_security_pkg.effective_date(), :fmt, :nls) AS day_label
                  FROM dual""", {"fmt": "Dy DD Mon YYYY", "nls": "NLS_DATE_LANGUAGE=ENGLISH"})
    r = df.iloc[0]
    return r["reason"], r["day_label"]


def kpis():
    df = query("""SELECT (SELECT COUNT(*) FROM inspection) AS inspections,
                         (SELECT COUNT(*) FROM vehicle) AS vehicles,
                         (SELECT COUNT(*) FROM odometer_alert WHERE status = :s1) AS open_alerts,
                         (SELECT COUNT(*) FROM odometer_alert WHERE status = :s2) AS confirmed_frauds,
                         (SELECT COUNT(*) FROM audit_log WHERE result = :s3
                                 AND action_date >= TRUNC(SYSDATE) AND action_date < TRUNC(SYSDATE) + 1) AS denied_today
                  FROM dual""", {"s1": "OPEN", "s2": "CONFIRMED_FRAUD", "s3": "DENIED"})
    return df.iloc[0].to_dict()


def resolve_vehicle(any_id):
    """Accept dft_vehicle_id or vehicle_id. The DfT id wins when both match. Returns (vehicle_id, how) or None."""
    df = query("SELECT vehicle_id, dft_vehicle_id FROM vehicle WHERE dft_vehicle_id = :a OR vehicle_id = :a",
               {"a": int(any_id)})
    if df.empty:
        return None
    hit = df[df["dft_vehicle_id"] == int(any_id)]
    if not hit.empty:
        return int(hit.iloc[0]["vehicle_id"]), "dft_vehicle_id"
    return int(df.iloc[0]["vehicle_id"]), "vehicle_id"


def vehicle_info(vehicle_id):
    return query("""SELECT make_name, model_name, fuel_type_name, first_use_date
                    FROM vw_vehicle_history WHERE vehicle_id = :v FETCH FIRST 1 ROWS ONLY""", {"v": vehicle_id})


def vehicle_report(vehicle_id):
    """truekm_pkg.vehicle_history_report -> (history DataFrame, risk score, risk level). Read-only."""
    with session() as conn:
        cur = conn.cursor()
        ref = conn.cursor()
        score = cur.var(oracledb.DB_TYPE_NUMBER)
        level = cur.var(oracledb.DB_TYPE_VARCHAR)
        cur.callproc("truekm_pkg.vehicle_history_report", [vehicle_id, ref, score, level])
        df = _df(ref)
        last = cur.callfunc("truekm_pkg.get_last_reading", oracledb.DB_TYPE_NUMBER, [vehicle_id])
        return df, int(score.getvalue() or 0), level.getvalue(), last


def open_alerts():
    return alerts_by_status("OPEN")


def alerts_by_status(status):
    return query("""SELECT a.alert_id, a.created_at, f.vehicle_id,
                           p.inspection_id AS prev_inspection, p.test_date AS prev_date, p.odometer_reading AS prev_reading,
                           f.inspection_id AS flagged_inspection, f.test_date AS flagged_date, f.odometer_reading AS flagged_reading,
                           p.odometer_reading - f.odometer_reading AS drop_km, a.status
                    FROM odometer_alert a
                    JOIN inspection f ON f.inspection_id = a.flagged_inspection_id
                    JOIN inspection p ON p.inspection_id = a.previous_inspection_id
                    WHERE a.status = :st
                    ORDER BY a.created_at DESC, a.alert_id DESC""", {"st": status})


def users(role):
    return query("SELECT user_id, username FROM app_user WHERE role = :r AND is_active = :y ORDER BY user_id",
                 {"r": role, "y": "Y"})


def lookups():
    return (query("SELECT test_type_code, test_type_name FROM test_type ORDER BY 1"),
            query("SELECT test_outcome_code, outcome_name FROM test_outcome ORDER BY 1"))


def audit_log(limit=50):
    """Latest attempts. username = the APP_USER name, else the database account that made the attempt."""
    return query("""SELECT * FROM (
                      SELECT l.audit_id, l.action_date, COALESCE(u.username, l.db_user) AS username, l.table_name,
                             l.operation, l.result, l.reason, l.record_key, l.detail
                      FROM audit_log l LEFT JOIN app_user u ON u.user_id = l.user_id
                      ORDER BY l.audit_id DESC)
                    WHERE ROWNUM <= :n""", {"n": int(limit)})


def latest_denial(table_name):
    """Newest DENIED audit row for a table (shown under a trigger denial)."""
    return query("""SELECT * FROM (SELECT audit_id, action_date, reason FROM audit_log
                                   WHERE table_name = :t AND result = :r ORDER BY audit_id DESC)
                    WHERE ROWNUM <= 1""", {"t": table_name, "r": "DENIED"})


def audit_counts():
    return query("""SELECT result, operation, COUNT(*) AS attempts FROM audit_log GROUP BY result, operation
                    ORDER BY result, operation""")


# ---------------------------------------------------------------- Insights (read-only, Phase V window functions)
# Same logic as plsql/analytics/01..05; constants so the app can show the snippet. Bind variables only.
def insight_lag():
    """LAG: every reading lower than the previous reading of the same vehicle (analytics 01)."""
    return query("""SELECT * FROM (
                      SELECT i.vehicle_id, mk.make_name, md.model_name, i.test_date, i.odometer_reading,
                             LAG(i.odometer_reading) OVER (PARTITION BY i.vehicle_id ORDER BY i.test_date, i.inspection_id) AS previous_reading,
                             i.odometer_reading - LAG(i.odometer_reading) OVER (PARTITION BY i.vehicle_id ORDER BY i.test_date, i.inspection_id) AS change_miles,
                             a.status AS alert_status
                      FROM   inspection i
                      JOIN   vehicle v ON v.vehicle_id = i.vehicle_id
                      JOIN   model md ON md.model_id = v.model_id
                      JOIN   make mk ON mk.make_id = md.make_id
                      LEFT JOIN odometer_alert a ON a.flagged_inspection_id = i.inspection_id
                      WHERE  i.odometer_reading IS NOT NULL AND i.status <> :arch)
                    WHERE change_miles < 0
                    ORDER BY change_miles""", {"arch": "ARCHIVED"})


def insight_rank(min_tests=50, top_n=10):
    """RANK / DENSE_RANK: makes by flagged-reading rate, only makes with >= min_tests inspections (analytics 02)."""
    return query("""SELECT make_name, inspections, flagged, failed,
                           ROUND(1000 * flagged / inspections, 1) AS alerts_per_1000,
                           ROUND(100 * failed / inspections, 1) AS failed_pct,
                           RANK() OVER (ORDER BY flagged / inspections DESC) AS alert_rank,
                           DENSE_RANK() OVER (ORDER BY failed / inspections DESC) AS failure_rank
                    FROM  (SELECT mk.make_name, COUNT(*) AS inspections,
                                  SUM(CASE WHEN i.status = :fl THEN 1 ELSE 0 END) AS flagged,
                                  SUM(CASE WHEN i.test_outcome_code = :fo THEN 1 ELSE 0 END) AS failed
                           FROM   inspection i
                           JOIN   vehicle v ON v.vehicle_id = i.vehicle_id
                           JOIN   model md ON md.model_id = v.model_id
                           JOIN   make mk ON mk.make_id = md.make_id
                           GROUP  BY mk.make_name
                           HAVING COUNT(*) >= :min_n)
                    ORDER  BY alert_rank, failure_rank, make_name
                    FETCH FIRST :top_n ROWS ONLY""",
                 {"fl": "FLAGGED", "fo": "F", "min_n": int(min_tests), "top_n": int(top_n)})


def insight_running():
    """SUM() OVER (ORDER BY month): cumulative inspections per month (analytics 03)."""
    return query("""SELECT month_start, inspections, flagged,
                           SUM(inspections) OVER (ORDER BY month_start) AS running_total
                    FROM  (SELECT TRUNC(test_date, 'MM') AS month_start, COUNT(*) AS inspections,
                                  SUM(CASE WHEN status = :fl THEN 1 ELSE 0 END) AS flagged
                           FROM   inspection GROUP BY TRUNC(test_date, 'MM'))
                    ORDER  BY month_start""", {"fl": "FLAGGED"})


def insight_ntile():
    """NTILE(4): quartiles of miles per year per vehicle (analytics 04)."""
    return query("""WITH per_vehicle AS (
                      SELECT vehicle_id,
                             ROUND((MAX(odometer_reading) KEEP (DENSE_RANK LAST ORDER BY test_date, inspection_id)
                                  - MAX(odometer_reading) KEEP (DENSE_RANK FIRST ORDER BY test_date, inspection_id))
                                  / ((MAX(test_date) - MIN(test_date)) / 365.25)) AS miles_per_year
                      FROM   inspection
                      WHERE  odometer_reading IS NOT NULL AND status <> :arch
                      GROUP  BY vehicle_id
                      HAVING COUNT(*) >= 2 AND MAX(test_date) > MIN(test_date)),
                    ranked AS (
                      SELECT vehicle_id, miles_per_year, NTILE(4) OVER (ORDER BY miles_per_year) AS quartile
                      FROM   per_vehicle)
                    SELECT quartile, COUNT(*) AS vehicles, MIN(miles_per_year) AS min_miles_year,
                           MEDIAN(miles_per_year) AS median_miles_year, MAX(miles_per_year) AS max_miles_year,
                           SUM(CASE WHEN miles_per_year < 0 THEN 1 ELSE 0 END) AS negatives
                    FROM   ranked GROUP BY quartile ORDER BY quartile""", {"arch": "ARCHIVED"})


def insight_lead():
    """LEAD: days from each test to the next test of the same vehicle (analytics 05)."""
    return query("""SELECT vehicle_id, gap_days
                    FROM  (SELECT vehicle_id,
                                  LEAD(test_date) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) - test_date AS gap_days,
                                  LEAD(odometer_reading) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) AS next_reading
                           FROM   inspection WHERE odometer_reading IS NOT NULL AND status <> :arch)
                    WHERE  gap_days > 0 AND next_reading IS NOT NULL
                    ORDER  BY gap_days DESC, vehicle_id""", {"arch": "ARCHIVED"})


# ---------------------------------------------------------------- write paths (PL/SQL only, commit on success)
def _set_clock(cur, clock):
    """Session-level test clock of truekm_security_pkg (dies with the connection). None = real date."""
    if clock is not None:
        cur.callproc("truekm_security_pkg.set_test_clock", [clock])


def record_inspection(vehicle_id, test_type, outcome, test_date, test_class, reading, postcode, user_id, commit=True,
                      clock=None):
    """Calls truekm_pkg.record_inspection. Returns (inspection_id, status, alert row or None).
    commit=False rolls back at the end (smoke test and the app's rehearsal mode, so no data is kept).
    clock=date runs the call with the package test clock on that date (demo of the weekday denial)."""
    conn = connect()
    try:
        cur = conn.cursor()
        _set_clock(cur, clock)
        iid = cur.var(oracledb.DB_TYPE_NUMBER)
        st = cur.var(oracledb.DB_TYPE_VARCHAR)
        cur.callproc("truekm_pkg.record_inspection",
                     [vehicle_id, test_type, outcome, test_date, test_class, reading, postcode, user_id, iid, st])
        inspection_id, status = int(iid.getvalue()), st.getvalue()
        alert = None
        if status == "FLAGGED":
            cur.execute("""SELECT a.alert_id, a.status, p.odometer_reading, p.test_date
                           FROM odometer_alert a JOIN inspection p ON p.inspection_id = a.previous_inspection_id
                           WHERE a.flagged_inspection_id = :i""", {"i": inspection_id})
            alert = cur.fetchone()
        if commit:
            conn.commit()
        else:
            conn.rollback()
        return inspection_id, status, alert
    except oracledb.Error as exc:
        conn.rollback()
        raise friendly(exc) from None
    finally:
        conn.close()


def review_alert(alert_id, decision, reviewer_id, commit=True, clock=None):
    conn = connect()
    try:
        cur = conn.cursor()
        _set_clock(cur, clock)
        out = cur.var(oracledb.DB_TYPE_VARCHAR)
        cur.callproc("truekm_pkg.review_alert", [alert_id, decision, reviewer_id, None, out])
        status = out.getvalue()
        if commit:
            conn.commit()
        else:
            conn.rollback()
        return status
    except oracledb.Error as exc:
        conn.rollback()
        raise friendly(exc) from None
    finally:
        conn.close()
