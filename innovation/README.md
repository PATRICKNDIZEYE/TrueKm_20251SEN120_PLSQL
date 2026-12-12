<!-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm -->
# TrueKm: Phase VII innovation, a Streamlit user interface

## What it does and the problem it solves
Used-car buyers cannot verify a vehicle's real mileage. The database (Phases I-VI) already detects rolled-back odometers with PL/SQL.
This app puts a simple web interface on top of it, for three roles:

| Page | Role | What it does |
|---|---|---|
| Buyer: check a vehicle | Buyer | Vehicle id (DfT id or internal id) -> history table, mileage-over-time chart with FLAGGED points in red, alerts, risk score and level. Read-only. |
| Inspector: record inspection | Inspector | Form calling `truekm_pkg.record_inspection`; shows the new inspection id and VERIFIED/FLAGGED, and the alert when flagged. |
| Compliance: review alerts | Compliance officer | Open alerts with the previous and flagged readings side by side; decide `CLOSED_TYPO` or `CONFIRMED_FRAUD` via `truekm_pkg.review_alert`. |
| Audit log | Everyone | Latest ALLOWED/DENIED attempts (user, table, operation, time) and a count chart. |

A KPI header (inspections, vehicles, open alerts, confirmed frauds) is shown on every page.

## Tools and versions
Python 3.9.6, Streamlit 1.50.0, python-oracledb 4.0.2 (thin mode, no Oracle Client needed), pandas 2.3.3, Altair 5.5.0 (pinned in `requirements.txt`). Database: Oracle XE 21c in Docker.

## Architecture
```
Browser -> Streamlit (app.py) -> db.py (python-oracledb) -> PL/SQL package truekm_pkg -> tables + Phase VI triggers + AUDIT_LOG
```
`app.py` only draws pages; `db.py` holds every database call. Business rules stay in PL/SQL: the app does not re-implement them.
Per the Phase V design the package never commits, so the app **commits after a successful procedure call and rolls back on any error**.

## Connect to the PDB (placeholders only)
Service `c_20251sen120_patrick_tkm_db` on `localhost:1521`, schema `PATRICK_ADMIN`. Give the settings either as environment variables
(`TKM_DB_USER`, `TKM_DB_PASSWORD`, `TKM_DB_HOST`, `TKM_DB_PORT`, `TKM_DB_SERVICE`) or in `.streamlit/secrets.toml`
(copy `.streamlit/secrets.example.toml`; the real file is gitignored). The password is never stored in the repository: `<your_password>`.

## Run it
```bash
colima start oracle; docker start oracle-xe          # wait until the database is "healthy"
cd innovation
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt     # first time only
export TKM_DB_PASSWORD='<your_password>'
.venv/bin/streamlit run app.py                       # http://localhost:8501
```
Smoke test (connects to the PDB, exercises every page's DB call; writes are rolled back so the data does not change):
`TKM_DB_PASSWORD='<your_password>' .venv/bin/python smoke_test.py`

## Security
- One database account is used: `PATRICK_ADMIN`. The Phase VI roles (`TRUEKM_INSPECTOR_ROLE`, `TRUEKM_BUYER_ROLE`, `TRUEKM_COMPLIANCE_ROLE`) exist, but the app still uses the admin account; switching to a least-privilege account only needs `TKM_DB_USER` / password changed (future work).
- The app only **calls procedures and functions** of `truekm_pkg` (plus read-only SELECTs for lists and KPIs). It never writes with its own SQL.
- **Bind variables only**: no SQL is built from user input, so SQL injection is not possible; vehicle ids are cast to integers first.
- It **cannot bypass the triggers**: every write goes through the package, and the Phase VI triggers (no changes on weekdays/holidays, audit logging) fire in the database. A denial (ORA-20xxx) is shown as a clear message ("Business rule (ORA-20xxx): ..."), not a stack trace.
- The password comes from an environment variable or the gitignored `secrets.toml`; `.venv/` and `secrets.toml` are gitignored.

## Screenshots
`screenshots/page1_buyer.png`, `page2_inspector.png`, `page3_compliance.png`, `page4_audit_log.png` (each shows the TrueKm header and the PDB name).

![Buyer](screenshots/page1_buyer.png)
![Inspector](screenshots/page2_inspector.png)
![Compliance](screenshots/page3_compliance.png)
![Audit log](screenshots/page4_audit_log.png)

## Live demo script (weekend: the triggers allow changes)
1. **Buyer**: type `543620007` -> Ford Transit, readings 111,481 -> 123,123 -> **12,324**; the red FLAGGED point, alert 79 OPEN, risk MEDIUM.
2. **Inspector**: record an inspection for vehicle `543620007` with today's date and a lower reading (e.g. 5,000) -> the app shows the new id and **FLAGGED** with its alert.
3. **Buyer** again: the new point is red and the risk score went up.
4. **Compliance**: pick the new alert, decide `CLOSED_TYPO` (or `CONFIRMED_FRAUD`) -> status changes; the KPI "Open alerts" updates.
5. **Audit log**: show the ALLOWED entries just made; on a weekday (or holiday) repeat step 2 to show the **DENIED** message from the trigger and its DENIED row in the log.

Demo data note: steps 2 and 4 change the database. Afterwards remove the demo rows (or restore the original state: 4,815 inspections, 11 odometer alerts).
