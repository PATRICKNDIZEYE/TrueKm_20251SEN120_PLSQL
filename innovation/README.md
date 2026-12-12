<!-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm -->
# TrueKm: Phase VII innovation, a Streamlit web application

## What it does and the problem it solves
Used-car buyers cannot verify a vehicle's real mileage. The database (Phases I-VI) detects rolled-back odometers with PL/SQL.
This application is the interface an inspection authority would use on top of it: a dashboard, a buyer's vehicle report,
inspection recording, alert review, the audit trail and analytics.

## Navigation and roles
A slim **top bar** holds the TrueKm logo, a **role switcher** (Buyer / Inspector / Compliance officer / Administrator), the tabs in the
centre and, on the right, the database connection (dot; hover for the PDB name), the live **change policy** ("Writes allowed" /
"Writes blocked", read from `truekm_security_pkg.restriction_reason()`), the role's primary action and an avatar. There is no sidebar.
The role switcher decides which tabs are shown:

| Tab | Buyer | Inspector | Compliance officer | Administrator | What it shows |
|---|:-:|:-:|:-:|:-:|---|
| Dashboard | | ✓ | ✓ | ✓ | Registry overview (inspections, vehicles, open alerts, confirmed fraud, denied attempts today, each with a bar strip / sparkline / stacked bar), inspections per month (line or bar, vs. previous period, legend toggles, tooltip), test outcomes, recent activity, odometer alerts with a stacked status bar and a **Recent alerts** table (All / Open / Closed / Fraud, search, pagination). A period selector and "Last update: N min ago" sit in the sub-bar. |
| Vehicle lookup | ✓ | ✓ | ✓ | ✓ | Buyer report for a DfT or TrueKm vehicle id (try `543620007`): verdict line, rollback risk as a number with a thin 0-100 bar, mileage chart with the **−110,799 mi** annotation, inspection history. Read-only. |
| Inspections | | ✓ | | ✓ | Record-inspection form (`truekm_pkg.record_inspection`), result panel (Verified, or Flagged with the alert and the drop), latest inspections. |
| Alerts | | | ✓ | ✓ | Alert status, alert queue (tabs, search, row selection, pagination) and the alert detail with the two readings, the vehicle's chart and **Close as data-entry error** / **Confirm fraud** (`truekm_pkg.review_alert`). |
| Audit | | ✓ | ✓ | ✓ | Change attempts (allowed / denied), attempts by day, and the full `AUDIT_LOG` table with result tabs, table / operation / user filters, search and pagination. |
| Insights | | | ✓ | ✓ | The five window-function analyses as panels: `LAG` (mileage drops), `RANK` (alert rate by make, at least 50 tests), `SUM() OVER` (cumulative inspections), `NTILE` (annual-mileage quartiles), `LEAD` (days to the next test). Each panel's ⋮ menu shows the query and offers a CSV download. |

Every panel has a ⋮ menu (CSV download, refresh where useful). Odometer values are in miles, like the DfT MOT data.

**Change policy.** The database blocks every data change on weekdays and public holidays (Phase VI triggers). On such a day
the top bar shows "Writes blocked", and a write from the app is refused with a clear panel, for example
*Change blocked by policy: Data changes are not allowed on weekdays (Monday 14-Dec-2026). Try again on the weekend.*,
together with the audit entry id (e.g. "Audit entry #979 · ORA-20101"). Nothing is saved; the attempt is in the audit log.

### Visual design
Modern analytics-dashboard layout: light grey page (`#F5F6F8`), white panels with a 1 px `#E5E7EB` border and 10 px radius, a panel title
and ⋮ menu, metric groups with small uppercase labels and large numbers. Brand colours: navy `#0B1F3A` (primary, active tab, charts),
teal `#0F766E` (positive accent, allowed / verified); amber `#B45309` and red `#B91C1C` are used only for status (flagged / open, fraud /
denied), always with a text label. Font **Inter** (variable, SIL Open Font License) bundled in `static/fonts/` and served by Streamlit
(`server.enableStaticServing`, `[[theme.fontFaces]]` in `.streamlit/config.toml`), so it also works offline; numbers use tabular numerals
and are right-aligned in tables. Charts are Plotly with the same font; sparklines and bar strips are inline SVG. Errors are shown as plain
panels, never as tracebacks (`showErrorDetails = "none"`).

## Tools and versions
Python 3.9.6, Streamlit 1.50.0 (`st.navigation(position="top")`, `st.fragment`), python-oracledb 4.0.2 (thin mode, no Oracle Client),
pandas 2.3.3, Plotly 7.1.0, Altair 5.5.0 (pinned in `requirements.txt`). Screenshots: Playwright 1.60.0 with the installed Google Chrome
(`requirements-dev.txt`). Database: Oracle XE 21c in Docker.

## Architecture
```
Browser -> Streamlit (app.py: top bar, role switcher, tabs; ui.py: panels, tables, charts)
        -> db.py (one oracledb pool, cached reads) -> PL/SQL truekm_pkg -> tables + Phase VI triggers + AUDIT_LOG
                                                    \-> truekm_security_pkg.restriction_reason (Writes allowed / blocked)
```
`app.py` draws the pages, `ui.py` holds the visual building blocks, `db.py` holds every database call. Business rules stay in PL/SQL.
The package never commits, so the app **commits after a successful procedure call and rolls back on any error**.

## Performance
- **One connection pool** per server process: `oracledb.create_pool(min=1, max=4, increment=1)` in thin mode, cached with `st.cache_resource`
  (`db.pool()`). No new connection per rerun.
- **Cached reads** with `st.cache_data` (TTL 30-300 s). A successful write clears only the caches it changes (`db.clear_after_write`).
- **Dashboard in one round trip**: `db.dashboard_summary()` is a single `SELECT ... FROM dual` with scalar subqueries; the monthly, outcome
  and daily series come back as `LISTAGG` strings in the same row.
- **Paging in the database**: the alert and audit tables fetch only the visible page with `OFFSET :off ROWS FETCH NEXT :n ROWS ONLY`
  (binds) and `COUNT(*) OVER ()` for the total; `cursor.arraysize` / `prefetchrows` match the page size, so a page is one round trip.
- **Fragments**: the chart, recent-alerts table, activity list, review workspace and audit workspace are `@st.fragment`, so a filter,
  page or toggle reruns only that panel.
- **Insights only when opened**: the five window-function queries run only on the Insights tab, in parallel on the pool, cached for 5 min.
- A small **timing log** (logger `truekm`, server console only) prints each page and fragment render time and each database call.

Measured on this MacBook (Apple Silicon; the Oracle XE container runs under **x86 emulation**, so database round trips are slow,
roughly 0.1-1 s each, and the first queries after a database or app start are slower still). Headless Chrome at 1440 px, time from
navigation until the page is fully drawn (charts included). *Cold* = first request after the app starts; *warm* = reload in the same
browser (new session, assets cached). *Server* = the script's own run time from the log.

| Tab | Before: cold | Before: warm | Before: server (warm) | After: cold | After: warm | After: server (warm) |
|---|---|---|---|---|---|---|
| Dashboard (before: landing page with the KPI row) | 3.47 s | 1.0 s | 456-485 ms | 3.66 s | 0.97 s | 41 ms |
| Vehicle lookup `543620007` | 5.04 s | 2.5 s | 1,674-1,966 ms | 3.27 s | 0.96 s | 33-39 ms |
| Insights | 7.55 s | 1.5 s | 531-689 ms | 4.66 s | 0.96 s | 112-118 ms |

About 0.9 s of every warm load is Streamlit starting the browser session, so the warm numbers bottom out there. The server time is what
each click or filter change costs: now 30-120 ms instead of 0.5-2 s. The cold Dashboard is no faster: it now draws charts and
three tables instead of one KPI row, and the first query on a fresh pool still pays the emulated database's start-up cost.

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
Smoke tests (connect to the PDB; every write is rolled back, so the data stays at 4,815 inspections and 11 odometer alerts):
- `.venv/bin/python smoke_test.py`: every tab's database call, the pool, the one-query summary, paging and filters, both write paths.
- `.venv/bin/python smoke_test_rule.py`: sets the package test clock to Monday 14 Dec 2026 **with SQL on a dedicated test session** and
  proves the app's write path is denied (ORA-20101) and audited; then the same call on the real date succeeds (rolled back).

## Security
- One database account is used: `PATRICK_ADMIN`. The Phase VI roles (`TRUEKM_INSPECTOR_ROLE`, `TRUEKM_BUYER_ROLE`, `TRUEKM_COMPLIANCE_ROLE`)
  exist; switching the app to a least-privilege account only needs `TKM_DB_USER` / password changed (future work). The role switcher
  chooses the tabs shown; it is not an authentication mechanism.
- The app only **calls procedures and functions** of `truekm_pkg` for writes (plus read-only SELECTs for lists, charts and totals).
- **Bind variables only**: no SQL is built from user input; filters use `(:x IS NULL OR col = :x)` and search terms are bind values.
- It **cannot bypass the triggers**: every write goes through the package and the Phase VI triggers decide; a denial is shown as
  "Change blocked by policy" with the audit entry id, never a stack trace.
- The password comes from an environment variable or the gitignored `secrets.toml`; `.venv/` and `secrets.toml` are gitignored.

## Screenshots
Full-page, 1440 px wide, headless Chrome (`take_screenshots.py`, live PDB, Sat 12 Dec 2026 database date). The app was started with
`TKM_ROLLBACK_WRITES=1` for the screenshot run only, so the recorded inspection and the alert decision were rolled back after being shown.

| File | Shows |
|---|---|
| `screenshots/page0_dashboard.png` | Dashboard (Administrator): registry overview with bar strips and sparkline, inspections per month vs. previous period, test outcomes, recent activity, odometer alerts with the stacked bar and the paginated Recent alerts table |
| `screenshots/page1_buyer.png` | Vehicle report for `543620007`: amber verdict, risk 25 / 100 Medium, mileage chart with the −110,799 mi annotation, history table |
| `screenshots/page1b_buyer_empty.png` | Buyer role: only the Vehicle lookup tab, empty state with the example |
| `screenshots/page2_inspector.png` | Inspector role: record-inspection form, change-policy note, latest inspections |
| `screenshots/page2b_inspector_flagged.png` | Result panel: inspection recorded, Flagged, alert, previous reading and drop |
| `screenshots/page3_compliance.png` | Compliance officer role: alert status, alert queue with row selection and pagination, alert detail with the two decision buttons |
| `screenshots/page3b_compliance_decision.png` | Alert 79 (vehicle 543620007) found by search and confirmed as fraud: decision recorded |
| `screenshots/page4_audit_log.png` | Audit: change attempts, attempts by day, filterable and paginated audit log |
| `screenshots/page6_insights.png` | Insights: the five window-function panels |

![Dashboard](screenshots/page0_dashboard.png)
![Vehicle lookup](screenshots/page1_buyer.png)
![Inspections](screenshots/page2b_inspector_flagged.png)
![Alerts](screenshots/page3_compliance.png)
![Audit](screenshots/page4_audit_log.png)
![Insights](screenshots/page6_insights.png)

Data note: recording an inspection or deciding an alert in the app changes the database. The submitted state is 4,815 inspections and
11 odometer alerts.
