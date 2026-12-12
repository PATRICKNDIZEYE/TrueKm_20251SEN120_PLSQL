<!-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm -->
# TrueKm: Phase VII innovation, a Streamlit user interface

## What it does and the problem it solves
Used-car buyers cannot verify a vehicle's real mileage. The database (Phases I-VI) already detects rolled-back odometers with PL/SQL.
This app puts a branded web interface on top of it, for three roles plus an admin view:

| Page (sidebar) | Role | What it does |
|---|---|---|
| Check a vehicle | Buyer | Big search bar (try `543620007`). A **verdict card**: `MILEAGE VERIFIED` (teal), `ROLLBACK SUSPECTED – UNDER REVIEW` (amber, open alert) or `ODOMETER FRAUD CONFIRMED` (red). Vehicle facts (make, model, fuel, first use), a **risk gauge** 0-100 from `truekm_pkg`, an interactive **mileage chart** (Plotly) where FLAGGED readings are big amber/red diamonds with the drop annotated (e.g. **−110,799 mi**), and the inspection history with coloured status pills. Read-only. |
| Record inspection | Inspector | Form card with validation hints calling `truekm_pkg.record_inspection`. Success: confirmation card with the **VERIFIED** (teal) or **FLAGGED** (amber) badge, the inspection id and the alert id. Trigger denial: red **"Blocked by TrueKm rule"** card with the clean ORA-201xx text and the AUDIT_LOG entry id. |
| Review alerts | Compliance officer | One card per open alert: previous vs new reading side by side, the drop amount, and two big buttons **Close as typo** / **Confirm fraud** (`truekm_pkg.review_alert`). Tabs list the closed and confirmed alerts. |
| Audit log | Everyone | Live table with ALLOWED/DENIED pills and the reason, filters (result, table, user), an allowed-vs-denied donut, and by-user / by-day charts. |
| How it works | Everyone | The pipeline diagram (`docs/pipeline/data_pipeline.png`) and the request path app → python-oracledb → `truekm_pkg` → triggers / AUDIT_LOG. |

On every page: a header with the logo, the tagline and a **connection pill** (teal dot "Connected · c_20251sen120_patrick_tkm_db", red when down),
and a KPI row (inspections, vehicles, open alerts, confirmed frauds, **denied attempts today** from AUDIT_LOG).
The sidebar has the navigation, a **role selector** (Admin / Buyer / Inspector / Compliance officer: shows that role's pages) and
**today's rule badge**, computed live from `truekm_security_pkg.restriction_reason()`: "Changes ALLOWED today (weekend)" in teal,
or "Changes BLOCKED today (weekday/holiday)" in red/amber. Odometer values are in miles, like the DfT MOT data.

### Brand
The UI uses the TrueKm brand from `assets/brand/` (logo, icon, favicon): navy `#0B1F3A` (primary), teal `#14B8A6` (verified / good),
amber `#F59E0B` (flagged / alert), red `#EF4444` (fraud / denied), slate `#64748B`, light `#F1F5F9`, white, font Inter (system sans as fallback).
The theme is in `.streamlit/config.toml`; cards, pills and the header are custom CSS in `app.py`. Streamlit's menu, footer and deploy
button are hidden, and errors are shown as friendly cards, never as tracebacks (`showErrorDetails = "none"`).

### Demo options (Record inspection and Review alerts)
- **Rehearsal**: the call runs for real (triggers, alert, risk), then the transaction is **rolled back**, so you can rehearse without changing data.
- **Simulate a weekday** (inspector form): sets `truekm_security_pkg.set_test_clock` to next Monday for that one connection, so the real
  trigger denial (ORA-20101) can be shown live on a weekend. The denied attempt is written to AUDIT_LOG (autonomous transaction).

## Tools and versions
Python 3.9.6, Streamlit 1.50.0, python-oracledb 4.0.2 (thin mode, no Oracle Client needed), pandas 2.3.3, Plotly 7.1.0, Altair 5.5.0
(pinned in `requirements.txt`). Screenshots: Playwright 1.60.0 with the installed Google Chrome (`requirements-dev.txt`). Database: Oracle XE 21c in Docker.

## Architecture
```
Browser -> Streamlit (app.py) -> db.py (python-oracledb) -> PL/SQL package truekm_pkg -> tables + Phase VI triggers + AUDIT_LOG
                                                         \-> truekm_security_pkg.restriction_reason (sidebar rule badge)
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
Smoke test (connects to the PDB, exercises every page's DB call incl. the rule badge and a simulated-weekday denial; writes are rolled back so the data does not change):
`TKM_DB_PASSWORD='<your_password>' .venv/bin/python smoke_test.py`

## Security
- One database account is used: `PATRICK_ADMIN`. The Phase VI roles (`TRUEKM_INSPECTOR_ROLE`, `TRUEKM_BUYER_ROLE`, `TRUEKM_COMPLIANCE_ROLE`) exist, but the app still uses the admin account; switching to a least-privilege account only needs `TKM_DB_USER` / password changed (future work).
- The app only **calls procedures and functions** of `truekm_pkg` (plus read-only SELECTs for lists and KPIs). It never writes with its own SQL.
- **Bind variables only**: no SQL is built from user input, so SQL injection is not possible; vehicle ids are cast to integers first.
- It **cannot bypass the triggers**: every write goes through the package, and the Phase VI triggers (no changes on weekdays/holidays, audit logging) fire in the database. A denial (ORA-201xx) is shown as a red "Blocked by TrueKm rule" card with the clean message and the ORA code, never a stack trace. The weekday simulation uses the existing test clock of `truekm_security_pkg` on the app's own session only (it is audited as CLOCK_ON).
- The password comes from an environment variable or the gitignored `secrets.toml`; `.venv/` and `secrets.toml` are gitignored.

## Screenshots
Full-page, 1440 px wide, headless Chrome (`take_screenshots.py`, run against the live PDB on Sat 12 Dec 2026). Write screenshots used Rehearsal, so no data was kept.

| File | Shows |
|---|---|
| `screenshots/page1_buyer.png` | Buyer page for `543620007`: amber verdict badge, risk gauge 25/100 MEDIUM, mileage chart with the −110,799 mi drop, history pills |
| `screenshots/page1b_buyer_empty.png` | Buyer page empty state with the example hint |
| `screenshots/page2_inspector.png` | Inspector form card |
| `screenshots/page2b_inspector_flagged.png` | Confirmation card: FLAGGED badge, inspection id and alert id |
| `screenshots/page2c_inspector_denied.png` | "Blocked by TrueKm rule" card (ORA-20101) with its AUDIT_LOG entry |
| `screenshots/page3_compliance.png` | Open alert cards with previous vs new reading, drop, Close as typo / Confirm fraud |
| `screenshots/page3b_compliance_decision.png` | Decisions shown with CONFIRMED FRAUD / CLOSED · TYPO pills |
| `screenshots/page4_audit_log.png` | Audit log: filters, donut, by-user and by-day charts, ALLOWED/DENIED pills |
| `screenshots/page5_about.png` | How it works: architecture and the data pipeline |

![Buyer](screenshots/page1_buyer.png)
![Inspector](screenshots/page2b_inspector_flagged.png)
![Denied](screenshots/page2c_inspector_denied.png)
![Compliance](screenshots/page3_compliance.png)
![Audit log](screenshots/page4_audit_log.png)
![How it works](screenshots/page5_about.png)

## Live demo script (weekend: the triggers allow changes)
1. **Buyer**: type `543620007` -> Ford Transit, readings 111,481 -> 123,123 -> **12,324**; amber verdict "ROLLBACK SUSPECTED – UNDER REVIEW", the amber diamond with "−110,799 mi", alert 79 OPEN, gauge 25 MEDIUM.
2. **Inspector**: record an inspection for vehicle `543620007` with today's date and a lower reading (e.g. 5,000) -> the app shows the new id and **FLAGGED** with its alert.
3. **Buyer** again: the new point is red and the risk score went up.
4. **Compliance**: pick the new alert, decide `CLOSED_TYPO` (or `CONFIRMED_FRAUD`) -> status changes; the KPI "Open alerts" updates.
5. **Audit log**: show the ALLOWED entries just made. To show a denial on the weekend, repeat step 2 with **Demo options → Simulate a weekday**: the red "Blocked by TrueKm rule" card appears and its DENIED row is in the log (on a real weekday or holiday no simulation is needed).

Demo data note: steps 2 and 4 change the database. Afterwards remove the demo rows (or restore the original state: 4,815 inspections, 11 odometer alerts).
