# TrueKm: Vehicle Inspection History and Odometer Fraud Detection System

| | |
|---|---|
| **Student** | Patrick Ndizeye |
| **Student ID** | 20251SEN120 |
| **Course** | INSY 8311 — Database Development with PL/SQL |
| **Instructor** | Eric Maniraguha |
| **Group** | C |
| **PDB name** | `c_20251sen120_patrick_tkm_db` |
| **Repository** | https://github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL |
| **Keywords** | odometer fraud, inspection history, vehicle verification |

> Status: **Phases 0–V are complete**. Sections marked _to be completed_ are filled in during later phases.

## Problem statement

Used-car buyers are hurt most: they pay for a car whose real mileage they cannot check. Garages and insurers are hurt too, because repair advice and cover depend on a mileage figure that may be false; insurers are already testing photo-based odometer reading (Rosacker et al., 2021). The fraud is simple. A seller rolls the odometer back between two inspections, and there is no single history for the buyer to check. In the EU, up to 50% of cross-border used cars are estimated to have manipulated odometers, adding about €3,000 per car and costing at least €1.31 billion (Heflich, 2018). A database is the fix because readings are recorded over time for each vehicle, and a trigger can catch a new reading that is lower than the previous one. A lower reading can also be a typing error (Wilson et al., 2013), so TrueKm records an alert for review instead of deleting it.

## Proposed solution

TrueKm is an Oracle PL/SQL database that stores vehicle inspection and odometer records. Triggers and procedures check every new reading against the vehicle's earlier readings and record an alert when a reading is lower. A buyer enters a vehicle ID in a simple web app and gets a verified history report: past tests, readings over time, alerts and a risk level.

## Objectives

**Main objective:** Design and build an Oracle PL/SQL system that records vehicle inspection history and detects odometer rollback, so a used-car buyer can see a verified mileage report.

**Specific objectives:**

1. Load a sample of the DVSA anonymised MOT data into normalised (3NF) Oracle tables, and validate it (units, zero and missing readings).
2. Implement a trigger that compares each new odometer reading with the vehicle's previous reading, and blocks or flags a lower one.
3. Write a PL/SQL package with procedures and functions to record an inspection, compute a mileage-consistency risk score and produce a vehicle history report.
4. Keep an audit log of denied or flagged actions (who, what, when) using triggers.
5. Build a simple Streamlit app, connected to the Oracle database, that lets a user enter an inspection and view a history report by calling the PL/SQL code.

## Data source

**Rwanda context and why UK data.** UNEP's 2020 study, as reported by Down To Earth (Pandey, 2020), found Rwanda had no age limit on imported light-duty vehicles, and that 5.6 million of 14 million used light-duty vehicles exported by the EU, Japan and the US in 2015–2018 went to Africa. I found no public Rwandan odometer or inspection dataset, so TrueKm uses UK MOT data, which has the same structure a Rwandan inspection centre would produce.

UK Department for Transport / DVSA **Anonymised MOT tests and results**, a real dataset of MOT tests with make, model, odometer reading and failure reasons. Link: https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test
Licence on the page: UK Open Government Licence. Contains no names or registration plates. Details, fields and caveats: [data/dataset_card.md](data/dataset_card.md). The full dataset is large (the 2023 results ZIP alone is about 1.2 GB), so a sample will be loaded.

## Innovation

**Option: User interface.** A **Streamlit** app using the **python-oracledb** driver. The app calls the PL/SQL procedures and functions. It only displays data and sends input; the rules (rollback check, alerts, audit) stay in PL/SQL.
Why Streamlit rather than Flask: the app is a form plus tables and charts, which Streamlit builds in plain Python with no HTML templates or routes. This keeps the effort on the database. Flask is a good fallback if I need finer control of pages.
_Details, run steps and screenshots: to be completed (Phase VII, `innovation/`)._

## Planned tables (draft, to be normalised in Phase II)

| Table | Purpose |
|-------|---------|
| `VEHICLE` | One row per anonymous vehicle: make, model, fuel type, first use date |
| `VEHICLE_MODEL` / `FUEL_TYPE` / `TEST_CLASS` | Lookup tables (reduce repetition, 3NF) |
| `POSTCODE_AREA` | Test location (area only) |
| `INSPECTION` | One row per MOT test: vehicle, date, type, result, odometer reading, unit, area |
| `FAILURE_ITEM` and `REJECTION_REASON` | Reasons for failure per test, and their descriptions |
| `ODOMETER_ALERT` | Flagged readings: previous and new reading, status (open / reviewed) |
| `AUDIT_LOG` | Denied and flagged actions with user and time |

## Planned PL/SQL features

| Feature | Where it is used |
|---------|------------------|
| Procedure `record_inspection` | Saves a new test from the app and checks the reading |
| Procedure `load_sample` (bulk) | Moves staged MOT rows into the final tables |
| Function `get_last_reading` | Returns a vehicle's latest earlier reading |
| Function `rollback_risk_score` | Gives a risk level from the vehicle's reading history |
| Procedure `vehicle_history_report` | Returns the report shown to the buyer |
| Explicit cursor | Walks a vehicle's inspections in date order to find drops and unusual jumps |
| Package `truekm_pkg` | Groups the above |
| Trigger on `INSPECTION` | Blocks (when entered through the app) or flags (during bulk load) a reading lower than the previous one; designed to avoid the "mutating table" error |
| Audit trigger | Writes denied and flagged actions to `AUDIT_LOG` |
| Exception handling | Named exceptions for rollback, unknown vehicle and bad unit |

## Repository layout (Phase 0 subset)

```
README.md
data/            raw/ · dataset_card.md
docs/research/   research_log.md
docs/proposal/   proposal.md
docs/presentation/ outline.md
```
Later folders (`database/`, `plsql/`, `queries/`, `tests/`, `innovation/`, `screenshots/`, `docs/design/` ...) will be added in their phases.

## Phase I – Business Process Modeling

### Selected Business Process
**Vehicle Inspection Recording, Odometer Rollback Detection, and History Verification** — This process models how periodic vehicle inspections and odometer readings are entered by inspectors via the Streamlit interface, validated automatically by Oracle PL/SQL triggers against prior `INSPECTION` records, escalated to compliance officers via `ODOMETER_ALERT` and `AUDIT_LOG` when a lower reading is detected, and retrieved by used-car buyers as a verified history and risk report.

[![TrueKm Business Process Diagram](docs/business_process/business_process_diagram.png)](docs/business_process/business_process_diagram.png)

Click the image or the published link for the interactive version.

### Modeling Tool Used
- **Tool:** diagrams.net (draw.io)

### Deliverables
- **Published Interactive Diagram:** [View TrueKm Business Process Diagram](https://viewer.diagrams.net/?tags=%7B%7D&lightbox=1&viewer-ui=classic&highlight=0000ff&edit=_blank&layers=1&nav=1&title=Business_Process_Diagram&dark=auto#Uhttps%3A%2F%2Fdrive.google.com%2Fuc%3Fid%3D1d5ttdqz6xLeGmROLhM-MBDTJopRWm9QE%26export%3Ddownload)
- **Diagram PDF:** [docs/business_process/business_process_diagram.pdf](docs/business_process/business_process_diagram.pdf)
- **One-Page Explanation:** [docs/business_process/business_process_explanation.pdf](docs/business_process/business_process_explanation.pdf)

## Phase II – Data Sourcing, Normalization and Logical Design

- **Data:** [data/dataset_card.md](data/dataset_card.md): source, licence, extract (4,815 tests, 6,956 failure items) and quality counts. Raw files in `data/raw/` are never edited.
- **Normalization:** [docs/design/normalization.md](docs/design/normalization.md): UNF → 1NF → 2NF → 3NF with real rows, functional dependencies checked against the data (`scripts/check_fds.py`), the field mapping (Phase IV cleaning checklist) and the in-class walkthrough.
- **Data dictionary:** [docs/design/data_dictionary.md](docs/design/data_dictionary.md): 14 tables in 3NF, every column with meaning, keys, required/unique, rules and source.
- **ERD (crow's-foot):** Phase II logical ERD generated by [docs/design/erd.py](docs/design/erd.py); the Phase IV final ERD is [docs/design/erd.drawio](docs/design/erd.drawio), exported to [docs/design/erd.png](docs/design/erd.png).

[![TrueKm final ERD (draw.io export)](docs/design/erd.png)](docs/design/erd.png)

## Phase III – Database (PDB) creation

- **PDB:** `c_20251sen120_patrick_tkm_db` (in the local Oracle XE 21c container `oracle-xe`)
- **Admin user:** `patrick_admin` (DBA role; default tablespace `tkm_data`, temporary `tkm_temp`)
- **Tablespaces:** `tkm_data` 100M (autoextend +10M, max 1G), `tkm_idx` 50M (+10M, max 500M), `tkm_temp` temporary 50M (+10M, max 500M)
- **Archive log:** ARCHIVELOG enabled on the CDB (local installation only), explained in `04_archive_log.sql`

**Start the environment**

```
colima start oracle
docker start oracle-xe
```

**Run order** (from the repo root; scripts prompt for passwords at run time, none are stored in the repo):

1. `database/setup/01_create_pdb.sql` – create/open/save the PDB and set the EM Express HTTPS port 5520
2. `database/setup/02_create_user.sql` – create `patrick_admin`, grant DBA
3. `database/setup/03_tablespaces.sql` – tablespaces, user defaults and quotas
4. `database/setup/04_archive_log.sql` – show mode, enable ARCHIVELOG (restarts the whole CDB)
5. `database/setup/05_verify.sql` – verification queries, connects as `patrick_admin`

Example: `sqlplus / as sysdba @database/setup/01_create_pdb.sql` (05 uses `sqlplus /nolog @database/setup/05_verify.sql`). Spooled outputs are in `screenshots/phase3_<nn>_output.txt`.

**EM Express:** https://localhost:5520/em – user `patrick_admin`, password `<your_password>`, container name `c_20251sen120_patrick_tkm_db` if asked.

**EM Express screenshots:**

![EM Express Database Home for the PDB](screenshots/phase3_em_home.png)

EM Express Database Home for `c_20251sen120_patrick_tkm_db`, logged in as `patrick_admin`.

![EM Express Tablespace page](screenshots/phase3_em_tablespaces.png)

EM Express Tablespace page listing SYSAUX, SYSTEM, TEMP, TKM_DATA, TKM_IDX, TKM_TEMP and UNDOTBS1.

![EM Express TKM tablespaces with their datafiles](screenshots/phase3_em_tablespaces_datafiles.png)

EM Express tablespace tree with the datafiles of TKM_DATA (`tkm_data01.dbf`), TKM_IDX (`tkm_idx01.dbf`) and TKM_TEMP (`tkm_temp01.dbf`).

> **Note:** EM Express 21c shows 'UNLIMITED' in its Max Size column even for the datafiles. The real per-file limits (TKM_DATA 1024 MB, TKM_IDX 500 MB, TKM_TEMP 500 MB, next 10 MB) are shown by dba_data_files/dba_temp_files in screenshots/phase3_05_output.txt.

## Phase IV – Tables, data loading and validation

**Part A – Design and build (done)**

- Final design and justification: [`docs/design/data_dictionary.md`](docs/design/data_dictionary.md) (Phase IV section: tables, 3NF, keys, column dictionary, referential actions, foreign-key decision table, key updates, indexes, views)
- Final ERD (Phase IV): [`docs/design/erd.drawio`](docs/design/erd.drawio) (draw.io; open at app.diagrams.net), generated from the live schema by [`scripts/make_erd_drawio.py`](scripts/make_erd_drawio.py) (queries `dba_tab_columns` / `dba_constraints` / `dba_cons_columns`, saves [`docs/design/erd_metadata.tsv`](docs/design/erd_metadata.tsv), and checks all 18 foreign keys with their delete rules and the column counts). `docs/design/erd.png` is the draw.io export of `erd.drawio`; [`erd.py`](docs/design/erd.py) generates only the Phase II logical ERD.
- DDL, run as `patrick_admin` in `c_20251sen120_patrick_tkm_db` (tables in `TKM_DATA`, indexes in `TKM_IDX`), in this order:
  1. [`database/ddl/00_drop_all.sql`](database/ddl/00_drop_all.sql) – drop this project's views and tables (re-runnable build)
  2. [`database/ddl/01_create_tables.sql`](database/ddl/01_create_tables.sql) – 14 tables, parents first
  3. [`database/ddl/02_constraints.sql`](database/ddl/02_constraints.sql) – named PK, UNIQUE, CHECK and FK constraints (1 CASCADE, 2 SET NULL, 15 NO ACTION)
  4. [`database/ddl/03_indexes.sql`](database/ddl/03_indexes.sql) – FK, composite and function-based indexes
  5. [`database/ddl/04_views.sql`](database/ddl/04_views.sql) – `vw_vehicle_history` (WITH READ ONLY), `vw_inspections_per_month`, `vw_alerts_summary`
  6. [`database/ddl/05_verify_ddl.sql`](database/ddl/05_verify_ddl.sql) – constraint/index/view listing
- `sh database/ddl/run_all.sh` runs 00–05 and spools the result (password prompted at run time, never stored). Output: [`screenshots/phase4_ddl_output.txt`](screenshots/phase4_ddl_output.txt)

**Part B – Data loading, constraint/cascade tests, view results and execution plans (done)**

Run order (`sh database/run_phase4_part2.sh` runs all of it; the password is prompted at run time or read from the `TKM_PWD` environment variable and is never stored). Every spool starts with the PDB name (`SYS_CONTEXT('USERENV','CON_NAME')`) and `SYSDATE`.

| # | Script | What it does | Spool |
|---|--------|--------------|-------|
| 0 | [`database/setup/06_staging_directory_sys.sql`](database/setup/06_staging_directory_sys.sql) | **SYS-only step**: `DIRECTORY tkm_raw_dir` + `GRANT READ` to `patrick_admin` (raw files are `docker cp`'d to `/opt/oracle/tkm_raw`) | [`phase4_05a_sys_output.txt`](screenshots/phase4_05a_sys_output.txt) |
| 1 | [`database/dml/05_staging_load.sql`](database/dml/05_staging_load.sql) | External tables, then 8 `STG_` tables (all columns VARCHAR2); loaded vs file counts (all EQUAL) | [`phase4_05_output.txt`](screenshots/phase4_05_output.txt) |
| 2 | [`database/dml/06_clean.sql`](database/dml/06_clean.sql) | Cleaning into typed `CLN_` tables; every step logged in `CLEAN_LOG` | [`phase4_06_output.txt`](screenshots/phase4_06_output.txt) |
| 3 | [`database/dml/07_load_tables.sql`](database/dml/07_load_tables.sql) | Parents first, then children (set-based); inspection status and odometer alerts from history | [`phase4_07_output.txt`](screenshots/phase4_07_output.txt) |
| 4 | [`database/tests/08_constraint_tests.sql`](database/tests/08_constraint_tests.sql) | One failing statement per constraint type (PK, UNIQUE, FK, CHECK, NOT NULL) with its ORA error, DEFAULT demo, constraint status list | [`phase4_08_output.txt`](screenshots/phase4_08_output.txt) |
| 5 | [`database/tests/09_cascade_tests.sql`](database/tests/09_cascade_tests.sql) | CASCADE, SET NULL and NO ACTION (ORA-02292) demos, all rolled back | [`phase4_09_output.txt`](screenshots/phase4_09_output.txt) |
| 6 | [`database/tests/10_validation.sql`](database/tests/10_validation.sql) | Staging vs final counts, orphan checks, constraint status, table sizes, EXPLAIN PLAN before/after the composite index | [`phase4_10_output.txt`](screenshots/phase4_10_output.txt) |
| 7 | [`queries/`](queries/) `01_joins`, `02_group_by`, `03_subqueries`, `04_views` | Test queries (joins, GROUP BY/HAVING, subqueries, each view queried) | [`phase4_11_output.txt`](screenshots/phase4_11_output.txt) |

**Cleaning and load counts** (from `CLEAN_LOG`; "changed" = rows affected by the step):

| Step | What | Rows before | Rows after | Changed |
|------|------|------------:|-----------:|--------:|
| A1 | test results: trim, text to NUMBER/DATE, upper-case, blanks to NULL | 4,815 | 4,815 | 4,815 |
| A2 | blank `test_mileage` to NULL | 4,815 | 4,815 | 24 |
| A3 | blank `cylinder_capacity` to NULL | 4,815 | 4,815 | 45 |
| A4 | `HARLEY DAVIDSON` merged into `HARLEY-DAVIDSON` | 4,815 | 4,815 | 3 |
| A5 | model names upper-cased | 4,815 | 4,815 | 19 |
| A6 | rows that had leading/trailing spaces (trimmed) | 4,815 | 4,815 | 0 |
| A7 | duplicate `test_id` after cleaning | 4,815 | 4,815 | 0 |
| B1 | failure items: trim, convert, `D`→`Y`, blank→`N` | 6,956 | 6,956 | 6,956 |
| B2 | blank `dangerous_mark` mapped to `N` | 6,956 | 6,956 | 6,562 |
| B3 | fully identical duplicate item rows removed | 6,956 | 6,939 | 17 |
| B4 | same (test, rfr, location) with different type/mark, kept as valid | 6,939 | 6,939 | 3 |
| C1 | `item_detail` one row per `rfr_id` | 21,069 | 7,505 | 13,564 |
| C2 | `item_group` one row per `test_item_id`, root parent NULL | 4,136 | 1,273 | 2,863 |
| C3–C6 | fuel types / test types / outcomes / locations: trim | 14 / 6 / 7 / 129 | same | 0 |

**Final row counts:** FUEL_TYPE 14, TEST_TYPE 6, TEST_OUTCOME 7, RFR_LOCATION 129, TEST_ITEM 1,273, REJECTION_REASON 7,505, MAKE 61, MODEL 495, VEHICLE 2,162, APP_USER 3 (demo data: one per role), INSPECTION 4,815, FAILURE_ITEM 6,939 (6,956 − 17 duplicates), ODOMETER_ALERT 11, AUDIT_LOG 0 (append-only, filled by the later triggers).

Notes:
- **Alerts = 11.** Same-date tests of one vehicle are compared in raw-file order (the dataset card's rule). Ordering them by `test_id` instead would flag 52, because 43 of those are same-day pairs 1–8 miles apart where `test_id` order is arbitrary (the ids are anonymised); this choice was confirmed with the project owner. Each alert links the flagged inspection (status `FLAGGED`) to the previous valid reading and is `OPEN`.
- Blank mileage rows (24) are kept as `NULL` and skipped when comparing readings.
- `MAKE` (61) is a small reference table by nature; the main tables (INSPECTION, VEHICLE, FAILURE_ITEM, …) are all above 100 rows.
- Execution plan for the history query: without the composite index `TABLE ACCESS FULL` + `SORT ORDER BY` (cost 14); with `idx_inspection_vehicle_id_test_date` in `TKM_IDX` an `INDEX RANGE SCAN` (cost 4), see [`phase4_10_output.txt`](screenshots/phase4_10_output.txt).

## Phase V – PL/SQL development

Answers to the 8 design questions (written with the code): [`plsql/README.md`](plsql/README.md). Nothing in the Phase IV tables was changed; two small supporting tables were added: `TKM_CONFIG` (thresholds) and `TKM_TEST_LOG` (test results), see [`plsql/setup/00_support_objects.sql`](plsql/setup/00_support_objects.sql).

- **Procedures (4 + the Phase IV helper `LOG_STEP` = 5 in the schema):** `record_inspection` (VERIFIED, or FLAGGED + OPEN alert when the reading is lower; OUT inspection id and status), `review_alert` (CLOSED_TYPO archives the bad inspection, CONFIRMED_FRAUD confirms; SAVEPOINT), `vehicle_history_report` (OUT `SYS_REFCURSOR` + risk), and the standalone batch job `rescan_history` with an **IN OUT** running counter.
- **Functions (5):** `is_valid_reading` (validation), `get_last_reading` (lookup), `count_open_alerts` (lookup), `rollback_risk_score` and `avg_miles_per_year` (calculation).
- **Package `truekm_pkg`:** [spec](plsql/packages/04_truekm_pkg_spec.sql) and [body](plsql/packages/05_truekm_pkg_body.sql) group the core logic (3 procedures, 2 functions); `get_config_num`, `last_valid_inspection` and `risk_level_for` are private (body only).
- **Explicit cursor:** `cur_missing_alerts` with `BULK COLLECT ... LIMIT` and `FORALL` in `rescan_history`: 0 new alerts on the current data (the 11 exist), 1 when a drop is inserted (then rolled back).
- **Window functions:** [`plsql/analytics/`](plsql/analytics/): `LAG`, `RANK`/`DENSE_RANK`, running `SUM`/`AVG`, `NTILE`/`PERCENT_RANK`, `LEAD`, each with its business question and the decision it supports.
- **Rules:** thresholds in `TKM_CONFIG`; `%TYPE`/`%ROWTYPE` everywhere; named exceptions and `RAISE_APPLICATION_ERROR` -20001..-20099 in every subprogram; no COMMIT inside the data-changing procedures (the caller commits; the batch job can commit per batch).
- **Tests:** [`tests/`](tests/) (6 scripts, normal / edge / invalid for every subprogram and a part-way-failure transaction test); expected vs actual in [`tests/test_results.md`](tests/test_results.md). After all tests INSPECTION is still 4,815 and ODOMETER_ALERT 11.
- **Evidence:** `screenshots/phase5_*_output.txt` (each starts with the PDB name and SYSDATE); compile proof in `phase5_01_build_output.txt`.

Run order (from the repository root; the password is typed at run time): `sh plsql/run_phase5.sh`, which runs `plsql/run_all.sql` (00 setup, functions 01–03, package spec 04, body 05, procedure 06, compile proof 07), then `tests/01`–`06`, `plsql/analytics/run_analytics.sql` and the markdown export.

## Phase VI – Advanced programming and auditing (part 1: rule, triggers, audit log; part 2: trace, security, report)

Status: **done**. Part 1: rule, HOLIDAYS, function, triggers, audit log, tests. Part 2: SQL Trace/TKPROF, roles and access control, SQL injection, report (see *Phase VI part 2* below). Only Q8 (feedback) of the report is left for the student to write.

**The rule (corrected 12 Dec 2026).** Employees cannot INSERT, UPDATE or DELETE on weekdays (Mon–Fri) or on public holidays. Exact implementation, in `truekm_security_pkg.restriction_reason` ([spec](plsql/triggers/02_truekm_security_pkg_spec.sql), [body](plsql/triggers/03_truekm_security_pkg_body.sql)): for the effective date `d`:

1. `WEEKDAY` (ORA-20101) if `TRUNC(d) - TRUNC(d,'IW') < 5` (Monday–Friday, NLS-independent);
2. otherwise `HOLIDAY` (ORA-20102) if `d` itself is a row in `HOLIDAYS`;
3. otherwise `NULL` = allowed.

Nothing else is denied: a weekend that merely comes *before* a holiday is allowed (Saturday 19 Dec 2026 and today, Saturday 12 Dec 2026, are allowed although 1–2 Jan 2027 are holidays). "Public holidays of the upcoming month" describes what `HOLIDAYS` is seeded with (the next month's holidays, kept up to date), not a block on the month before a holiday. `upcoming_month_start(d) = ADD_MONTHS(TRUNC(d,'MM'),1)` and `vw_upcoming_month_holidays` list the upcoming month's holidays for report Q1; `ADD_MONTHS` makes Dec → Jan (year change) work with no special code. HOLIDAY message: `TrueKm rule: data changes are not allowed on public holidays (Saturday 26-Dec-2026, Boxing Day).`

**Holidays (`HOLIDAYS`, [01_holidays.sql](plsql/triggers/01_holidays.sql)).** Real Rwanda dates, source per row: 25 and 26 Dec 2026 (Christmas, Boxing Day) from the official list <https://www.gov.rw/holidays> (it publishes 2026 only); 1 Jan, 2 Jan (New Year holiday by presidential order) and 1 Feb 2027 (National Heroes' Day) from <https://www.officeholidays.com/countries/rwanda/2027>, a third-party source because gov.rw has no 2027 list yet. **Not seeded (not verified):** Islamic/movable holidays and any substitute day for a weekend holiday. Re-check the 2027 rows against the official list when published. A TEST-only holiday is inserted and rolled back inside the test script, never seeded.

**Audit log.** Phase IV `AUDIT_LOG` is reused. [`00_alter_audit_log.sql`](plsql/triggers/00_alter_audit_log.sql) adds `db_user`, `os_user`, `client_identifier`, `reason`, makes `user_id` nullable (the actor is a database session user, usually without an APP_USER row; it is filled when `APP_USER.username` matches) and allows `CLOCK_ON`/`CLOCK_OFF` operations. `log_attempt` is an `AUTONOMOUS_TRANSACTION` that commits on its own, so a DENIED row survives the rollback of the blocked statement (report Q3). User = `SYS_CONTEXT('USERENV','SESSION_USER')`.

**Triggers** ([`plsql/triggers/`](plsql/triggers/)):

| Trigger | Table | Type | Role |
|---|---|---|---|
| `trg_odometer_alert_restrict`, `trg_vehicle_restrict`, `trg_failure_item_restrict`, `trg_app_user_restrict` | those tables | simple, BEFORE INSERT OR UPDATE OR DELETE, statement level | check once per statement; log ALLOWED, or log DENIED and raise ORA-20101 (weekday) / ORA-20102 (holiday) |
| `trg_inspection_compound` | INSPECTION | **COMPOUND** (before statement, before row, after row, after statement) | decide + deny once per statement; count rows; collect keys; write ONE ALLOWED summary with the keys |

Why compound (report Q2): simple row triggers cannot share state with the statement, so they would re-check and re-log per row (a bulk load = thousands of autonomous commits) and would hit ORA-04091 (mutating table) as soon as they query INSPECTION; the compound trigger collects keys in a collection and logs after the statement. INSPECTION has only the compound trigger (no simple one), so nothing is blocked or logged twice. `truekm_pkg.record_inspection` is blocked through these triggers (tested). The business rules stay in PL/SQL.

**Test clock (report Q7).** `truekm_security_pkg.set_test_clock(date)` / `clear_test_clock` set a session-level override of "today"; they are granted to nobody (owner patrick_admin only) and every call is written to AUDIT_LOG. Phase V tests now need the clock on a safe Saturday: `run_phase5.sh` runs [`tests/phase6_00_clock_for_phase5.sql`](tests/phase6_00_clock_for_phase5.sql) first; the regression `phase6_03` shows all 131 Phase V checks still PASS.

**Tests and evidence** (each spool starts with the PDB name, session user and SYSDATE): [`phase6_01_rule_tests`](tests/phase6_01_rule_tests.sql) (weekday INSERT/UPDATE/DELETE denied, weekend allowed, holiday denied, test-only holiday, audit rows), [`phase6_02_compound_trigger_tests`](tests/phase6_02_compound_trigger_tests.sql), [`phase6_03_phase5_regression`](tests/phase6_03_phase5_regression.sql); outputs `screenshots/phase6_*_output.txt`. Audit queries: [`queries/05_audit_log.sql`](queries/05_audit_log.sql). Data after the tests: INSPECTION 4,815, ODOMETER_ALERT 11 (rolled back); AUDIT_LOG rows are kept as evidence. **The evidence was re-run on 12 Dec 2026 in real `patrick_admin` sessions** (first line of each spool: PDB, session user `PATRICK_ADMIN`, SYSDATE), so AUDIT_LOG shows `PATRICK_ADMIN`, ALLOWED and DENIED. The earlier spools ran as SYS with `CURRENT_SCHEMA` and showed `SYS`; they are replaced. App check: [`innovation/smoke_test_rule.py`](innovation/smoke_test_rule.py) → [`screenshots/phase6_05_app_smoke_output.txt`](screenshots/phase6_05_app_smoke_output.txt): on a simulated Monday the app shows `Business rule (ORA-20101): TrueKm rule: data changes are not allowed on weekdays (Monday 14-Dec-2026). Try again on the weekend.`, the attempt is in AUDIT_LOG as DENIED; on the real Saturday the insert works (rolled back).

**Run order** (repository root, inside the PDB): `@plsql/triggers/run_all.sql` (00 alter AUDIT_LOG, 01 holidays, 02/03 security package, 04 simple triggers, 05 compound trigger, 06 compile proof), then `tests/phase6_01…03`.

**Demo-day steps** (Sat 12 / Sun 13 Dec 2026, real clock, nothing to set): (1) data changes work today because it is a weekend and not a holiday; (2) to *show* the rule on a weekday, in a `patrick_admin` session run `EXEC truekm_security_pkg.set_test_clock(DATE '2026-12-14')` (Monday → INSERT/UPDATE/DELETE denied with ORA-20101) and `DATE '2026-12-26'` (Boxing Day → ORA-20102); `DATE '2026-12-19'` is allowed; (3) `EXEC truekm_security_pkg.clear_test_clock` when done (the clock is per session and ends with it); (4) show `SELECT db_user, operation, result, reason, detail FROM audit_log ORDER BY audit_id DESC` ([`queries/05_audit_log.sql`](queries/05_audit_log.sql)); (5) after the demo, reset the data with [`database/tests/99_reset_demo_data.sql`](database/tests/99_reset_demo_data.sql): it deletes inspections above id 19264, alerts above id 85 (and their failure items) to return to INSPECTION 4,815 / ODOMETER_ALERT 11, and keeps AUDIT_LOG. **Run it on a weekend, or set the test clock to a weekend first** (e.g. `DATE '2026-12-19'`): on a weekday or holiday the triggers deny its DELETEs and it reports `NOT RESET`. The DB password is never stored in the repository: set `TKM_DB_PASSWORD` (app) in the environment at run time.

## Phase VI part 2 – SQL Trace/TKPROF, security, SQL injection and report

| Deliverable | Where |
|---|---|
| **Report (Q1–Q7 answered with evidence, Q8 left as a placeholder for the student)** | [`docs/phase6_report.pdf`](docs/phase6_report.pdf), source [`docs/phase6_report.md`](docs/phase6_report.md), built by [`docs/make_phase6_report.py`](docs/make_phase6_report.py) (Markdown → HTML → headless Chrome) |
| **SQL Trace + TKPROF (Task 5, Q4)** | [`trace/`](trace/): [`tkm_txn1_tkprof.txt`](trace/tkm_txn1_tkprof.txt) (buyer read path), [`tkm_txn2_tkprof.txt`](trace/tkm_txn2_tkprof.txt) (write path, rolled back), [`tkm_parse_contrast_tkprof.txt`](trace/tkm_parse_contrast_tkprof.txt) (literals vs binds), scripts, and [`trace/README.md`](trace/README.md) comparing parse/execute/fetch counts and times with what I would change |
| **Access control (Task 6, Q5)** | [`security/01_roles_users_grants.sql`](security/01_roles_users_grants.sql) (roles `TRUEKM_INSPECTOR_ROLE`, `TRUEKM_BUYER_ROLE`, `TRUEKM_COMPLIANCE_ROLE`, users `TKM_INSPECTOR`, `TKM_BUYER`), [`02_access_tests.sql`](security/02_access_tests.sql) (buyer blocked from DML, the package and the test clock; inspector allowed through the package), [`03_inspector_weekday_denial.sql`](security/03_inspector_weekday_denial.sql) (weekday and holiday denial of `TKM_INSPECTOR`, logged under that name) |
| **SQL injection (Task 6, Q6)** | [`security/04_search_vehicles.sql`](security/04_search_vehicles.sql) (`SEARCH_VEHICLES`: binds + `DBMS_ASSERT` + whitelist), [`05_injection_tests.sql`](security/05_injection_tests.sql) (attacks return no extra rows or an error; the concatenated variant exists only inside an anonymous block, never stored). The Streamlit app uses binds only: [`innovation/db.py:97`](innovation/db.py) |
| **Evidence** (PDB name, session user, SYSDATE on top of each) | [`phase6_trace_01_txn1`](screenshots/phase6_trace_01_txn1.txt), [`02_txn2`](screenshots/phase6_trace_02_txn2.txt), [`03_literals_vs_binds`](screenshots/phase6_trace_03_literals_vs_binds.txt), [`phase6_security_01_setup`](screenshots/phase6_security_01_setup.txt), [`02_access_tests`](screenshots/phase6_security_02_access_tests.txt), [`03_inspector_weekday_denial`](screenshots/phase6_security_03_inspector_weekday_denial.txt), [`phase6_injection_01_tests`](screenshots/phase6_injection_01_tests.txt) |

**Notes.** (1) The two demo accounts' passwords are supplied at run time by environment variables ([`security/run_security.sh`](security/run_security.sh): `TKM_PWD`, `TKM_INSPECTOR_PWD`, `TKM_BUYER_PWD`, sent on stdin) and are not stored anywhere in the repository. (2) The test clock is a session variable granted to nobody, so `TKM_INSPECTOR` cannot use it; the weekday denial of that account was shown by SYS freezing the PDB's `SYSDATE` with the `FIXED_DATE` parameter for a few seconds and resetting it to `NONE` (the two audit rows made then carry the frozen dates 14 and 26 Dec 2026). The restriction package was not changed in part 2. (3) Data after every run: INSPECTION 4,815, ODOMETER_ALERT 11.

## Later sections

| Section | Status |
|---------|--------|
| How to run (scripts in order) | _to be completed_ |
| PL/SQL, triggers and security summary | _to be completed_ |
| Data pipeline, challenges, future work | _to be completed_ |

## References (APA)

Department for Transport. (2024). *Anonymised MOT tests and results* [Data set]. data.gov.uk. https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

GOV.UK. (n.d.). *Check the MOT history of a vehicle*. https://www.gov.uk/check-mot-history

Heflich, A. (2018). *Odometer manipulation in motor vehicles in the EU: European added value assessment* (PE 615.637). European Parliamentary Research Service. https://www.europarl.europa.eu/thinktank/en/document/EPRS_STU(2018)615637

Oracle. (n.d.). CREATE TRIGGER statement. In *Oracle Database PL/SQL language reference, 19c*. https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/CREATE-TRIGGER-statement.html

Pandey, K. (2020, October 30). Used vehicles on Africa's roads: UN report flags environment concerns. *Down To Earth*. https://www.downtoearth.org.in/amp/story/africa/used-vehicles-on-africa-s-roads-un-report-flags-environment-concerns-74024

Rosacker, T., Prabhudesai, K., Desai, H., Vengateshwaran, N., & Valsaraj, V. (2021). *Automated vehicle odometer reading using SAS for AI & computer vision* (Paper 1132-2021). SAS Institute. https://communities.sas.com/kntur85557/attachments/kntur85557/proceedings-2021/26/2/Paper%201132-2021_Automated%20Vehicle%20Odometer%20Reading%20Using%20SAS%20AI%20&%20Computer%20Vision.pdf

Wilson, R. E., Cairns, S., Notley, S., Anable, J., Chatterton, T., & McLeod, F. (2013). Techniques for the inference of mileage rates from MOT data. *Transportation Planning and Technology, 36*(1), 130–143. https://doi.org/10.1080/03081060.2012.745768
