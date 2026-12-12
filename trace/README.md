# Phase VI Task 5: SQL Trace and TKPROF (report Q4)

Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm | PDB: `c_20251sen120_patrick_tkm_db` | Run: Sat 12 Dec 2026 as `PATRICK_ADMIN`

Two different transactions were traced with `DBMS_SESSION.SESSION_TRACE_ENABLE(waits => TRUE, binds => TRUE)` (trace file identifiers `TKM_TXN1`, `TKM_TXN2`, `TKM_PARSE`), then formatted inside the container with
`$ORACLE_HOME/bin/tkprof <trc> <out> sys=no sort=prsela,exeela,fchela`. The trace files were found with `SELECT value FROM v$diag_info WHERE name = 'Default Trace File'` (`/opt/oracle/diag/rdbms/xe/XE/trace/XE_ora_<pid>_<identifier>.trc`).

| File | What it is |
|---|---|
| [`01_txn1_buyer_read.sql`](01_txn1_buyer_read.sql) → [`tkm_txn1_tkprof.txt`](tkm_txn1_tkprof.txt) | **Transaction 1, read path**: `truekm_pkg.vehicle_history_report` for the 20 vehicles with the longest history (96 report rows), then the same read as one bind query on `vw_vehicle_history` |
| [`02_txn2_write_rollback.sql`](02_txn2_write_rollback.sql) → [`tkm_txn2_tkprof.txt`](tkm_txn2_tkprof.txt) | **Transaction 2, write path**: 5 × `record_inspection` (reading 1 → FLAGGED, OPEN alert) + 5 × `review_alert` (CONFIRMED_FRAUD) in one transaction, then `ROLLBACK`. Allowed because 12 Dec 2026 is a Saturday and not a holiday. INSPECTION 4,815 → 4,820 inside, 4,815 after; ODOMETER_ALERT 11 → 16 inside, 11 after |
| [`03_literals_vs_binds.sql`](03_literals_vs_binds.sql) → [`tkm_parse_contrast_tkprof.txt`](tkm_parse_contrast_tkprof.txt) | Optional contrast: 50 queries with a concatenated literal vs 50 with a bind variable |
| [`run_trace.sh`](run_trace.sh) | Runner (password from the `TKM_PWD` environment variable on stdin; nothing stored) |

Spools (PDB name, user, SYSDATE on top): [`phase6_trace_01_txn1.txt`](../screenshots/phase6_trace_01_txn1.txt), [`phase6_trace_02_txn2.txt`](../screenshots/phase6_trace_02_txn2.txt), [`phase6_trace_03_literals_vs_binds.txt`](../screenshots/phase6_trace_03_literals_vs_binds.txt).

## Numbers from the TKPROF files

Units: count; CPU / elapsed in seconds; `query` = consistent-read buffers, `current` = current-mode buffers (changes).

**Whole transaction** (the traced PL/SQL block is the non-recursive statement; everything it runs is recursive):

| | Parse (count / cpu / ela) | Execute (count / cpu / ela) | Fetch (count / cpu / ela) | query | current | rows |
|---|---|---|---|---|---|---|
| **TXN1 read**, recursive SQL | 103 / 0.36 / 0.36 | 288 / 1.27 / 1.32 | 424 / 0.27 / 0.26 | 1,249 | 0 | 453 |
| **TXN2 write**, recursive SQL | 33 / 0.11 / 0.11 | 140 / 0.45 / 0.45 | 82 / 0.07 / 0.07 | 296 | **326** | 104 |
| TXN1 non-recursive (the block itself) | 4 / 0.39 / 0.39 | 5 / 0.48 / 0.45 | 0 | 49 | 0 | 5 |
| TXN2 non-recursive | 6 / 0.14 / 0.14 | 7 / 0.12 / 0.12 | 0 | 1 | 154 (ROLLBACK) | 6 |

**Key statements**:

| Statement | Parse | Execute | Fetch | Elapsed | Reading |
|---|---|---|---|---|---|
| TXN1 report query inside `vehicle_history_report` (`SELECT I.INSPECTION_ID … LAG(…) … WHERE I.VEHICLE_ID = :B1`) | 20 | 20 | 116 | 0.20 | one soft parse per call: a REF CURSOR is opened afresh on every call; 6 rows/fetch → 116 fetches for 96 rows |
| TXN1 `vw_vehicle_history … WHERE vehicle_id = :B1` (bind) | **1** | 20 | 20 | 0.21 | parsed once, executed 20 times |
| TXN1 `SELECT PARAM_VALUE FROM TKM_CONFIG WHERE PARAM_NAME = :B1` | 1 | **120** | 120 | 0.18 | 6 config reads per report, same 6 values every time |
| TXN1 `SELECT VEHICLE_ID FROM VEHICLE WHERE VEHICLE_ID = :B1` | 40 | 40 | 40 | 0.07 | existence check, once per report and once in the risk score |
| TXN2 `INSERT INTO AUDIT_LOG` (autonomous logger) | 1 | **15** | 0 | 0.07 | 5 inspection inserts + 5 alert inserts + 5 alert updates, each logged and committed (`COMMIT` executed 15 times) |
| TXN2 `SELECT USER_ID FROM APP_USER WHERE UPPER(USERNAME) = :B1` | 1 | 15 | 15 | 0.06 | 120 buffer gets for 15 executions (8 per call): one lookup per audit row |
| TXN2 `INSERT INTO INSPECTION` / `INSERT INTO ODOMETER_ALERT` / `UPDATE ODOMETER_ALERT` | 1 each | 5 each | 0 | 0.06 / 0.04 / 0.09 | 82 / 68 / 41 current buffers |
| TXN2 `ROLLBACK` | 1 | 1 | 0 | 0.01 | undoes 154 current-mode buffer changes; the 15 autonomous audit rows were already committed and stay |

## How the two transactions differ

* **Fetch**: TXN1 is a read workload. Fetch is 424 calls and 1,249 consistent-read buffers (453 rows); TXN2 has 82 fetches and 296 buffers. TXN2 does the opposite on **execute**: 326 current-mode buffer gets (inserts, updates, undo/redo) against 0 in TXN1, and its time sits in the DML executes (INSERT/UPDATE) and the 15 autonomous commits.
* **Parse**: TXN1 has 103 recursive parses and 31 library-cache misses during parse (first time the statements are seen in this instance), TXN2 33. Both parse counts are mostly soft parses of the same bind-variable statements: parse CPU is 0.36 s of 1.91 s CPU in TXN1 and 0.11 s of 0.64 s in TXN2. Binds are used everywhere (`:B1` …), so a statement is shared instead of being compiled again per row.
* **Execute time**: TXN1 1.32 s elapsed (288 executes, dominated by the 120 config reads and 20 report/risk queries); TXN2 0.45 s (140 executes). The whole traced runs were about 2 s and under 1 s on this emulated Oracle XE container, so absolute times are only useful to compare the two transactions, not as production figures. I/O is negligible: disk reads 29 in TXN1 (all in one first-time `db file sequential read` group, 0.00 s total), 0 in TXN2.
* **Plans**: every report query uses `INDEX RANGE SCAN IDX_INSPECTION_VEHICLE_ID_TEST_DATE` (cr = 6 for a 7-row vehicle); there is no full scan of INSPECTION in the buyer path. The audit user lookup in the write path is the one statement that scans (an `INDEX FAST FULL SCAN` of `UQ_APP_USER_USERNAME`, see below).

## Literals vs bind variables (`tkm_parse_contrast_tkprof.txt`)

50 queries with a concatenated literal produced **50 separate statements**, each with `Parse 1`, 0.71 s of parse CPU in total and a library-cache miss each; the same 50 queries with a bind (`:v`) produced **one statement: Parse 1, Execute 50, Fetch 50**, 0.05 s CPU in total. Recursive totals of that trace: Parse 52 (1.02 s CPU) vs Execute 101 (0.07 s). This is the same reason (Q6) the application never concatenates values into SQL: it is slower *and* injectable.

## What I would change, based on these results

1. **Cache the TKM_CONFIG values per session** (package-level variables read once): the same 6 lookups run 120 times for 20 reports (0.18 s, 240 buffers); they would run 6 times.
2. **Look the audit user up cheaply**: `UPPER(USERNAME) = :B1` costs 8 buffer gets per audit row and cannot probe the unique index (the plan is an `INDEX FAST FULL SCAN`). Either a function-based index on `UPPER(username)` or comparing a stored upper-case column would turn it into an index probe. Only matters for bulk writes, but it runs once per audit row.
3. **Batch the audit rows of one statement** (the compound trigger already writes one summary per statement on INSPECTION; the simple triggers on `ODOMETER_ALERT` still commit once per statement). Fifteen autonomous commits for five business operations is the price of keeping DENIED/ALLOWED rows even after a rollback; I would keep the autonomous transaction but not add more audit points.
4. **Bigger fetch batch for the report cursor**: the application can set a fetch size (arraysize) so 96 rows need fewer than 116 fetch calls (Streamlit/`python-oracledb` `cursor.arraysize`).
5. Keep binds everywhere and keep `vw_vehicle_history` as the buyer entry point: one parse, many executes (TXN1 part B).

Nothing was changed in the database because of these findings; they are recommendations.
