# Phase VI Report: Advanced Programming and Auditing

| | |
|---|---|
| **Name** | Patrick Ndizeye |
| **Student ID** | 20251SEN120 |
| **Group** | C |
| **Course** | INSY 8311, Database Development with PL/SQL (Instructor: Eric Maniraguha) |
| **Project** | TrueKm: Vehicle Inspection History and Odometer Fraud Detection System |
| **PDB** | `c_20251sen120_patrick_tkm_db` (Oracle XE 21c) |
| **Date** | 12 December 2026 (Saturday) |

**The rule in short.** Employees cannot INSERT, UPDATE or DELETE on weekdays (Monday to Friday) or on public holidays. One function decides this: `truekm_security_pkg.restriction_reason`. Today is Saturday 12 Dec 2026, so changes are allowed. The excerpts below are short pieces of the spool files in `screenshots/`, `trace/` and `tests/`; open those files for the full output. After every test the data was unchanged: **INSPECTION = 4,815, ODOMETER_ALERT = 11**.

## Q1. Holidays: how is "the upcoming month" decided?

* The table `HOLIDAYS` holds Rwanda's public holidays. The function `upcoming_month_start(d)` is `ADD_MONTHS(TRUNC(d,'MM'), 1)`: the first day of next month.
* `ADD_MONTHS` handles month and year ends by itself. December rolls to January of the next year, and 31 January rolls to 1 February.
* A change is denied **only on the holiday itself** (and on weekdays), not on the days before. Saturday 19 Dec 2026 is allowed; Saturday 26 Dec (Boxing Day) is denied.
* Holiday dates: 25 and 26 Dec 2026 from gov.rw; 1 Jan, 2 Jan and 1 Feb 2027 from officeholidays.com. Islamic and movable holidays are **not** seeded because I could not verify them (stated in the README).

```
31-DEC-26   upcoming month = 2027-01-01     <- December -> January of the NEXT year
31-JAN-27   upcoming month = 2027-02-01
T3a  Sat 19 Dec: ALLOWED  INSERT inspection -> 1 row(s) changed (rolled back next)
T3b  Sat 26 Dec: DENIED   ORA-20102: TrueKm rule: data changes are not allowed on public holidays
```
Source: `screenshots/phase6_01_rule_tests_output.txt`.

## Q2. Why a compound trigger?

A **compound trigger** is one trigger that runs at several moments of a statement. `trg_inspection_compound` runs before and after the statement, and before and after each row.

* The rule is checked once per statement. The audit note describes the statement. The row keys are only known row by row. One compound trigger can do all three.
* Simple triggers would each write a log row for every row, so a bulk load of thousands of rows means thousands of commits.
* A simple row trigger that reads `INSPECTION` fails with **ORA-04091**, the **mutating-table error**: Oracle refuses to let a row trigger read the table it is changing.
* So the compound trigger checks once (BEFORE STATEMENT), collects the row keys, and writes ONE audit row (AFTER STATEMENT). The other four protected tables use simple statement triggers because they need no row data.

```
Saturday: UPDATE of 3 inspections -> ONE ALLOWED audit row
  358 PATRICK_A INSPECTION UPDATE ALLOWED  15516,15517,15518  3 row(s)
Weekday: UPDATE, then bulk DELETE of 3 rows -> ONE DENIED row each, nothing changed
  360 ... UPDATE DENIED WEEKDAY      361 ... DELETE DENIED WEEKDAY
INSPECTION_ROWS_AFTER = 4815
```
Source: `screenshots/phase6_02_compound_trigger_tests_output.txt`.

## Q3. Auditing: how does a denied attempt still reach the audit log?

* A denied statement is cancelled by an error (ORA-20101 or ORA-20102). Oracle rolls the statement back, and that would also erase a normal INSERT into `AUDIT_LOG`.
* So the logger `truekm_security_pkg.log_attempt` is an **autonomous transaction**: a separate small save that is kept even when the main change is rolled back. It inserts the row and commits **before** the trigger raises the error.
* The commit belongs only to the logger. The caller's own changes still roll back.
* In the trace of Q4, transaction 2 shows 15 audit INSERTs and 15 COMMITs, then a final ROLLBACK: the audit rows stayed, the business data did not.

```
326 2026-12-12 07:41:10 PATRICK_ADMIN INSPECTION INSERT DENIED WEEKDAY
346 2026-12-12 07:41:11 PATRICK_ADMIN INSPECTION INSERT DENIED HOLIDAY
Counts after the tests (must be 4815 inspections, 11 alerts):  4815  11
```
Source: `screenshots/phase6_04_audit_queries_output.txt`; queries in `queries/05_audit_log.sql`.

## Q4. Performance: TKPROF of two different transactions

**SQL Trace/TKPROF:** Oracle records what a session did (SQL Trace), and TKPROF turns that record into a timing summary. I traced two transactions as `PATRICK_ADMIN` with `DBMS_SESSION.SESSION_TRACE_ENABLE(waits => TRUE, binds => TRUE)`. Files: `trace/tkm_txn1_tkprof.txt`, `trace/tkm_txn2_tkprof.txt`; comparison in `trace/README.md`.

* **Transaction 1 (read, buyer):** `truekm_pkg.vehicle_history_report` for 20 vehicles (96 report rows), then the same read through `vw_vehicle_history` using a **bind variable** (the value is sent separately from the SQL text, so it can never become code).
* **Transaction 2 (write):** 5 x `record_inspection` (reading 1, so FLAGGED with an OPEN alert) and 5 x `review_alert` (CONFIRMED_FRAUD), then `ROLLBACK`.

| Recursive SQL | Parse (count / cpu s / ela s) | Execute | Fetch | query buffers | current buffers | rows |
|---|---|---|---|---|---|---|
| **TXN1 read** | 103 / 0.36 / 0.36 | 288 / 1.27 / 1.32 | 424 / 0.27 / 0.26 | 1,249 | 0 | 453 |
| **TXN2 write** | 33 / 0.11 / 0.11 | 140 / 0.45 / 0.45 | 82 / 0.07 / 0.07 | 296 | 326 | 104 |

```
TXN1 report query:  Parse 20   Execute 20 (0.12 s)   Fetch 116 (query 431, rows 96)
TXN2 INSERT INTO AUDIT_LOG:  Execute 15 (current 109)      COMMIT: Execute 15
```

**How they differ.**

* Transaction 1 mostly **reads**: 424 fetch calls and 1,249 consistent-read buffers, none in current mode. The report query is parsed 20 times (a REF CURSOR is opened again on each call), while the bind query on the view is parsed once (`Parse 1, Execute 20`).
* Transaction 2 mostly **writes**: 326 current-mode buffers, 82 fetches, and its time goes into the DML and the 15 commits.
* Recursive elapsed time is 1.96 s for TXN1 and 0.64 s for TXN2 on this emulated container. The comparison matters more than the absolute numbers.
* A contrast trace (`trace/tkm_parse_contrast_tkprof.txt`) of 50 queries shows the value of binds: with literals there are 50 statements and 50 parses (0.71 s parse CPU); with binds there is **one** parse and 50 executes (0.05 s CPU).

**What I would change** (recommendations only, the code is unchanged): (1) cache the six `TKM_CONFIG` values in package variables, since they are read 120 times for 20 reports; (2) give the logger's `UPPER(USERNAME) = :B1` lookup an index (it now fast-full-scans an index, 8 buffers per audit row); (3) keep one audit row per statement and add no more autonomous commits; (4) use a larger fetch size in the app, so 96 rows need fewer than 116 fetches; (5) keep binds everywhere.

## Q5. Access control: who can do what?

The principle is least privilege. The owner `PATRICK_ADMIN` owns all objects. Other accounts get **roles** with only the rights below (`security/01_roles_users_grants.sql`). The roles go to demo accounts `TKM_INSPECTOR` and `TKM_BUYER`; their passwords come from environment variables and are not stored in the repository.

| Role / account | Can | Cannot |
|---|---|---|
| `TRUEKM_INSPECTOR_ROLE` (`TKM_INSPECTOR`) | CREATE SESSION, EXECUTE `truekm_pkg` (record an inspection) | direct table access, the test clock; also bound by the weekday/holiday rule |
| `TRUEKM_BUYER_ROLE` (`TKM_BUYER`) | CREATE SESSION, SELECT `vw_vehicle_history` | INSERT/UPDATE/DELETE anywhere, EXECUTE `truekm_pkg`, read `audit_log`/`app_user`, the test clock |
| `TRUEKM_COMPLIANCE_ROLE` | CREATE SESSION, EXECUTE `truekm_pkg` (review alerts), SELECT history view, `vw_alerts_summary`, `audit_log` | direct DML, the test clock (tested by privilege listing; no database account uses it yet) |
| `PATRICK_ADMIN` (owner/DBA) | everything, including the test clock | |

How it is enforced: roles and object grants (no table rights for inspector and buyer); `vw_vehicle_history` is `WITH READ ONLY`; business rules stay in `truekm_pkg`; the triggers apply the weekday/holiday rule to everyone and log the real session user; and `truekm_security_pkg` (the test clock) is granted to nobody.

```
A. TKM_BUYER
ROWS_VISIBLE_THROUGH_VIEW  4815                    (can read the view)
INSERT on patrick_admin.inspection  -> ORA-00942: table or view does not exist
DELETE on patrick_admin.vw_vehicle_history -> ORA-01031: insufficient privileges
EXECUTE truekm_pkg                  -> PLS-00201: identifier 'PATRICK_ADMIN.TRUEKM_PKG' must be declared
B. TKM_INSPECTOR: direct table access -> ORA-00942
```
Source: `screenshots/phase6_security_02_access_tests.txt`. Audit rows 807 and 808 there show the inspector's ALLOWED attempt of B1, whose data was then rolled back.

**Known limit:** the Streamlit app still connects as the owner (`innovation/db.py:37`). Pointing the inspector page at `TKM_INSPECTOR` and the buyer page at `TKM_BUYER` is the next step.

## Q6. SQL injection: where, how tested, how prevented?

**Where it could happen.** Only where SQL text is built from input. The only dynamic SQL in the database is the new `SEARCH_VEHICLES` function (`security/04_search_vehicles.sql`); the `OPEN p_report FOR` in `truekm_pkg` (line 372) is static, so PL/SQL variables are bound automatically. The risk points are the search value and the ORDER BY name (a name cannot be a bind variable). The Streamlit app builds no SQL strings: it passes binds (`innovation/db.py:97`, `:105-106`, `:113`, `:125`, `:153`, `:158`, `:172`, `:196`) or calls the package (`:135`, `:189`, `:215`).

**How it is prevented.**

* The make is passed as a bind (`LIKE :pat ESCAPE '\' ... USING v_pat`), after escaping `\`, `%` and `_`.
* The sort column goes through `DBMS_ASSERT.SIMPLE_SQL_NAME` and a whitelist of four column names.
* The text is limited to 60 characters, and the row limit is a bind capped at 500.

**How it was tested** (`security/05_injection_tests.sql`). The same attack strings were also run against a *concatenated* version that exists only as text in an anonymous block (run once, not stored), so no vulnerable object is left in the schema.

```
SAFE search_vehicles:
normal: FORD                     -> 303 row(s)
attack 1b: ' OR '1'='1' --       -> 0 row(s)
attack 2: UNION app_user         -> 0 row(s)
attack 4: sort=model_name; DROP  -> ERROR ORA-44003: invalid SQL name
attack 5: 61 characters          -> ERROR ORA-20010: make must be 1 to 60 characters
CONCATENATED (text only, NOT stored):
attack 1b (with --)              -> 2162 row(s)   <- every vehicle in the table
attack 2 (UNION)                 -> 3 row(s)      <- the APP_USER table leaked
Data unchanged (must be 4815 / 11):  4815  11
```
Source: `screenshots/phase6_injection_01_tests.txt`. The plain `' OR '1'='1` returns 0 even when concatenated, because the trailing `%'` of my LIKE spoils it. With a `--` comment it returns all 2,162 vehicles. Against the safe function, every attack returns no extra rows or an error.

## Q7. Testing: how were weekend and holiday rules tested on a weekday?

* I used a **test clock**: an admin-only setting that pretends today is another date. `truekm_security_pkg.set_test_clock(date)` sets a package variable, and `effective_date` returns it instead of SYSDATE.
* It is per session, so one test never affects another. Only the owner or SYS can call it, and every call is logged as `CLOCK_ON` / `CLOCK_OFF` in `AUDIT_LOG`. A buyer or inspector gets `PLS-00201` (Q5, A6 and B3).
* With it, tests `tests/phase6_01...03` show Monday and Friday (denied), Saturday, Sunday and 19 Dec (allowed), Boxing Day and 2 Jan 2027 (denied), and the Phase V regression (131 checks PASS).
* **Limit:** `TKM_INSPECTOR` cannot use the clock, and I did not change the package. For the one test that needs the inspector's own session on a weekday, `SYS` froze `SYSDATE` with the instance parameter `FIXED_DATE` for a few seconds (`security/03_inspector_weekday_denial.sql`). The inspector called `record_inspection`, then `FIXED_DATE` was set back to `NONE` (verified in the spool).
* Side effect: the two audit rows made then carry the frozen dates (14 and 26 Dec 2026).

```
TKM_INSPECTOR  2026-12-14 10:00:00 MON
ORA-20101: TrueKm rule: data changes are not allowed on weekdays (Monday 14-Dec-2026). Try again on the weekend.
TKM_INSPECTOR  2026-12-26 10:00:00 SAT
ORA-20102: TrueKm rule: data changes are not allowed on public holidays (Saturday 26-Dec-2026, Boxing Day).
FIXED_DATE_PARAMETER: NONE          INSPECTION_ROWS 4815   ALERT_ROWS 11
```
Source: `screenshots/phase6_security_03_inspector_weekday_denial.txt`.

## Q8. Feedback

**What worked well:** Centralizing the date rule in one function, using a compound trigger to avoid mutating-table errors and per-row audit spam, and proving SQL injection prevention side-by-side against a throwaway concatenated query.

**What was difficult:** Testing weekday/holiday denials as a restricted user (TKM_INSPECTOR) without weakening least privilege, which required the SYS FIXED_DATE workaround; also verifying movable/Islamic holidays for Rwanda.

**What to improve with more time:** Wire the Streamlit app to connect as TKM_INSPECTOR and TKM_BUYER instead of PATRICK_ADMIN, implement the TKPROF fixes (caching TKM_CONFIG, indexing UPPER(USERNAME), increasing fetch size), and assign a real DB account to TRUEKM_COMPLIANCE_ROLE.

## Tests to show: checklist with evidence

| Done | Required test | Evidence (files in `screenshots/` and `trace/`) |
|---|---|---|
| &#9745; | INSERT, UPDATE and DELETE on a weekday are denied | `phase6_01_rule_tests_output.txt` T1 (Monday) and T1b (Friday); `phase6_02_compound_trigger_tests_output.txt` (bulk UPDATE/DELETE) |
| &#9745; | INSERT on a weekend is allowed | `phase6_01` T2, T2b, T3a, T4; real Saturday 12 Dec: `phase6_security_02_access_tests.txt` B1 |
| &#9745; | INSERT on a holiday is denied | `phase6_01` T3b (26 Dec), T3c (2 Jan 2027); `phase6_security_03_inspector_weekday_denial.txt` |
| &#9745; | Every attempt appears in the audit log with the user's name | `phase6_01` AUDIT_LOG section (rows 325 to 356); `phase6_04_audit_queries_output.txt`; `phase6_security_02` rows 807, 808; `phase6_security_03` rows 799, 800 |
| &#9745; | The error message for a denied action is clear | `ORA-20101: TrueKm rule: data changes are not allowed on weekdays (Monday 14-Dec-2026). Try again on the weekend.` (Q7); ORA-20102 in Q1; in the app: `phase6_05_app_smoke_output.txt` |
| &#9745; | TKPROF output for both traced transactions | `trace/tkm_txn1_tkprof.txt`, `trace/tkm_txn2_tkprof.txt`, `trace/README.md`; spools `phase6_trace_01_txn1.txt`, `phase6_trace_02_txn2.txt`, `phase6_trace_03_literals_vs_binds.txt` |
| &#9745; | An SQL injection attempt fails | `phase6_injection_01_tests.txt` (Q6) |
| &#9745; | A user without the privileges is blocked | `phase6_security_02_access_tests.txt` section A (ORA-00942, ORA-01031, PLS-00201) and B2/B3 |

**Code and files.** Triggers and function: `plsql/triggers/`; audit queries: `queries/05_audit_log.sql`; trace: `trace/`; security scripts: `security/`; evidence: `screenshots/phase6_*`.
