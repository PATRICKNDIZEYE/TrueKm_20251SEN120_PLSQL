# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: all database access of the TrueKm Streamlit app.
# - One python-oracledb connection pool (thin mode) per server process, cached with st.cache_resource.
# - Every read is cached with st.cache_data (TTL 30-300 s); a successful write clears only the caches it affects.
# - The dashboard numbers come from ONE round trip (a single SELECT with scalar subqueries).
# - Tables are paged in the database with OFFSET / FETCH and bind variables.
# Bind variables / callproc only, no string-built SQL. Business rules stay in PL/SQL (truekm_pkg + triggers).
import datetime as dt
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import oracledb
import pandas as pd
import streamlit as st

PDB_NAME = "c_20251sen120_patrick_tkm_db"

log = logging.getLogger("truekm")
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s %(name)s %(message)s", "%H:%M:%S"))
    log.addHandler(_h)
    log.setLevel(logging.INFO)
    log.propagate = False


class FriendlyDbError(Exception):
    """A database error reduced to the message a user should read (no stack trace)."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code        # e.g. 20101, or None
        self.message = message


def _setting(name, default=None):
    """Environment variable first, then .streamlit/secrets.toml (section [oracle]); never a hard-coded password."""
    env = os.environ.get("TKM_DB_" + name.upper())
    if env:
        return env
    try:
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


def _dsn(s):
    return f"{s['host']}:{s['port']}/{s['service']}"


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


# ---------------------------------------------------------------- connections
@st.cache_resource(show_spinner=False)
def pool():
    """The one connection pool of this server process (thin mode, 1-4 sessions). Created on first use."""
    s = settings()
    if not s["password"]:
        raise FriendlyDbError(None, "No database password configured. Set TKM_DB_PASSWORD or fill .streamlit/secrets.toml.")
    t = time.perf_counter()
    try:
        p = oracledb.create_pool(user=s["user"], password=s["password"], dsn=_dsn(s), min=1, max=4, increment=1,
                                 getmode=oracledb.POOL_GETMODE_WAIT, wait_timeout=20000, ping_interval=60)
    except oracledb.Error as exc:
        raise friendly(exc, "Cannot connect to the database. ") from None
    log.info("pool created min=1 max=4 in %.0f ms", (time.perf_counter() - t) * 1000)
    return p


def connect():
    """A standalone (non-pooled) connection. Only used by the tests, e.g. for a session-level test clock."""
    s = settings()
    if not s["password"]:
        raise FriendlyDbError(None, "No database password configured. Set TKM_DB_PASSWORD or fill .streamlit/secrets.toml.")
    try:
        return oracledb.connect(user=s["user"], password=s["password"], dsn=_dsn(s))
    except oracledb.Error as exc:
        raise friendly(exc, "Cannot connect to the database. ") from None


@contextmanager
def session(conn=None):
    """A pooled session; COMMIT after the block succeeds, ROLLBACK on any error (the package never commits).
    conn=<connection> runs the block on a caller-owned session instead (the caller commits / closes)."""
    if conn is not None:
        try:
            yield conn
        except oracledb.Error as exc:
            conn.rollback()
            raise friendly(exc) from None
        return
    try:
        c = pool().acquire()
    except oracledb.Error as exc:
        raise friendly(exc, "Cannot connect to the database. ") from None
    try:
        yield c
        c.commit()
    except oracledb.Error as exc:
        c.rollback()
        raise friendly(exc) from None
    except Exception:
        c.rollback()
        raise
    finally:
        pool().release(c)


def _df(cur):
    cols = [d[0].lower() for d in cur.description]
    return pd.DataFrame(cur.fetchall(), columns=cols)


def _run(cur, sql, params, rows):
    """Execute with fetch sizes that match the expected result: one round trip for small results."""
    cur.prefetchrows = rows + 1
    cur.arraysize = max(rows, 1)
    cur.execute(sql, params or {})
    return _df(cur)


def query(sql, params=None, rows=100, label="query"):
    """Uncached read (tests, ad-hoc). rows = expected size of the result, used for arraysize / prefetchrows."""
    t = time.perf_counter()
    with session() as conn:
        df = _run(conn.cursor(), sql, params, rows)
    log.info("db %-18s %5.0f ms  %d rows", label, (time.perf_counter() - t) * 1000, len(df))
    return df


# ---------------------------------------------------------------- header status (every page, 30 s)
@st.cache_data(ttl=30, show_spinner=False)
def header_status():
    """Change policy read live from truekm_security_pkg plus the container name. reason None = writes allowed,
    'WEEKDAY' / 'HOLIDAY' = the triggers deny INSERT/UPDATE/DELETE today."""
    r = query("""SELECT truekm_security_pkg.restriction_reason() AS reason,
                        TO_CHAR(truekm_security_pkg.effective_date(), :fmt, :nls) AS day_label,
                        TRUNC(truekm_security_pkg.effective_date()) AS today,
                        SYS_CONTEXT(:ns, :attr) AS con_name
                 FROM dual""", {"fmt": "Dy DD Mon YYYY", "nls": "NLS_DATE_LANGUAGE=ENGLISH",
                                "ns": "USERENV", "attr": "CON_NAME"}, rows=1, label="header_status").iloc[0]
    return {"reason": r["reason"], "day": r["day_label"], "today": pd.Timestamp(r["today"]).date(),
            "con_name": str(r["con_name"]).lower(),
            "checked_at": dt.datetime.now()}


# ---------------------------------------------------------------- dashboard (ONE round trip)
_SUMMARY_SQL = """
WITH last_m AS (SELECT TRUNC(MAX(test_date), 'MM') AS mx FROM inspection),
     months AS (SELECT ADD_MONTHS(mx, 1 - LEVEL) AS m FROM last_m CONNECT BY LEVEL <= :n_months),
     days   AS (SELECT TRUNC(SYSDATE) + 1 - LEVEL AS d FROM dual CONNECT BY LEVEL <= :n_days)
SELECT (SELECT COUNT(*) FROM inspection)                                       AS inspections,
       (SELECT COUNT(*) FROM vehicle)                                          AS vehicles,
       (SELECT COUNT(*) FROM inspection WHERE status = :flagged)               AS flagged,
       (SELECT COUNT(*) FROM odometer_alert WHERE status = :st_open)           AS open_alerts,
       (SELECT COUNT(*) FROM odometer_alert WHERE status = :st_typo)           AS closed_alerts,
       (SELECT COUNT(*) FROM odometer_alert WHERE status = :st_fraud)          AS confirmed_fraud,
       (SELECT COUNT(*) FROM audit_log WHERE result = :denied
                AND action_date >= TRUNC(SYSDATE) AND action_date < TRUNC(SYSDATE) + 1) AS denied_today,
       (SELECT COUNT(*) FROM audit_log WHERE action_date >= TRUNC(SYSDATE)
                AND action_date < TRUNC(SYSDATE) + 1)                          AS attempts_today,
       -- month;inspections;flagged;vehicles first tested that month, oldest first
       (SELECT LISTAGG(TO_CHAR(mo.m, 'YYYY-MM') || ';' || NVL(x.n, 0) || ';' || NVL(x.f, 0) || ';' || NVL(y.v, 0), '|')
                 WITHIN GROUP (ORDER BY mo.m)
          FROM months mo
          LEFT JOIN (SELECT TRUNC(test_date, 'MM') AS m, COUNT(*) AS n,
                            SUM(CASE WHEN status = :flagged THEN 1 ELSE 0 END) AS f
                     FROM inspection GROUP BY TRUNC(test_date, 'MM')) x ON x.m = mo.m
          LEFT JOIN (SELECT m, COUNT(*) AS v FROM (SELECT vehicle_id, TRUNC(MIN(test_date), 'MM') AS m
                                                  FROM inspection GROUP BY vehicle_id) GROUP BY m) y ON y.m = mo.m) AS monthly,
       -- year;outcome code;outcome name;tests
       (SELECT LISTAGG(yr || ';' || code || ';' || name || ';' || n, '|') WITHIN GROUP (ORDER BY yr, n DESC)
          FROM (SELECT TO_CHAR(i.test_date, 'YYYY') AS yr, o.test_outcome_code AS code, o.outcome_name AS name,
                       COUNT(*) AS n
                FROM inspection i JOIN test_outcome o ON o.test_outcome_code = i.test_outcome_code
                GROUP BY TO_CHAR(i.test_date, 'YYYY'), o.test_outcome_code, o.outcome_name)) AS outcomes,
       -- day;allowed;denied for the last n_days days, oldest first
       (SELECT LISTAGG(TO_CHAR(d.d, 'YYYY-MM-DD') || ';' || NVL(a.ok, 0) || ';' || NVL(a.den, 0), '|')
                 WITHIN GROUP (ORDER BY d.d)
          FROM days d
          LEFT JOIN (SELECT TRUNC(action_date) AS d, SUM(CASE WHEN result = :denied THEN 0 ELSE 1 END) AS ok,
                            SUM(CASE WHEN result = :denied THEN 1 ELSE 0 END) AS den
                     FROM audit_log WHERE action_date >= TRUNC(SYSDATE) + 1 - :n_days GROUP BY TRUNC(action_date)) a
            ON a.d = d.d) AS daily_audit
FROM dual"""


def _split(text, cols, types):
    rows = [p.split(";") for p in (text or "").split("|") if p]
    df = pd.DataFrame(rows, columns=cols)
    for c, t in types.items():
        df[c] = df[c].astype(t)
    return df


@st.cache_data(ttl=120, show_spinner=False)
def dashboard_summary():
    """Every dashboard number and series in one round trip. Returns a dict of scalars and small DataFrames."""
    r = query(_SUMMARY_SQL, {"n_months": 24, "n_days": 14, "flagged": "FLAGGED", "st_open": "OPEN",
                             "st_typo": "CLOSED_TYPO", "st_fraud": "CONFIRMED_FRAUD", "denied": "DENIED"},
              rows=1, label="dashboard_summary").iloc[0]
    out = {k: int(r[k]) for k in ("inspections", "vehicles", "flagged", "open_alerts", "closed_alerts",
                                  "confirmed_fraud", "denied_today", "attempts_today")}
    out["monthly"] = _split(r["monthly"], ["month", "inspections", "flagged", "new_vehicles"],
                            {"inspections": int, "flagged": int, "new_vehicles": int})
    out["monthly"]["month"] = pd.to_datetime(out["monthly"]["month"] + "-01")
    out["outcomes"] = _split(r["outcomes"], ["year", "code", "name", "tests"], {"tests": int})
    out["daily_audit"] = _split(r["daily_audit"], ["day", "allowed", "denied"], {"allowed": int, "denied": int})
    out["daily_audit"]["day"] = pd.to_datetime(out["daily_audit"]["day"])
    out["fetched_at"] = dt.datetime.now()
    return out


# ---------------------------------------------------------------- alerts (paged in the database)
ALERT_STATUS = {"Open": "OPEN", "Closed": "CLOSED_TYPO", "Fraud": "CONFIRMED_FRAUD"}


@st.cache_data(ttl=60, show_spinner=False)
def alerts_page(status=None, search="", page=1, size=10):
    """One page of odometer alerts, newest first. status None = all; search matches alert id, vehicle ids or make.
    Returns (rows, total matching rows)."""
    q = (search or "").strip().upper()
    df = query("""SELECT a.alert_id, a.created_at, a.status, f.vehicle_id, v.dft_vehicle_id, mk.make_name, md.model_name,
                         p.inspection_id AS prev_inspection, p.test_date AS prev_date, p.odometer_reading AS prev_reading,
                         f.inspection_id AS flagged_inspection, f.test_date AS flagged_date,
                         f.odometer_reading AS flagged_reading, p.odometer_reading - f.odometer_reading AS drop_mi,
                         COUNT(*) OVER () AS total_rows
                  FROM   odometer_alert a
                  JOIN   inspection f ON f.inspection_id = a.flagged_inspection_id
                  JOIN   inspection p ON p.inspection_id = a.previous_inspection_id
                  JOIN   vehicle v    ON v.vehicle_id = f.vehicle_id
                  JOIN   model md     ON md.model_id = v.model_id
                  JOIN   make mk      ON mk.make_id = md.make_id
                  WHERE  (:st IS NULL OR a.status = :st)
                    AND  (:q IS NULL OR TO_CHAR(a.alert_id) = :q OR TO_CHAR(f.vehicle_id) LIKE :q_like
                          OR TO_CHAR(v.dft_vehicle_id) LIKE :q_like OR UPPER(mk.make_name) LIKE :q_like)
                  ORDER  BY a.created_at DESC, a.alert_id DESC
                  OFFSET :off ROWS FETCH NEXT :n ROWS ONLY""",
               {"st": status, "q": q or None, "q_like": f"%{q}%", "off": (int(page) - 1) * int(size), "n": int(size)},
               rows=int(size), label="alerts_page")
    total = int(df["total_rows"].iloc[0]) if not df.empty else 0
    return df.drop(columns="total_rows"), total


# ---------------------------------------------------------------- audit (paged in the database)


def _audit_binds(result, table, operation, user, search):
    q = (search or "").strip().upper()
    return {"res": result, "tab": table, "op": operation, "usr": user, "q": q or None, "q_like": f"%{q}%"}


@st.cache_data(ttl=60, show_spinner=False)
def audit_page(result=None, table=None, operation=None, user=None, search="", page=1, size=25):
    """One page of AUDIT_LOG, newest first, with the filters applied in the database. Returns (rows, total)."""
    b = _audit_binds(result, table, operation, user, search)
    b.update({"off": (int(page) - 1) * int(size), "n": int(size)})
    df = query("""SELECT l.audit_id, l.action_date, COALESCE(u.username, l.db_user) AS username, l.table_name,
                          l.operation, l.result, l.reason, l.record_key, l.detail, COUNT(*) OVER () AS total_rows
                   FROM   audit_log l LEFT JOIN app_user u ON u.user_id = l.user_id
                   WHERE  (:res IS NULL OR l.result = :res) AND (:tab IS NULL OR l.table_name = :tab)
                     AND (:op IS NULL OR l.operation = :op) AND (:usr IS NULL OR COALESCE(u.username, l.db_user) = :usr)
                     AND (:q IS NULL OR UPPER(l.record_key) LIKE :q_like OR UPPER(l.detail) LIKE :q_like
                          OR TO_CHAR(l.audit_id) = :q)
                   ORDER  BY l.audit_id DESC
                   OFFSET :off ROWS FETCH NEXT :n ROWS ONLY""", b, rows=int(size), label="audit_page")
    total = int(df["total_rows"].iloc[0]) if not df.empty else 0
    return df.drop(columns="total_rows"), total


@st.cache_data(ttl=60, show_spinner=False)
def audit_by_day(result=None, table=None, operation=None, user=None, search=""):
    """Allowed / denied attempts per day for the same filters (the chart and totals above the table)."""
    return query("""SELECT TRUNC(l.action_date) AS day,
                            SUM(CASE WHEN l.result = :allowed THEN 1 ELSE 0 END) AS allowed,
                            SUM(CASE WHEN l.result = :denied THEN 1 ELSE 0 END) AS denied
                     FROM   audit_log l LEFT JOIN app_user u ON u.user_id = l.user_id
                     WHERE  (:res IS NULL OR l.result = :res) AND (:tab IS NULL OR l.table_name = :tab)
                     AND (:op IS NULL OR l.operation = :op) AND (:usr IS NULL OR COALESCE(u.username, l.db_user) = :usr)
                     AND (:q IS NULL OR UPPER(l.record_key) LIKE :q_like OR UPPER(l.detail) LIKE :q_like
                          OR TO_CHAR(l.audit_id) = :q)
                     GROUP  BY TRUNC(l.action_date) ORDER BY 1""",
                 dict(_audit_binds(result, table, operation, user, search), allowed="ALLOWED", denied="DENIED"),
                 rows=60, label="audit_by_day")


@st.cache_data(ttl=300, show_spinner=False)
def audit_filter_options():
    """Distinct tables, operations and users for the audit filters (one query)."""
    df = query("""SELECT DISTINCT l.table_name, l.operation, COALESCE(u.username, l.db_user) AS username
                  FROM audit_log l LEFT JOIN app_user u ON u.user_id = l.user_id""", rows=200, label="audit_options")
    return (sorted(df["table_name"].dropna().unique()), sorted(df["operation"].dropna().unique()),
            sorted(df["username"].dropna().unique()))


@st.cache_data(ttl=60, show_spinner=False)
def recent_audit(n=6):
    return query("""SELECT l.audit_id, l.action_date, COALESCE(u.username, l.db_user) AS username, l.table_name,
                           l.operation, l.result, l.reason
                    FROM audit_log l LEFT JOIN app_user u ON u.user_id = l.user_id
                    ORDER BY l.audit_id DESC FETCH FIRST :n ROWS ONLY""", {"n": int(n)}, rows=int(n), label="recent_audit")


def latest_denial(table_name):
    """Newest DENIED audit row for a table (shown under a policy denial). Not cached: read right after the denial."""
    return query("""SELECT audit_id, action_date, reason FROM audit_log
                    WHERE table_name = :t AND result = :r ORDER BY audit_id DESC FETCH FIRST 1 ROWS ONLY""",
                 {"t": table_name, "r": "DENIED"}, rows=1, label="latest_denial")


# ---------------------------------------------------------------- vehicle report
def resolve_vehicle(any_id, conn=None):
    """Accept dft_vehicle_id or vehicle_id (the DfT id wins). Returns (vehicle_id, how) or None."""
    with session(conn) as c:
        df = _run(c.cursor(), """SELECT vehicle_id, dft_vehicle_id FROM vehicle
                                 WHERE dft_vehicle_id = :a OR vehicle_id = :a
                                 ORDER BY CASE WHEN dft_vehicle_id = :a THEN 0 ELSE 1 END""", {"a": int(any_id)}, 2)
    if df.empty:
        return None
    r = df.iloc[0]
    return int(r["vehicle_id"]), ("dft_vehicle_id" if int(r["dft_vehicle_id"] or -1) == int(any_id) else "vehicle_id")


def vehicle_report(vehicle_id):
    """truekm_pkg.vehicle_history_report -> (history DataFrame, risk score, risk level, last valid reading)."""
    with session() as conn:
        return _vehicle_report(conn, vehicle_id)


def _vehicle_report(conn, vehicle_id):
    cur, ref = conn.cursor(), conn.cursor()
    ref.prefetchrows, ref.arraysize = 51, 50
    score = cur.var(oracledb.DB_TYPE_NUMBER)
    level = cur.var(oracledb.DB_TYPE_VARCHAR)
    cur.callproc("truekm_pkg.vehicle_history_report", [vehicle_id, ref, score, level])
    df = _df(ref)
    last = cur.callfunc("truekm_pkg.get_last_reading", oracledb.DB_TYPE_NUMBER, [vehicle_id])
    return df, int(score.getvalue() or 0), level.getvalue(), last


@st.cache_data(ttl=300, show_spinner=False)
def vehicle_lookup(any_id):
    """Everything the vehicle page needs, on one pooled session. None when no vehicle matches."""
    t = time.perf_counter()
    with session() as conn:
        df = _run(conn.cursor(), """SELECT v.vehicle_id, v.dft_vehicle_id, mk.make_name, md.model_name,
                                           f.fuel_type_name, v.first_use_date
                                    FROM vehicle v JOIN model md ON md.model_id = v.model_id
                                    JOIN make mk ON mk.make_id = md.make_id
                                    LEFT JOIN fuel_type f ON f.fuel_type_code = v.fuel_type_code
                                    WHERE v.dft_vehicle_id = :a OR v.vehicle_id = :a
                                    ORDER BY CASE WHEN v.dft_vehicle_id = :a THEN 0 ELSE 1 END
                                    FETCH FIRST 1 ROWS ONLY""", {"a": int(any_id)}, 1)
        if df.empty:
            return None
        info = df.iloc[0].to_dict()
        hist, score, level, last = _vehicle_report(conn, int(info["vehicle_id"]))
    log.info("db %-18s %5.0f ms  %d rows", "vehicle_lookup", (time.perf_counter() - t) * 1000, len(hist))
    return {"info": info, "history": hist, "score": score, "level": level, "last": last}


# ---------------------------------------------------------------- inspection form
@st.cache_data(ttl=3600, show_spinner=False)
def form_options():
    """Test types, outcomes and active users (inspectors, compliance officers) on one pooled session."""
    t = time.perf_counter()
    with session() as conn:
        types = _run(conn.cursor(), "SELECT test_type_code, test_type_name FROM test_type ORDER BY 1", None, 20)
        outcomes = _run(conn.cursor(), "SELECT test_outcome_code, outcome_name FROM test_outcome ORDER BY 1", None, 20)
        users_df = _run(conn.cursor(), """SELECT user_id, username, role FROM app_user WHERE is_active = :y
                                          ORDER BY user_id""", {"y": "Y"}, 50)
    log.info("db %-18s %5.0f ms", "form_options", (time.perf_counter() - t) * 1000)
    return types, outcomes, users_df


@st.cache_data(ttl=60, show_spinner=False)
def latest_inspections(n=8):
    return query("""SELECT i.inspection_id, i.test_date, v.dft_vehicle_id, mk.make_name, i.odometer_reading, i.status,
                           i.test_outcome_code
                    FROM inspection i JOIN vehicle v ON v.vehicle_id = i.vehicle_id
                    JOIN model md ON md.model_id = v.model_id JOIN make mk ON mk.make_id = md.make_id
                    ORDER BY i.inspection_id DESC FETCH FIRST :n ROWS ONLY""", {"n": int(n)}, rows=int(n),
                 label="latest_inspections")


# ---------------------------------------------------------------- Insights (read-only window functions)
def insight_lag():
    """LAG: every reading lower than the previous reading of the same vehicle."""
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
                    ORDER BY change_miles""", {"arch": "ARCHIVED"}, rows=50, label="insight_lag")


def insight_rank(min_tests=50, top_n=10):
    """RANK / DENSE_RANK: makes by flagged-reading rate, only makes with >= min_tests inspections."""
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
                 {"fl": "FLAGGED", "fo": "F", "min_n": int(min_tests), "top_n": int(top_n)}, rows=int(top_n),
                 label="insight_rank")


def insight_running():
    """SUM() OVER (ORDER BY month): cumulative inspections per month."""
    return query("""SELECT month_start, inspections, flagged,
                           SUM(inspections) OVER (ORDER BY month_start) AS running_total
                    FROM  (SELECT TRUNC(test_date, 'MM') AS month_start, COUNT(*) AS inspections,
                                  SUM(CASE WHEN status = :fl THEN 1 ELSE 0 END) AS flagged
                           FROM   inspection GROUP BY TRUNC(test_date, 'MM'))
                    ORDER  BY month_start""", {"fl": "FLAGGED"}, rows=60, label="insight_running")


def insight_ntile():
    """NTILE(4): quartiles of miles per year per vehicle."""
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
                    FROM   ranked GROUP BY quartile ORDER BY quartile""", {"arch": "ARCHIVED"}, rows=4,
                 label="insight_ntile")


def insight_lead():
    """LEAD: days from each test to the next test of the same vehicle."""
    return query("""SELECT vehicle_id, gap_days
                    FROM  (SELECT vehicle_id,
                                  LEAD(test_date) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) - test_date AS gap_days,
                                  LEAD(odometer_reading) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) AS next_reading
                           FROM   inspection WHERE odometer_reading IS NOT NULL AND status <> :arch)
                    WHERE  gap_days > 0 AND next_reading IS NOT NULL
                    ORDER  BY gap_days DESC, vehicle_id""", {"arch": "ARCHIVED"}, rows=1000, label="insight_lead")


INSIGHTS = {"lag": insight_lag, "rank": insight_rank, "running": insight_running, "ntile": insight_ntile,
            "lead": insight_lead}


@st.cache_data(ttl=300, show_spinner=False)
def insights():
    """The five window-function results, queried in parallel on the pool (only called by the Insights tab)."""
    pool()  # create the pool in this thread first
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = {k: ex.submit(fn) for k, fn in INSIGHTS.items()}
        return {k: f.result() for k, f in futures.items()}


# ---------------------------------------------------------------- write paths (PL/SQL only, commit on success)
def clear_after_write(kind):
    """Clear only the caches a successful write can change."""
    for fn in (dashboard_summary, alerts_page, vehicle_lookup, recent_audit, audit_page, audit_by_day,
               audit_filter_options):
        fn.clear()
    if kind == "inspection":
        latest_inspections.clear()
        insights.clear()


def record_inspection(vehicle_id, test_type, outcome, test_date, test_class, reading, postcode, user_id, commit=True,
                      conn=None):
    """Calls truekm_pkg.record_inspection. Returns (inspection_id, status, alert row or None).
    commit=False rolls back at the end (tests: nothing is kept). conn = a caller-owned session (tests)."""
    t = time.perf_counter()
    own = conn is None
    c = pool().acquire() if own else conn
    try:
        cur = c.cursor()
        iid = cur.var(oracledb.DB_TYPE_NUMBER)
        st_ = cur.var(oracledb.DB_TYPE_VARCHAR)
        cur.callproc("truekm_pkg.record_inspection",
                     [vehicle_id, test_type, outcome, test_date, test_class, reading, postcode, user_id, iid, st_])
        inspection_id, status = int(iid.getvalue()), st_.getvalue()
        alert = None
        if status == "FLAGGED":
            cur.execute("""SELECT a.alert_id, a.status, p.odometer_reading, p.test_date
                           FROM odometer_alert a JOIN inspection p ON p.inspection_id = a.previous_inspection_id
                           WHERE a.flagged_inspection_id = :i""", {"i": inspection_id})
            alert = cur.fetchone()
        if commit:
            c.commit()
            clear_after_write("inspection")
        else:
            c.rollback()
        log.info("db %-18s %5.0f ms  %s", "record_inspection", (time.perf_counter() - t) * 1000, status)
        return inspection_id, status, alert
    except oracledb.Error as exc:
        c.rollback()
        raise friendly(exc) from None
    finally:
        if own:
            pool().release(c)


def review_alert(alert_id, decision, reviewer_id, commit=True, conn=None):
    """Calls truekm_pkg.review_alert. Returns the new alert status."""
    t = time.perf_counter()
    own = conn is None
    c = pool().acquire() if own else conn
    try:
        cur = c.cursor()
        out = cur.var(oracledb.DB_TYPE_VARCHAR)
        cur.callproc("truekm_pkg.review_alert", [alert_id, decision, reviewer_id, None, out])
        status = out.getvalue()
        if commit:
            c.commit()
            clear_after_write("review")
        else:
            c.rollback()
        log.info("db %-18s %5.0f ms  %s", "review_alert", (time.perf_counter() - t) * 1000, status)
        return status
    except oracledb.Error as exc:
        c.rollback()
        raise friendly(exc) from None
    finally:
        if own:
            pool().release(c)
