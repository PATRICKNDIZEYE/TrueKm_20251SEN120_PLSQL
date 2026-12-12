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
def kpis():
    df = query("""SELECT (SELECT COUNT(*) FROM inspection) AS inspections,
                         (SELECT COUNT(*) FROM vehicle) AS vehicles,
                         (SELECT COUNT(*) FROM odometer_alert WHERE status = :s1) AS open_alerts,
                         (SELECT COUNT(*) FROM odometer_alert WHERE status = :s2) AS confirmed_frauds
                  FROM dual""", {"s1": "OPEN", "s2": "CONFIRMED_FRAUD"})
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
    return query("""SELECT * FROM (
                      SELECT l.audit_id, l.action_date, u.username, l.table_name, l.operation, l.result, l.record_key, l.detail
                      FROM audit_log l LEFT JOIN app_user u ON u.user_id = l.user_id
                      ORDER BY l.audit_id DESC)
                    WHERE ROWNUM <= :n""", {"n": int(limit)})


def audit_counts():
    return query("""SELECT result, operation, COUNT(*) AS attempts FROM audit_log GROUP BY result, operation
                    ORDER BY result, operation""")


# ---------------------------------------------------------------- write paths (PL/SQL only, commit on success)
def record_inspection(vehicle_id, test_type, outcome, test_date, test_class, reading, postcode, user_id, commit=True):
    """Calls truekm_pkg.record_inspection. Returns (inspection_id, status, alert row or None).
    commit=False rolls back at the end (used by the smoke test so no data is kept)."""
    conn = connect()
    try:
        cur = conn.cursor()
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


def review_alert(alert_id, decision, reviewer_id, commit=True):
    conn = connect()
    try:
        cur = conn.cursor()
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
