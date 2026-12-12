<!-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm -->
# TrueKm: Phase VII innovation, a Streamlit user interface

## What it does and the problem it solves
Used-car buyers cannot verify a vehicle's real mileage. The database (Phases I-VI) already detects rolled-back odometers with PL/SQL.
This app puts a branded web interface on top of it, for three roles plus an admin view:

| Page (sidebar) | Role | What it does |
|---|---|---|
| Check a vehicle | Buyer | Search by vehicle id (try `543620007`). A **vehicle report**: make/model, vehicle ids, first use and fuel; a one-line **verdict** with a thin left border ("Mileage verified" teal, "Rollback suspected — under compliance review" amber, "Odometer fraud confirmed" red) and a one-sentence explanation; the **rollback risk** from `truekm_pkg` as a number with a thin 0–100 bar (ticks at the 20 / 50 thresholds); a plain **mileage chart** (navy line, grey gridlines, the flagged reading as one amber marker annotated **−110,799 mi**); and the inspection history with right-aligned numbers and status as coloured text with a small dot. Read-only. |
| Record inspection | Inspector | Two-column form (labels above, helper text below) calling `truekm_pkg.record_inspection`. Success: a quiet result panel "Recorded · Inspection #… / Status: Flagged (alert #…)" with the previous reading and the drop. Trigger denial: a panel with a red left border, **"Change blocked by policy"**, the ORA-201xx message and "Logged to audit trail as entry #…". |
| Review alerts | Compliance officer | Table of open alerts (previous vs new reading, dates, drop). Selecting one shows a detail panel with the two readings, the drop and two buttons: secondary **Close as data-entry error** and primary/danger **Confirm fraud** (`truekm_pkg.review_alert`). Tabs list the closed and confirmed alerts. |
| Audit log | Everyone | Dense, filterable table (timestamp, user, table, operation, result as coloured text, reason, detail, entry id), filters (result, table, user), totals, and one small bar chart of allowed vs denied by day. |
| Insights | Admin, Compliance officer | Read-only page with the five Phase V window-function analyses (`plsql/analytics/01-05`), each with its business question, one chart, a one-sentence takeaway computed from the data and a "Window function used" expander: `LAG` (mileage drops), `RANK` (alert rate by make, minimum 50 tests), `SUM() OVER` (cumulative inspections by month), `NTILE` (annual-mileage quartiles) and `LEAD` (days to the next test). Bind variables only; results cached for 5 minutes. |
| How it works | Everyone | The request path as a numbered list (MOT data → PDB → `truekm_pkg` → triggers / change policy → `AUDIT_LOG` → this app) and the pipeline diagram (`docs/pipeline/data_pipeline.png`). |

On every page: a top bar with the small TrueKm icon, a breadcrumb (TrueKm / role / page) and, on the right, a discreet status line
"● Connected — c_20251sen120_patrick_tkm_db" (green dot; red "Disconnected" when down), then one row of quiet KPI blocks
(inspections, vehicles, open alerts, confirmed fraud, **denied today** from AUDIT_LOG). The sidebar has the logo, plain text navigation,
a **role selector** (Admin / Buyer / Inspector / Compliance officer: shows that role's pages) and **today's change policy**, computed live
from `truekm_security_pkg.restriction_reason()`: "Changes allowed today" (teal dot) or "Changes blocked today (weekday / public holiday)" (red dot).
Odometer values are in miles, like the DfT MOT data.

### Visual design
Restrained and data-first: white and very light grey (`#F8FAFC`) surfaces, 1 px `#E2E8F0` borders, 8 px radius, no heavy shadows, text `#0F172A` / `#475569`.
One accent, navy `#0B1F3A` (from `assets/brand/`), for primary buttons and the active navigation item. Status colours are used sparingly, as small dots,
thin left borders and text colour only: teal `#0F766E` verified / allowed, amber `#B45309` flagged / open, red `#B91C1C` fraud / denied. No emoji, icon tiles,
gradients or filled colour banners. Font Inter (system sans as fallback); page title 26 px, section labels 12 px uppercase, body 14 px; numbers use tabular
numerals and are right-aligned in tables. Content is a fixed 1200 px column. The theme is in `.streamlit/config.toml`, the rest is CSS in `app.py`.
Streamlit's menu, footer and deploy button are hidden, and errors are shown as plain panels, never as tracebacks (`showErrorDetails = "none"`).

### Presentation options (Record inspection and Review alerts, in a collapsed expander)
- **Rehearsal**: the call runs for real (triggers, alert, risk), then the transaction is **rolled back**, so you can rehearse without changing data.
- **Simulate a weekday** (inspector form): sets `truekm_security_pkg.set_test_clock` to next Monday for that one connection, so the real
  trigger denial (ORA-20101) can be shown live on a weekend. The denied attempt is written to AUDIT_LOG (autonomous transaction).

## Tools and versions
Python 3.9.6, Streamlit 1.50.0, python-oracledb 4.0.2 (thin mode, no Oracle Client needed), pandas 2.3.3, Plotly 7.1.0, Altair 5.5.0
(pinned in `requirements.txt`). Screenshots: Playwright 1.60.0 with the installed Google Chrome (`requirements-dev.txt`). Database: Oracle XE 21c in Docker.

## Architecture
```
Browser -> Streamlit (app.py) -> db.py (python-oracledb) -> PL/SQL package truekm_pkg -> tables + Phase VI triggers + AUDIT_LOG
                                                         \-> truekm_security_pkg.restriction_reason (sidebar change policy)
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
Smoke test (connects to the PDB, exercises every page's DB call incl. the change-policy status and a simulated-weekday denial; writes are rolled back so the data does not change):
`TKM_DB_PASSWORD='<your_password>' .venv/bin/python smoke_test.py`

## Security
- One database account is used: `PATRICK_ADMIN`. The Phase VI roles (`TRUEKM_INSPECTOR_ROLE`, `TRUEKM_BUYER_ROLE`, `TRUEKM_COMPLIANCE_ROLE`) exist, but the app still uses the admin account; switching to a least-privilege account only needs `TKM_DB_USER` / password changed (future work).
- The app only **calls procedures and functions** of `truekm_pkg` (plus read-only SELECTs for lists and KPIs). It never writes with its own SQL.
- **Bind variables only**: no SQL is built from user input, so SQL injection is not possible; vehicle ids are cast to integers first.
- It **cannot bypass the triggers**: every write goes through the package, and the Phase VI triggers (no changes on weekdays/holidays, audit logging) fire in the database. A denial (ORA-201xx) is shown as a "Change blocked by policy" panel with the clean message and the ORA code, never a stack trace. The weekday simulation uses the existing test clock of `truekm_security_pkg` on the app's own session only (it is audited as CLOCK_ON).
- The password comes from an environment variable or the gitignored `secrets.toml`; `.venv/` and `secrets.toml` are gitignored.

## Screenshots
Full-page, 1440 px wide, headless Chrome (`take_screenshots.py`, run against the live PDB on Sat 12 Dec 2026). Write screenshots used Rehearsal, so no data was kept.

| File | Shows |
|---|---|
| `screenshots/page1_buyer.png` | Vehicle report for `543620007`: amber verdict line, risk 25 / 100 Medium with the thin bar, mileage chart with the −110,799 mi annotation, history table |
| `screenshots/page1b_buyer_empty.png` | Check a vehicle, empty state with the example |
| `screenshots/page2_inspector.png` | Inspection form, empty result panel |
| `screenshots/page2b_inspector_flagged.png` | Result panel: Recorded · Inspection #… · Status Flagged (alert #…), previous reading and drop (Rehearsal) |
| `screenshots/page2c_inspector_denied.png` | "Change blocked by policy" panel (ORA-20101, Simulate a weekday) with its audit trail entry |
| `screenshots/page3_compliance.png` | Open alerts table and the detail panel with Close as data-entry error / Confirm fraud |
| `screenshots/page3b_compliance_decision.png` | Alert 79 (vehicle 543620007) confirmed as fraud in Rehearsal: decision recorded, rolled back |
| `screenshots/page4_audit_log.png` | Audit log: filters, totals, allowed vs denied by day, dense entries table |
| `screenshots/page6_insights.png` | Insights: five sections (LAG, RANK, running SUM, NTILE, LEAD), each with a chart, takeaway and collapsed "Window function used" |
| `screenshots/page5_about.png` | How it works: numbered request path and the pipeline diagram |

![Buyer](screenshots/page1_buyer.png)
![Inspector](screenshots/page2b_inspector_flagged.png)
![Denied](screenshots/page2c_inspector_denied.png)
![Compliance](screenshots/page3_compliance.png)
![Audit log](screenshots/page4_audit_log.png)
![How it works](screenshots/page5_about.png)

## Live demo script (weekend: the triggers allow changes)
1. **Buyer**: type `543620007` -> Ford Transit, readings 111,481 -> 123,123 -> **12,324**; amber verdict "Rollback suspected — under compliance review", the amber marker with "−110,799 mi", alert 79 Open, risk 25 / 100 Medium.
2. **Inspector**: record an inspection for vehicle `543620007` with today's date and a lower reading (e.g. 5,000) -> the app shows the new id and **Flagged** with its alert.
3. **Buyer** again: the new flagged point is shown and the risk score went up.
4. **Compliance**: select the new alert, press **Close as data-entry error** (or **Confirm fraud**) -> status changes; the KPI "Open alerts" updates.
5. **Audit log**: show the ALLOWED entries just made. To show a denial on the weekend, repeat step 2 with **Presentation options → Simulate a weekday**: the "Change blocked by policy" panel appears and its DENIED row is in the log (on a real weekday or holiday no simulation is needed).

Demo data note: steps 2 and 4 change the database. Afterwards remove the demo rows (or restore the original state: 4,815 inspections, 11 odometer alerts).
