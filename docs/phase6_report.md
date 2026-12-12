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

All excerpts below are copied from the spool files in `screenshots/`, `trace/` and `tests/`. Every spool starts with the PDB name, the session user and SYSDATE. Data after every test: **INSPECTION = 4,815, ODOMETER_ALERT = 11**.

## The rule that is enforced

Employees cannot INSERT, UPDATE or DELETE on weekdays (Monday to Friday) or on public holidays. One function decides it, `truekm_security_pkg.restriction_reason` (`plsql/triggers/03_truekm_security_pkg_body.sql`): `WEEKDAY` if `TRUNC(d) - TRUNC(d,'IW') < 5`, else `HOLIDAY` if `d` is a row of `HOLIDAYS`, else allowed. The date is the test clock if one is set in the session, otherwise SYSDATE. Today, Saturday 12 Dec 2026, is allowed.

## Q1. Holidays: how is "the upcoming month" decided, and what happens at a month or year end?

`HOLIDAYS` holds the public holidays of the coming month(s) (Rwanda, source per row). The function `upcoming_month_start(d)` is `ADD_MONTHS(TRUNC(d,'MM'), 1)`, the first day of the next month, and the view `vw_upcoming_month_holidays` lists the holidays that fall in that month. Because the calculation uses `ADD_MONTHS`, the end of a month or of a year needs no special code: December rolls to January of the next year, and 31 January to 1 February. The denial itself is applied **on the exact holiday date** (and on weekdays), never on the days before it: Saturday 19 Dec 2026 is allowed although 1 and 2 Jan 2027 are holidays, Saturday 26 Dec (Boxing Day) is denied.

```
D                  UPCOMING_M          (tests/phase6_01, screenshots/phase6_01_rule_tests_output.txt)
19-DEC-26          2027-01-01
31-DEC-26          2027-01-01          <- December -> January of the NEXT year
31-JAN-27          2027-02-01

HOLIDAY_DATE  HOLIDAY_NAME                            AS_OF_DATE  UPCOMING_MONTH_STA
01-JAN-27     New Year's Day                          19-DEC-26   01-JAN-27
02-JAN-27     New Year holiday (presidential order)   19-DEC-26   01-JAN-27

--- T3a Saturday 19 Dec is NOT a holiday, so allowed
ALLOWED  INSERT inspection  -> 1 row(s) changed (rolled back next)
--- T3b HOLIDAY: Saturday 26 Dec = Boxing Day itself (seeded)
DENIED   INSERT inspection  -> ORA-20102: TrueKm rule: data changes are not allowed on public holidays (Saturday 26-Dec-2026, Boxing Day).
```

Holiday dates are real (25 and 26 Dec 2026 from gov.rw; 1 Jan, 2 Jan and 1 Feb 2027 from officeholidays.com). Islamic and movable holidays are **not** seeded because I could not verify them; that is stated in the README.

## Q2. Why a compound trigger? What goes wrong with simple triggers only?

`INSPECTION` has one **compound** trigger, `trg_inspection_compound` (BEFORE STATEMENT, BEFORE EACH ROW, AFTER EACH ROW, AFTER STATEMENT). The rule is a *statement* decision, the audit entry should describe the *statement*, and the keys are only known *row by row*. With simple triggers only:

* a row-level trigger cannot share state with the statement: it would re-check the rule and write a log row for every row (a bulk load of thousands of rows = thousands of autonomous commits), and a statement-level trigger cannot see which rows changed;
* a row-level trigger that reads `INSPECTION` (to check or count) fails with **ORA-04091, table is mutating**;
* two simple triggers on the same table could log the same attempt twice.

The compound trigger checks once in BEFORE STATEMENT (deny and stop before any row changes), counts rows and collects the keys in a collection in the row sections, and writes ONE summary row in AFTER STATEMENT. The other four protected tables are simple statement-level triggers because they need no row state.

```
---- Saturday: UPDATE of 3 inspections -> ONE ALLOWED audit row with the keys
  AUDIT_ID DB_USER   TABLE_NAME  OPERATION RESULT  REASON  RECORD_KEY         DETAIL
       358 PATRICK_A INSPECTION  UPDATE    ALLOWED         15516,15517,15518  3 row(s)
---- Weekday: the same UPDATE and a bulk DELETE of 3 rows -> ONE DENIED row each, nothing changed
       360 PATRICK_A INSPECTION  UPDATE    DENIED    WEEKDAY                   WEEKDAY: statement on inspection
       361 PATRICK_A INSPECTION  DELETE    DENIED    WEEKDAY                   WEEKDAY: statement on inspection
INSPECTION_ROWS_AFTER = 4815        (screenshots/phase6_02_compound_trigger_tests_output.txt)
```

## Q3. Auditing: how does a denied attempt still reach the audit log?

A denied statement is cancelled by the exception (ORA-20101/20102), and Oracle rolls back the statement, which would also roll back an ordinary INSERT into `AUDIT_LOG`. So the logger `truekm_security_pkg.log_attempt` is declared `PRAGMA AUTONOMOUS_TRANSACTION`: it runs in its own transaction, INSERTs the row and COMMITs, **before** the trigger raises the error. The commit belongs only to the logger, so the caller's own changes are untouched and still roll back. Each row has the user (`SYS_CONTEXT('USERENV','SESSION_USER')`), OS user, date and time, table, operation, result, reason and detail.

```
  AUDIT_ID AT                  DB_USER        TABLE_NAME  OPERATION  RESULT  REASON   DETAIL
       326 2026-12-12 07:41:10 PATRICK_ADMIN  INSPECTION  INSERT     DENIED  WEEKDAY  WEEKDAY: statement on inspection
       329 2026-12-12 07:41:10 PATRICK_ADMIN  VEHICLE     UPDATE     DENIED  WEEKDAY  WEEKDAY: statement on vehicle
       346 2026-12-12 07:41:11 PATRICK_ADMIN  INSPECTION  INSERT     DENIED  HOLIDAY  HOLIDAY: statement on inspection
Counts after the tests (must be 4815 inspections, 11 alerts):  4815  11
```

The statement was rolled back (counts unchanged) but the DENIED rows remain. The same happens for a restricted account: see the `TKM_INSPECTOR` rows in Q5 and Q7. In the trace of Q4, transaction 2 shows `INSERT INTO AUDIT_LOG` executed 15 times and `COMMIT` executed 15 times before the final `ROLLBACK`: the audit rows were committed one by one while the business data was rolled back. Audit queries: `queries/05_audit_log.sql`, output `screenshots/phase6_04_audit_queries_output.txt`.

## Q4. Performance: TKPROF of two different transactions

Two transactions were traced with `DBMS_SESSION.SESSION_TRACE_ENABLE(waits => TRUE, binds => TRUE)` as `PATRICK_ADMIN` and formatted with `tkprof ... sys=no sort=prsela,exeela,fchela`: files `trace/tkm_txn1_tkprof.txt` and `trace/tkm_txn2_tkprof.txt`; comparison and the full per-statement table in `trace/README.md`.

* **Transaction 1 (read, buyer):** `truekm_pkg.vehicle_history_report` for 20 vehicles (96 report rows), then the same read through `vw_vehicle_history` with a bind variable.
* **Transaction 2 (write):** 5 x `record_inspection` (reading 1, so FLAGGED with an OPEN alert) + 5 x `review_alert` (CONFIRMED_FRAUD) through the compound trigger and the audit logger, then `ROLLBACK`.

| Recursive SQL of the transaction | Parse (count / cpu s / ela s) | Execute | Fetch | query buffers | current buffers | rows |
|---|---|---|---|---|---|---|
| **TXN1 read** | 103 / 0.36 / 0.36 | 288 / 1.27 / 1.32 | 424 / 0.27 / 0.26 | 1,249 | 0 | 453 |
| **TXN2 write** | 33 / 0.11 / 0.11 | 140 / 0.45 / 0.45 | 82 / 0.07 / 0.07 | 296 | 326 | 104 |

```
TXN1  SELECT I.INSPECTION_ID ... WHERE I.VEHICLE_ID = :B1 (report query)
call     count       cpu    elapsed       disk      query    current        rows
Parse       20      0.01       0.01          0          0          0           0
Execute     20      0.12       0.12          0          0          0           0
Fetch      116      0.07       0.07          0        431          0          96
TXN1  SELECT PARAM_VALUE FROM TKM_CONFIG WHERE PARAM_NAME = :B1
Parse        1      0.00       0.00          0          0          0           0
Execute    120      0.13       0.15          0          0          0           0
Fetch      120      0.02       0.02          0        240          0         120
TXN2  INSERT INTO AUDIT_LOG ...
call     count       cpu    elapsed       disk      query    current        rows
Parse        1      0.00       0.00          0          0          0           0
Execute     15      0.07       0.07          0          1        109          15
TXN2  COMMIT
Execute     15      0.01       0.01          0          0         15           0
TXN2  ROLLBACK
Execute      1      0.00       0.00          0          1        154           0
```

**How they differ.** Transaction 1 is *fetch-heavy*: 424 fetch calls and 1,249 consistent-read buffers, no current-mode buffers, and 20 soft parses of the report query (a REF CURSOR is opened again on every call), while the bind query on the view is parsed once (`Parse 1, Execute 20`). Transaction 2 is *execute-heavy*: 326 current-mode buffers (inserts, updates, the 15 autonomous audit inserts), 82 fetches, and all its time sits in the DML executes and the 15 commits. Recursive elapsed time is 1.96 s for TXN1 and 0.64 s for TXN2 on this emulated container; the absolute numbers matter less than the comparison. A contrast trace (`trace/tkm_parse_contrast_tkprof.txt`) of 50 queries with literals vs binds shows 50 separate statements with a parse each (0.71 s parse CPU in total) against **one** parse and 50 executes (0.05 s CPU in total) for the bind version.

**What I would change:** (1) cache the six `TKM_CONFIG` values in package variables: they are read 120 times for 20 reports; (2) give the audit logger's `UPPER(USERNAME) = :B1` lookup an index it can probe (it fast-full-scans an index, 8 buffers per audit row); (3) keep one audit row per statement (the compound trigger already does) and avoid adding more autonomous commits; (4) set a larger fetch size in the app so 96 rows need fewer than 116 fetch calls; (5) keep binds everywhere. I did not change the code because of this; these are the recommendations.

## Q5. Access control: who can do what, and how is it enforced?

Principle: least privilege. The schema owner `PATRICK_ADMIN` owns all objects. Other accounts get **roles** with only the privileges below (script `security/01_roles_users_grants.sql`; roles are granted to demo accounts `TKM_INSPECTOR` and `TKM_BUYER`; their passwords are supplied at run time through environment variables and are not stored anywhere in the repository).

| Role / account | Can | Cannot |
|---|---|---|
| `TRUEKM_INSPECTOR_ROLE` (account `TKM_INSPECTOR`) | CREATE SESSION, EXECUTE `truekm_pkg` (record an inspection through the package) | any direct table access, the test clock; also bound by the weekday/holiday rule |
| `TRUEKM_BUYER_ROLE` (account `TKM_BUYER`) | CREATE SESSION, SELECT `vw_vehicle_history` | INSERT/UPDATE/DELETE anywhere, EXECUTE `truekm_pkg`, read `audit_log`/`app_user`, the test clock |
| `TRUEKM_COMPLIANCE_ROLE` | CREATE SESSION, EXECUTE `truekm_pkg` (review alerts), SELECT history view, `vw_alerts_summary`, `audit_log` | direct DML, the test clock (created and tested by privilege listing; no database account uses it yet, compliance officers are `APP_USER` rows) |
| `PATRICK_ADMIN` (owner/DBA) | everything, including the test clock | |

Enforcement layers: roles and object grants (no table privileges for inspector and buyer), `vw_vehicle_history` is `WITH READ ONLY`, business rules stay in `truekm_pkg` (invoker has EXECUTE only), the triggers apply the weekday/holiday rule to everyone and log the real session user, and `truekm_security_pkg` (the test clock) is granted to nobody.

```
################ A. TKM_BUYER                         (screenshots/phase6_security_02_access_tests.txt)
C_20251SEN120_PATRICK_TKM_DB   TKM_BUYER   2026-12-12 07:52:23 SAT
-- A1. The buyer CAN read the history view (allowed)
ROWS_VISIBLE_THROUGH_VIEW  4815
-- A2. INSERT / UPDATE / DELETE on patrick_admin.inspection: BLOCKED
INSERT INTO patrick_admin.inspection (...) VALUES (...)
ERROR at line 1:
ORA-00942: table or view does not exist
-- A3. DML through the read-only view: BLOCKED
DELETE FROM patrick_admin.vw_vehicle_history WHERE vehicle_id = 6487
ORA-01031: insufficient privileges
-- A5. EXECUTE on the package: BLOCKED
ORA-06550: line 1, column 47:
PLS-00201: identifier 'PATRICK_ADMIN.TRUEKM_PKG' must be declared
-- A6. The TEST CLOCK is not available to a buyer: BLOCKED
BEGIN patrick_admin.truekm_security_pkg.set_test_clock(DATE '2026-12-19'); END;
ORA-06550: line 1, column 7:
PLS-00201: identifier 'PATRICK_ADMIN.TRUEKM_SECURITY_PKG' must be declared

################ B. TKM_INSPECTOR
-- B1. The inspector CAN record an inspection through the package (Saturday: ALLOWED); rolled back after
record_inspection as TKM_INSPECTOR -> inspection 19685 status FLAGGED (not committed)
-- B2. Direct table access is BLOCKED
ORA-00942: table or view does not exist

################ C. SYS in the PDB (what the reviewer sees)
TKM_BUYER      TRUEKM_BUYER_ROLE      SELECT   VW_VEHICLE_HISTORY
TKM_INSPECTOR  TRUEKM_INSPECTOR_ROLE  EXECUTE  TRUEKM_PKG
BUYER_INSERT_ON_INSPECTION  BUYER_EXECUTE_ON_TRUEKM_PKG
                         0                            0
  AUDIT_ID AT                  DB_USER        TABLE_NAME      OPERATION RESULT   DETAIL
       807 2026-12-12 07:52:23 TKM_INSPECTOR  INSPECTION      INSERT    ALLOWED  1 row(s)
       808 2026-12-12 07:52:23 TKM_INSPECTOR  ODOMETER_ALERT  INSERT    ALLOWED  statement on odometer_alert
INSPECTION_ROWS 4815   ALERT_ROWS 11
```

(The audit rows 807 and 808 show the inspector's ALLOWED attempt of B1, whose data was then rolled back.) **Known limit, stated honestly:** the Streamlit app currently connects as the owner (`innovation/db.py:37`, default user `PATRICK_ADMIN`, password from the environment). Pointing the inspector page at `TKM_INSPECTOR` and the buyer page at `TKM_BUYER` is the next step; the roles are ready for it.

## Q6. SQL injection: where could it happen, how was it tested, how is it prevented?

**Where it could happen.** Only where SQL text is built from input. I listed every stored object that runs dynamic SQL (`user_source` search in `security/05_injection_tests.sql`): the only dynamic SQL is the new `SEARCH_VEHICLES` function (a vehicle search by make name, `security/04_search_vehicles.sql`) and the *static* `OPEN p_report FOR` in `truekm_pkg` (line 372), where PL/SQL variables are bound automatically. The risk points of a search like this are the **search value** and the **ORDER BY identifier** (an identifier cannot be a bind variable). The Streamlit app builds no SQL strings: all queries pass parameters as binds or call the package, e.g. `innovation/db.py:97` (`cur.execute(sql, params)`), `:105-106`, `:113`, `:125`, `:153`, `:158`, `:172`, `:196` (named binds `:s1`, `:a`, `:v`, `:st`, `:r`, `:n`, `:i`), and `cur.callproc(...)` at `:135`, `:189`, `:215`; the file header says "Bind variables / callproc only, no string-built SQL".

**How it is prevented.** `search_vehicles` passes the make as a bind (`LIKE :pat ESCAPE '\' ... OPEN v_cur FOR v_sql USING v_pat, ...`) after escaping `\` (doubled first), `%` and `_`; the sort column goes through `DBMS_ASSERT.SIMPLE_SQL_NAME` and a whitelist of four column names; length is limited to 60 characters; the row limit is a bind capped at 500.

**How it was tested** (`security/05_injection_tests.sql`, spool `screenshots/phase6_injection_01_tests.txt`). The same attack strings were also run against a *concatenated* version that exists only as text inside an anonymous block (executed once, not stored), so the risk is visible and no vulnerable object is left in the schema.

```
==== 3. SAFE function search_vehicles (bind + DBMS_ASSERT)
normal: FORD                            -> 303 row(s)
attack 1: ' OR '1'='1                   -> 0 row(s)
attack 2: UNION app_user                -> 0 row(s)
attack 1b: ' OR '1'='1' --              -> 0 row(s)
attack 2b: UNION all_users              -> 0 row(s)
attack 3: wildcard %                    -> 0 row(s)
attack 3b: backslash + underscore       -> 0 row(s)
attack 3c: backslash only               -> 0 row(s)
attack 4: sort=model_name; DROP         -> ERROR ORA-44003: invalid SQL name
attack 4b: sort subquery                -> ERROR ORA-44003: invalid SQL name
attack 4c: sort=password                -> ERROR ORA-20011: search_vehicles: sort column must be one of ...
attack 5: 61 characters                 -> ERROR ORA-20010: search_vehicles: make must be 1 to 60 characters

==== 4. WHAT A CONCATENATED QUERY WOULD HAVE RETURNED (anonymous block, text only, NOT a stored object)
normal: FORD (concatenated)             -> 303 row(s)
attack 1 concatenated (no comment)      -> 0 row(s)
attack 1b concatenated (with --)        -> 2162 row(s)         <- every vehicle in the table
    sample row: 18 | demo_inspector | INSPECTOR
    sample row: 19 | demo_compliance | COMPLIANCE_OFFICER
attack 2 concatenated (UNION)           -> 3 row(s)            <- the APP_USER table leaked through the search
==== 6. Data unchanged (must be 4815 / 11):  4815  11  2162
```

The plain `' OR '1'='1` returns 0 even when concatenated because the trailing `%'` of my LIKE spoils the tautology; the same string with a `--` comment returns all 2,162 vehicles, and the UNION attack reads `APP_USER`. Against the safe function every attack returns no extra rows or an error.

## Q7. Testing: how were weekend and holiday behaviour tested on a normal weekday?

With a **test clock**: `truekm_security_pkg.set_test_clock(date)` sets a package variable `g_override`; `effective_date` returns it instead of SYSDATE, and everything in the rule goes through `effective_date`. The variable is session-level (one session's test never affects another's), the procedures are granted to nobody (only the owner or SYS can call them; `dba_tab_privs` for `TRUEKM_SECURITY_PKG` lists no grantee) and every call is logged as `CLOCK_ON` / `CLOCK_OFF` in `AUDIT_LOG`. Tests `tests/phase6_01...03` use it to show Monday and Friday (denied), Saturday and Sunday (allowed), Saturday 19 Dec (allowed), Boxing Day and 2 Jan 2027 (denied), and the Phase V regression (131 checks PASS). A buyer or inspector cannot use it (Q5, A6 and B3, `PLS-00201`).

**Limit and how I handled it for another user.** Because the clock is a session variable that only the owner can set, `TKM_INSPECTOR` cannot be given a fake weekday through the package, and I did not change the package. For the one test that needs *the inspector's own session* on a weekday, `SYS` froze the PDB's `SYSDATE` with the instance parameter `FIXED_DATE` for a few seconds (`security/03_inspector_weekday_denial.sql`), the inspector called `record_inspection`, and `FIXED_DATE` was set back to `NONE` (verified in the spool). Side effect: the two audit rows made in those seconds carry the frozen dates (14 and 26 Dec 2026) in `ACTION_DATE`. Today's real date was allowed throughout the other tests.

```
################ TKM_INSPECTOR on a WEEKDAY: DENIED (ORA-20101)      (screenshots/phase6_security_03_inspector_weekday_denial.txt)
SESSION_USER     SYSDATE_NOW
TKM_INSPECTOR    2026-12-14 10:00:00 MON
ORA-20101: TrueKm rule: data changes are not allowed on weekdays (Monday 14-Dec-2026). Try again on the weekend.
ORA-04088: error during execution of trigger 'PATRICK_ADMIN.TRG_INSPECTION_COMPOUND'
################ TKM_INSPECTOR on a HOLIDAY: DENIED (ORA-20102)
TKM_INSPECTOR    2026-12-26 10:00:00 SAT
ORA-20102: TrueKm rule: data changes are not allowed on public holidays (Saturday 26-Dec-2026, Boxing Day).
################ SYS puts FIXED_DATE back to NONE (real clock)
SYSDATE_NOW_REAL: 2026-12-12 07:52:12 SAT     FIXED_DATE_PARAMETER: NONE
  AUDIT_ID ACTION_DATE                DB_USER        TABLE_NAME  OPERATION  RESULT  REASON
       799 2026-12-14 10:00:00 MON    TKM_INSPECTOR  INSPECTION  INSERT     DENIED  WEEKDAY
       800 2026-12-26 10:00:00 SAT    TKM_INSPECTOR  INSPECTION  INSERT     DENIED  HOLIDAY
INSPECTION_ROWS 4815   ALERT_ROWS 11
```

## Q8. Feedback

**What worked well:** Centralizing the date rule in one function, using a compound trigger to avoid mutating-table errors and per-row audit spam, and proving SQL injection prevention side-by-side against a throwaway concatenated query.

**What was difficult:** Testing weekday/holiday denials as a restricted user (TKM_INSPECTOR) without weakening least privilege, which required the SYS FIXED_DATE workaround; also verifying movable/Islamic holidays for Rwanda.

**What to improve with more time:** Wire the Streamlit app to connect as TKM_INSPECTOR and TKM_BUYER instead of PATRICK_ADMIN, implement the TKPROF fixes (caching TKM_CONFIG, indexing UPPER(USERNAME), increasing fetch size), and assign a real DB account to TRUEKM_COMPLIANCE_ROLE.

## Tests to show: checklist with evidence

| Done | Required test | Evidence |
|---|---|---|
| &#9745; | INSERT, UPDATE and DELETE on a weekday are denied | `screenshots/phase6_01_rule_tests_output.txt`, section T1 (Monday: INSERT/UPDATE/DELETE inspection, plus vehicle, alert and failure_item; `record_inspection`); T1b Friday; `screenshots/phase6_02_compound_trigger_tests_output.txt` (bulk UPDATE/DELETE) |
| &#9745; | INSERT on a weekend is allowed | `phase6_01` T2 (Saturday), T2b (Sunday), T3a (19 Dec), T4; real Saturday 12 Dec: `phase6_security_02_access_tests.txt` B1 and trace transaction 2 |
| &#9745; | INSERT on a holiday is denied | `phase6_01` T3b (26 Dec Boxing Day), T3c (2 Jan 2027); `phase6_security_03_inspector_weekday_denial.txt` (holiday as `TKM_INSPECTOR`) |
| &#9745; | Every attempt, allowed or denied, appears in the audit log with the user's name | `phase6_01` AUDIT_LOG section (rows 325 to 356, `PATRICK_ADMIN`); `phase6_04_audit_queries_output.txt`; `phase6_security_02` rows 807 and 808 and `phase6_security_03` rows 799 and 800 (`TKM_INSPECTOR`) |
| &#9745; | The error message for a denied action is clear | `ORA-20101: TrueKm rule: data changes are not allowed on weekdays (Monday 14-Dec-2026). Try again on the weekend.` and the ORA-20102 holiday message (Q1, Q7); shown in the app: `screenshots/phase6_05_app_smoke_output.txt` |
| &#9745; | TKPROF output for both traced transactions | `trace/tkm_txn1_tkprof.txt`, `trace/tkm_txn2_tkprof.txt`, comparison `trace/README.md`; spools `screenshots/phase6_trace_01_txn1.txt`, `phase6_trace_02_txn2.txt`, `phase6_trace_03_literals_vs_binds.txt` |
| &#9745; | An SQL injection attempt fails | `screenshots/phase6_injection_01_tests.txt` (Q6) |
| &#9745; | A user without the required privileges is blocked | `screenshots/phase6_security_02_access_tests.txt` section A (buyer: ORA-00942, ORA-01031, PLS-00201) and B2/B3 (inspector) |

**Code and files.** Triggers and function: `plsql/triggers/`; audit queries: `queries/05_audit_log.sql`; trace: `trace/`; security: `security/` (`01_roles_users_grants.sql`, `02_access_tests.sql`, `03_inspector_weekday_denial.sql`, `04_search_vehicles.sql`, `05_injection_tests.sql`, `run_security.sh`); evidence: `screenshots/phase6_*`. Every script starts with a header (name, student ID, group, project).
