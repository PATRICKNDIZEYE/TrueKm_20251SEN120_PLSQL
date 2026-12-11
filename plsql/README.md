# Phase V: PL/SQL development: design answers

**Name:** Patrick Ndizeye | **Student ID:** 20251SEN120 | **Group:** C | **Project:** TrueKm: Vehicle Inspection History and Odometer Fraud Detection System
**PDB:** `c_20251sen120_patrick_tkm_db` | **Schema:** `patrick_admin`

The business logic follows [`docs/business_process/business_process_explanation.md`](../docs/business_process/business_process_explanation.md) (record, compare with the last reading, VERIFIED or FLAGGED + alert, officer review, buyer report) on the Phase IV tables ([`data_dictionary.md`](../docs/design/data_dictionary.md)). Nothing in the Phase IV tables was altered. Two small supporting tables were added in [`setup/00_support_objects.sql`](setup/00_support_objects.sql): `TKM_CONFIG` (thresholds) and `TKM_TEST_LOG` (test results).

## What was built

| # | Object | Kind | Parameters | Script |
|---|---|---|---|---|
| 1 | `is_valid_reading` | function (validation) | IN reading → `'Y'`/`'N'` | [functions/01](functions/01_is_valid_reading.sql) |
| 2 | `count_open_alerts` | function (lookup) | IN vehicle (optional) → number | [functions/02](functions/02_count_open_alerts.sql) |
| 3 | `avg_miles_per_year` | function (calculation) | IN vehicle → miles/year | [functions/03](functions/03_avg_miles_per_year.sql) |
| 4 | `truekm_pkg` spec | package | 3 procedures + 2 functions + named exceptions and error codes | [packages/04](packages/04_truekm_pkg_spec.sql) |
| 5 | `truekm_pkg` body | package body | + 3 private subprograms | [packages/05](packages/05_truekm_pkg_body.sql) |
| 6 | `rescan_history` | procedure (batch job) | IN commit mode, **IN OUT** running counter, OUT batches | [procedures/06](procedures/06_rescan_history.sql) |

Inside `truekm_pkg`: procedures `record_inspection`, `review_alert`, `vehicle_history_report`; functions `get_last_reading`, `rollback_risk_score` (and `is_valid_reading`, `count_open_alerts`, `avg_miles_per_year` standalone); private (body only) `get_config_num`, `last_valid_inspection`, `risk_level_for`. `rescan_history` is standalone because it is a scheduled batch job (the only one allowed to commit) and uses the package's constants. In total **5 functions and 5 procedures**: my 4 procedures (`record_inspection`, `review_alert`, `vehicle_history_report`, `rescan_history`) plus `LOG_STEP`, the Phase IV loader helper that is also in the schema. Run order (also in [`run_all.sql`](run_all.sql)): 00 setup → functions 01–03 → package spec 04 → package body 05 → procedure 06 → compile proof 07. Everything, tests and analytics included, is run by `sh plsql/run_phase5.sh` (the password is typed at run time, never stored).

Procedure parameters (the "which parameters does each task need" question):

| Procedure | IN | OUT | IN OUT | Changes data? |
|---|---|---|---|---|
| `record_inspection` | vehicle, test type, outcome, date, class, reading, postcode area, recording user | `p_inspection_id`, `p_status` | – | yes (INSPECTION, ODOMETER_ALERT) |
| `review_alert` | alert id, decision, reviewer, optional corrected inspection | `p_alert_status` | – | yes (ODOMETER_ALERT, INSPECTION) |
| `vehicle_history_report` | vehicle id | `SYS_REFCURSOR`, risk score, risk level | – | no |
| `rescan_history` | `p_commit_each_batch` (`Y`/`N`) | batches | `p_alerts_created`: running total, the caller passes it in and gets it back increased by this run's alerts (NULL counts as 0; unchanged on error) | yes (batch job) |

---

## Design questions

### 1. Which business problem does each procedure and function solve, and why in the database rather than the application?

| Subprogram | Business problem it solves |
|---|---|
| `record_inspection` | An inspector enters a reading; the system must compare it with the vehicle's last valid reading and save it VERIFIED, or FLAGGED with an OPEN alert linking both inspections. A correction is a new inspection; an old reading is never updated. |
| `review_alert` | The compliance officer decides if a drop is a typing error (alert CLOSED_TYPO and the bad inspection ARCHIVED, never deleted) or fraud (CONFIRMED_FRAUD). Reviewer and time are stored. |
| `vehicle_history_report` | A buyer needs tests, readings, alerts and a risk level in one result. |
| `rescan_history` | Readings that slipped in without an alert (bulk import, back-dated test, a failed process) must be found and alerted. |
| `is_valid_reading` | One definition of "a reading we accept" for the form, the procedure and the Phase VI trigger. |
| `get_last_reading` | The comparison value behind the rollback rule. |
| `rollback_risk_score` | Turns the vehicle's alerts into a score and (via the private `risk_level_for`) LOW/MEDIUM/HIGH for buyers. |
| `count_open_alerts` | The compliance officer's queue size (per vehicle or overall). |
| `avg_miles_per_year` | Plausibility check: how much a vehicle normally drives. |

**Why in the database:** (1) the fraud rule must hold for *every* writer: the Streamlit app (Phase VII), SQL*Plus, a bulk load, so it cannot be left to one app's code; (2) the check, the insert and the alert must be one transaction next to the data, with no network trip between them; (3) the compare-with-last-reading step reads the vehicle's history, which is much faster inside Oracle than shipping rows to Python; (4) the app stays thin: it only displays data and sends input, as the project proposal says.

### 2. How will the code keep working if a column's data type or size changes?

Every variable and parameter that holds a column value is declared with `%TYPE` (for example `p_odometer_reading IN inspection.odometer_reading%TYPE`) and every whole-row variable with `%ROWTYPE` (`v_prev inspection%ROWTYPE`, `v_alert odometer_alert%ROWTYPE`). If `odometer_reading` goes from `NUMBER(8)` to `NUMBER(10)`, or `make_name` from 60 to 80 characters, nothing needs editing: the procedures are recompiled automatically on next use and pick up the new definition. Status values are package constants typed `%TYPE` of their column. The test harness uses `%TYPE`/`%ROWTYPE` too, so the tests survive the same change.

### 3. Which values might change and how are they kept out of the code?

| Value | Where it lives |
|---|---|
| lowest / highest accepted reading (`MIN_READING` 0, `MAX_READING` 999,999) | `TKM_CONFIG` |
| rows per bulk batch (`BULK_LIMIT` 500) | `TKM_CONFIG` |
| risk points per alert status (`PTS_CONFIRMED_FRAUD` 50, `PTS_OPEN_ALERT` 25, `PTS_CLOSED_TYPO` 5), cap `RISK_SCORE_CAP`, level limits `RISK_HIGH_MIN` 50, `RISK_MEDIUM_MIN` 20 | `TKM_CONFIG` |
| status words (`VERIFIED`, `FLAGGED`, `ARCHIVED`, `OPEN`, `CLOSED_TYPO`, `CONFIRMED_FRAUD`, role `COMPLIANCE_OFFICER`), risk labels, error codes | package constants in `truekm_pkg` (one place) |
| 365.25 days per year | a local constant in `avg_miles_per_year` (a calendar fact, not a business rule) |

Changing a threshold is one `UPDATE tkm_config`, with no recompilation. The tests prove the code reads the table: they change a value inside a transaction (cap to 10, `BULK_LIMIT` to 2), see the behaviour change, and roll back.

### 4. Which Oracle errors can each subprogram raise, and how are they turned into user messages?

Every subprogram has an exception section that rolls back its own work (where it changed data), and raises `RAISE_APPLICATION_ERROR` with a code in the range -20001 to -20099 and a readable text. Predefined and `PRAGMA EXCEPTION_INIT` errors:

| Code | Meaning | Comes from | Example message |
|---|---|---|---|
| -20001 | unknown vehicle | `NO_DATA_FOUND` / user-defined `e_unknown_vehicle` | `record_inspection: vehicle 99999999 does not exist` |
| -20002 | invalid reading | user-defined `e_invalid_reading` | `odometer reading -5 is not a whole number from 0 to 999999` |
| -20003 | invalid input (null, future date, bad decision, bad flag) | user-defined `e_invalid_input` | `decision REOPENED is not allowed; use CLOSED_TYPO or CONFIRMED_FRAUD` |
| -20004 | alert not found | `e_alert_not_found` | `alert 99999999 does not exist` |
| -20005 | alert already decided | `e_alert_reviewed` | `alert 75 was already decided (CLOSED_TYPO)` |
| -20006 | reviewer not an active compliance officer | `e_bad_reviewer` | `user 18 is not an active COMPLIANCE_OFFICER` |
| -20007 | referenced row missing (test type, outcome, user) | **ORA-02291** via `PRAGMA EXCEPTION_INIT` | `test type ZZ, outcome ... or recording user ... does not exist` |
| -20008 | duplicate | `DUP_VAL_ON_INDEX` | `this inspection or its alert already exists` |
| -20009 | value wrong type / too long | `VALUE_ERROR`, **ORA-12899** | `a value is too long for its column (postcode area is 1-2 letters)` |
| -20010 | setting missing or not numeric in `TKM_CONFIG` | `NO_DATA_FOUND` / `VALUE_ERROR` in a config lookup | `Setting BULK_LIMIT is missing from TKM_CONFIG` |
| -20012 | a table CHECK rule broken | **ORA-02290** via `PRAGMA EXCEPTION_INIT` | `test class must be 1-7, postcode area 1-2 capital letters` |
| -20099 | anything unexpected (`WHEN OTHERS`) | everything else | `record_inspection failed: ORA-...` |

A code that is already in the -20000 range (raised by a called function or a trigger) is passed through unchanged after the rollback, so its message is not hidden. The named exceptions are declared in the package spec and tied to the codes (`PRAGMA EXCEPTION_INIT(e_unknown_vehicle, -20001)`), so a caller can write `WHEN truekm_pkg.e_unknown_vehicle`. Which handlers each subprogram has is shown by the invalid tests in [`tests/test_results.md`](../tests/test_results.md).

### 5. Where should each COMMIT happen: in the procedure or in the caller? Why?

**In the caller.** `record_inspection` and `review_alert` never commit (nor does the rest of the package). The caller (the Streamlit app in Phase VII, a test script, a Phase VI trigger-driven flow) knows the whole unit of work; a procedure that commits by itself would make it impossible to combine two calls into one unit or to cancel them. The Phase VI triggers also must not commit. The procedure only guarantees that it leaves either all of its own changes or none (savepoint, see Q9 below). `vehicle_history_report` and the functions do not change data.

**One exception, documented:** `rescan_history` is a batch job. With `p_commit_each_batch => 'Y'` it commits after every `BULK_LIMIT` rows so that a million-row scan does not hold one huge undo segment and finished batches survive a late failure; if a batch fails it rolls back only the uncommitted batch (a plain `ROLLBACK`, since the savepoint no longer exists after a commit). The default is `'N'`: no commit, the caller decides (the tests use this mode and roll back).

### 6. What does each window-function result tell you, and what decision follows?

Five queries in [`analytics/`](analytics/) (each file has the business question, the query, the explained result and the decision):

| File | Function | What it tells | Decision it supports |
|---|---|---|---|
| [01_lag_mileage_drops](analytics/01_lag_mileage_drops.sql) | `LAG` | The 11 drops: three of ~100,000 miles (rollback), others of 1–3,000 miles (typing) | Officer reviews the biggest drops first, closes tiny ones as typos |
| [02_rank_makes_alert_rate](analytics/02_rank_makes_alert_rate.sql) | `RANK`, `DENSE_RANK` | SKODA, MINI, NISSAN have the highest flagged share; failure rank differs | Where to sample inspection centres first; not to blame a make |
| [03_running_total_inspections](analytics/03_running_total_inspections.sql) | `SUM() OVER`, `AVG() OVER` | ~200 tests a month, autumn peak, 9 of 11 flags in 2023 | Staff the review queue for the autumn peak |
| [04_ntile_annual_mileage](analytics/04_ntile_annual_mileage.sql) | `NTILE`, `PERCENT_RANK` | Quartile cut-offs ≈ 3,690 / 6,375 / 9,905 miles per year; negatives sit in quartile 1 | Use the quartiles as a plausibility band for the risk score |
| [05_lead_next_test_gap](analytics/05_lead_next_test_gap.sql) | `LEAD` | Longest gaps 538–671 days; odd miles per year inside them | Reminders for overdue tests and extra checks for implausible gaps |

### 7. How do you prove every object compiled without errors?

[`setup/07_compile_proof.sql`](setup/07_compile_proof.sql) (run at the end of the build, spooled to `screenshots/phase5_01_build_output.txt`) selects from `USER_OBJECTS` (all `VALID`), from `USER_ERRORS` (must say `no rows selected`), counts procedures and functions, lists the package's public subprograms and the ones that exist only in the body. Each script also ends with `SHOW ERRORS`. A reviewer can repeat it as SYS: `SELECT object_name, object_type, status FROM dba_objects WHERE owner='PATRICK_ADMIN' ...` and `SELECT * FROM dba_errors WHERE owner='PATRICK_ADMIN'`.

### 8. Which naming convention is used, and why does it matter?

| Thing | Convention | Example |
|---|---|---|
| tables, columns | lower snake case, singular (Phase IV) | `odometer_alert.flagged_inspection_id` |
| procedures | verb + noun | `record_inspection`, `review_alert`, `rescan_history` |
| functions | `is_` / `get_` / `count_` / noun describing the result | `is_valid_reading`, `get_last_reading` |
| package | `<project>_pkg` | `truekm_pkg` |
| parameters | `p_` prefix | `p_odometer_reading` |
| local variables | `v_` prefix | `v_prev` |
| constants | `c_` prefix (error codes `c_err_…`, statuses `c_insp_…`/`c_alert_…`) | `c_err_unknown_vehicle` |
| explicit cursors | `cur_` prefix | `cur_missing_alerts` |
| collection types | `t_` prefix | `t_flagged_ids` |
| user-defined exceptions | `e_` prefix | `e_invalid_reading` |
| settings in `TKM_CONFIG` | UPPER_SNAKE | `BULK_LIMIT` |
| savepoints | `sp_<procedure>` | `sp_record_inspection` |
| scripts | `NN_name.sql`, NN = run order | `05_truekm_pkg_body.sql` |

The prefixes stop a parameter named like a column (`vehicle_id`) from being read as the column inside a SQL statement (a classic PL/SQL bug), make the kind of every name visible at a glance in a long body, and let the next student (or the Phase VII developer) read and extend the code without asking.

---

## Transactions (Q9 of the requirements table): which operations succeed or fail as one unit?

* `record_inspection`: the inspection INSERT and the alert INSERT. `SAVEPOINT sp_record_inspection` is the first statement; every handler does `ROLLBACK TO SAVEPOINT` before it re-raises, so a FLAGGED inspection can never exist without its alert.
* `review_alert`: the alert UPDATE and the inspection ARCHIVE. `SAVEPOINT sp_review_alert`, same pattern.
* `rescan_history`: `SAVEPOINT sp_rescan_history`; per batch the status UPDATE and alert INSERT; with batch commit only the current batch is rolled back.

Proof: [`tests/05_transaction_rollback_test.sql`](../tests/05_transaction_rollback_test.sql). A temporary trigger forces the second statement of `review_alert` (case A) and of `record_inspection` (case B) to fail after the first one succeeded; counts and a row checksum of INSPECTION and ODOMETER_ALERT are identical before and after, without the test issuing any ROLLBACK. Case C shows a caller's own `SAVEPOINT` around two calls. Output: `screenshots/phase5_06_transaction_output.txt`.

## Explicit cursor, BULK COLLECT and FORALL: when is bulk faster?

`rescan_history` opens `cur_missing_alerts` (explicit cursor: every inspection whose reading is lower than the vehicle's previous valid reading and that has no alert), fetches `BULK COLLECT ... LIMIT BULK_LIMIT` into two collections, and writes each batch with two `FORALL` statements (UPDATE status to FLAGGED, INSERT alert). **Row by row**, each of the N drops costs two switches between the PL/SQL and SQL engines; **with FORALL** the whole batch of up to 500 rows goes in one switch, so the work is dominated by the DML itself. Bulk wins when many rows are affected (after importing thousands of back-dated tests, or after a new rule); for a single inspection (`record_inspection`) one INSERT is already optimal and bulk gives nothing. `LIMIT` keeps PGA memory bounded however many rows are found. On the current data the cursor returns 0 rows because the 11 alerts exist already, which the test shows; the other tests insert drops and roll back.

## Testing questions (answered by the recorded results)

Results: [`tests/test_results.md`](../tests/test_results.md) (generated from `TKM_TEST_LOG`; screenshots in `screenshots/phase5_*`).

1. **Normal inputs that succeed:** a higher reading is VERIFIED, a lower one FLAGGED with an OPEN alert, both decisions of `review_alert`, a report for a vehicle with and without alerts, `rescan_history` with a counter passed through.
2. **Edge cases:** equal reading (VERIFIED), first-ever inspection, reading 0, reading = `MAX_READING` (accepted) and +1 (rejected), test date = today, back-dated test, vehicle with no readings, IN OUT counter passed through `rescan_history` (starts at 100 / NULL / 10), one reading / same-day readings for `avg_miles_per_year`.
3. **Invalid inputs rejected:** unknown vehicle (-20001), negative / fractional / NULL reading (-20002), future date, NULL arguments, bad decision (-20003), unknown alert (-20004), second decision on a decided alert (-20005), buyer / inspector / unknown / deactivated reviewer (-20006), unknown test type or user (-20007), table-rule breaks (-20012), too-long values (-20009), missing setting (-20010).
4. **Recording:** each test writes expected and actual to `TKM_TEST_LOG` through an autonomous transaction, so the log survives the rollback of the test data; PASS/FAIL is computed in the database.
5. **Part-way failure leaves data unchanged:** the transaction test above.

After all tests the Phase IV counts are unchanged (INSPECTION 4,815, ODOMETER_ALERT 11, …): `screenshots/phase5_08_final_counts_output.txt`.
