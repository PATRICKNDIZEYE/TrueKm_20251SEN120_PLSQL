# TrueKm: full phase-by-phase details

Longer explanations moved out of the root [README](../README.md): identity, problem, data, design, every run step, PL/SQL, triggers, security, challenges and the phase appendices. Paths are relative to this folder.

## 1. Identity

| | |
|---|---|
| **Project** | TrueKm: Vehicle Inspection History and Odometer Fraud Detection System |
| **Student** | Patrick Ndizeye |
| **Student ID** | 20251SEN120 |
| **Group** | C |
| **Course** | INSY 8311 — Database Development with PL/SQL |
| **Instructor** | Eric Maniraguha |
| **PDB name** | `c_20251sen120_patrick_tkm_db` (Oracle XE 21c, admin user `patrick_admin`) |
| **Repository** | https://github.com/PATRICKNDIZEYE/patrick_20251SEN120_trueKm |
| **Keywords** | odometer fraud, inspection history, vehicle verification |

## 2. Problem and objectives

**Problem statement**

Used-car buyers are hurt most: they pay for a car whose real mileage they cannot check. Garages and insurers are hurt too, because repair advice and cover depend on a mileage figure that may be false; insurers are already testing photo-based odometer reading (Rosacker et al., 2021). The fraud is simple. A seller rolls the odometer back between two inspections, and there is no single history for the buyer to check. In the EU, up to 50% of cross-border used cars are estimated to have manipulated odometers, adding about €3,000 per car and costing at least €1.31 billion (Heflich, 2018). A database is the fix because readings are recorded over time for each vehicle, and a trigger can catch a new reading that is lower than the previous one. A lower reading can also be a typing error (Wilson et al., 2013), so TrueKm records an alert for review instead of deleting it.

**Proposed solution**

TrueKm is an Oracle PL/SQL database that stores vehicle inspection and odometer records. Triggers and procedures check every new reading against the vehicle's earlier readings and record an alert when a reading is lower. A buyer enters a vehicle ID in a simple web app and gets a verified history report: past tests, readings over time, alerts and a risk level.

**Objectives**

**Main objective:** Design and build an Oracle PL/SQL system that records vehicle inspection history and detects odometer rollback, so a used-car buyer can see a verified mileage report.

**Specific objectives:**

1. Load a sample of the DVSA anonymised MOT data into normalised (3NF) Oracle tables, and validate it (units, zero and missing readings).
2. Implement a trigger that compares each new odometer reading with the vehicle's previous reading, and blocks or flags a lower one.
3. Write a PL/SQL package with procedures and functions to record an inspection, compute a mileage-consistency risk score and produce a vehicle history report.
4. Keep an audit log of denied or flagged actions (who, what, when) using triggers.
5. Build a simple Streamlit app, connected to the Oracle database, that lets a user enter an inspection and view a history report by calling the PL/SQL code.

## 3. Data source

**Rwanda context and why UK data.** UNEP's 2020 study, as reported by Down To Earth (Pandey, 2020), found Rwanda had no age limit on imported light-duty vehicles, and that 5.6 million of 14 million used light-duty vehicles exported by the EU, Japan and the US in 2015–2018 went to Africa. I found no public Rwandan odometer or inspection dataset, so TrueKm uses UK MOT data, which has the same structure a Rwandan inspection centre would produce.

| Item | Value |
|---|---|
| Dataset | DfT / DVSA *Anonymised MOT tests and results* |
| Link | https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test |
| Licence | UK Open Government Licence (as stated on the dataset page) |
| Size | Full dataset is large (the 2023 results ZIP alone is about 1.2 GB), so TrueKm uses a vehicle-based sample: **4,815 tests, 6,956 failure items, 2,162 vehicles** (`data/raw/`, about 0.57 MB, never edited) |
| Dataset card | [data/dataset_card.md](../data/dataset_card.md) (fields, quality counts, caveats) |

## 4. Business process (Phase I)


**Selected process**
**Vehicle Inspection Recording, Odometer Rollback Detection, and History Verification** — This process models how periodic vehicle inspections and odometer readings are entered by inspectors via the Streamlit interface, validated automatically by Oracle PL/SQL triggers against prior `INSPECTION` records, escalated to compliance officers via `ODOMETER_ALERT` and `AUDIT_LOG` when a lower reading is detected, and retrieved by used-car buyers as a verified history and risk report.

[![TrueKm Business Process Diagram](../docs/business_process/business_process_diagram.png)](../docs/business_process/business_process_diagram.png)

Click the image or the published link for the interactive version.

**Modeling tool**
- **Tool:** diagrams.net (draw.io)

**Deliverables**
- **Published Interactive Diagram:** [View TrueKm Business Process Diagram](https://viewer.diagrams.net/?tags=%7B%7D&lightbox=1&viewer-ui=classic&highlight=0000ff&edit=_blank&layers=1&nav=1&title=Business_Process_Diagram&dark=auto#Uhttps%3A%2F%2Fdrive.google.com%2Fuc%3Fid%3D1d5ttdqz6xLeGmROLhM-MBDTJopRWm9QE%26export%3Ddownload)
- **Diagram PDF:** [docs/business_process/business_process_diagram.pdf](../docs/business_process/business_process_diagram.pdf)
- **One-Page Explanation:** [docs/business_process/business_process_explanation.pdf](../docs/business_process/business_process_explanation.pdf)

## 5. Database design (Phase II and IV)

- **Data dictionary:** [docs/design/data_dictionary.md](../docs/design/data_dictionary.md) (14 tables in 3NF, every column, keys, rules, referential actions, indexes, views).
- **Normalization:** [docs/design/normalization.md](../docs/design/normalization.md) (UNF → 1NF → 2NF → 3NF with real rows and functional dependencies checked by [scripts/check_fds.py](../scripts/check_fds.py)).
- **ERD:** final crow's-foot ERD, editable source [docs/design/erd.drawio](../docs/design/erd.drawio) (generated from the live schema by [scripts/make_erd_drawio.py](../scripts/make_erd_drawio.py)), image [docs/design/erd.png](../docs/design/erd.png).

[![TrueKm final ERD](../docs/design/erd.png)](../docs/design/erd.png)

Main tables: `VEHICLE`, `MAKE`, `MODEL`, `FUEL_TYPE`, `INSPECTION`, `TEST_TYPE`, `TEST_OUTCOME`, `FAILURE_ITEM`, `REJECTION_REASON`, `ODOMETER_ALERT`, `APP_USER`, `AUDIT_LOG` and the lookup tables `TEST_ITEM`, `RFR_LOCATION`. Phase V added `TKM_CONFIG` (thresholds) and `TKM_TEST_LOG` (test results); Phase VI added `HOLIDAYS`.

## 6. How to run (every script, in order)

All commands run from the repository root. Passwords are never stored in the repository: wherever a password is needed, you type it when prompted or put it in an environment variable (`<your_password>` below is a placeholder). The database is Oracle XE 21c in the Docker container `oracle-xe`, started with colima.

**0. Start the environment**

```bash
colima start oracle                  # x86_64 profile (Oracle XE is an Intel image, see Challenges)
docker context use colima-oracle     # the scripts call `docker --context colima-oracle ...`
docker start oracle-xe               # wait until `docker ps` shows (healthy)
```

**Helper used below.** Copy the repository into the container once (the scripts use paths relative to the repo root) and open SQL*Plus from there:

```bash
docker exec -u root oracle-xe sh -c 'rm -rf /tmp/tkm && mkdir -p /tmp/tkm'
docker cp . oracle-xe:/tmp/tkm && docker exec -u root oracle-xe chmod -R a+rX /tmp/tkm
# as SYSDBA (steps 1-4):      docker exec -it -w /tmp/tkm oracle-xe sqlplus / as sysdba
# as patrick_admin (steps 5+): docker exec -it -w /tmp/tkm oracle-xe sqlplus patrick_admin@//localhost:1521/c_20251sen120_patrick_tkm_db
# (re-run the two docker lines above after every `git pull` or edit)
```

**1. Create the PDB** (`database/setup/`, as SYSDBA from the CDB root; `02` and `03` switch to the PDB themselves):

| # | Script | What it does |
|---|---|---|
| 01 | [`01_create_pdb.sql`](../database/setup/01_create_pdb.sql) | create, open and save the PDB; EM Express port 5520 |
| 02 | [`02_create_user.sql`](../database/setup/02_create_user.sql) | create `patrick_admin` (DBA); asks for the password |
| 03 | [`03_tablespaces.sql`](../database/setup/03_tablespaces.sql) | `tkm_data`, `tkm_idx`, `tkm_temp`, user defaults and quotas |
| 04 | [`04_archive_log.sql`](../database/setup/04_archive_log.sql) | show log mode, enable ARCHIVELOG (restarts the CDB; local installation only) |
| 05 | [`05_verify.sql`](../database/setup/05_verify.sql) | verification queries as `patrick_admin` (start with `sqlplus /nolog @database/setup/05_verify.sql`) |

Example: `docker exec -it -w /tmp/tkm oracle-xe sqlplus / as sysdba @database/setup/01_create_pdb.sql`. Evidence: `screenshots/phase3_*`.

**2. Create the tables** (`database/ddl/`, as `patrick_admin` in the PDB; or `sh database/ddl/run_all.sh`, which runs 00–05 and spools the output):
[`00_drop_all.sql`](../database/ddl/00_drop_all.sql) → [`01_create_tables.sql`](../database/ddl/01_create_tables.sql) → [`02_constraints.sql`](../database/ddl/02_constraints.sql) → [`03_indexes.sql`](../database/ddl/03_indexes.sql) → [`04_views.sql`](../database/ddl/04_views.sql) → [`05_verify_ddl.sql`](../database/ddl/05_verify_ddl.sql).

**3. Load the data** (`database/dml/`). First the SYS-only step [`database/setup/06_staging_directory_sys.sql`](../database/setup/06_staging_directory_sys.sql) (creates `DIRECTORY tkm_raw_dir`; the raw files must be in `/opt/oracle/tkm_raw` inside the container), then as `patrick_admin`:
[`05_staging_load.sql`](../database/dml/05_staging_load.sql) (external tables → `STG_` tables) → [`06_clean.sql`](../database/dml/06_clean.sql) (typed `CLN_` tables, every step logged in `CLEAN_LOG`) → [`07_load_tables.sql`](../database/dml/07_load_tables.sql) (parents first, alerts computed from history).

**4. Constraint, cascade and validation tests** (`database/tests/`): [`08_constraint_tests.sql`](../database/tests/08_constraint_tests.sql) → [`09_cascade_tests.sql`](../database/tests/09_cascade_tests.sql) → [`10_validation.sql`](../database/tests/10_validation.sql). Also the query set in [`queries/`](../queries/): `01_joins`, `02_group_by`, `03_subqueries`, `04_views`, `05_audit_log`.

> Shortcut for steps 3 and 4 and `queries/01–04`: `sh database/run_phase4_part2.sh` (copies the raw files into the container, runs the SYS step, `dml/05–07`, `tests/08–10` and the queries, and spools each run to `screenshots/phase4_*_output.txt`; password from the prompt or `TKM_PWD`).

**5. PL/SQL (Phase V)**, as `patrick_admin`; `@plsql/run_all.sql` runs this whole list in order:

| Order | Script | Contents |
|---|---|---|
| 0 | [`plsql/setup/00_support_objects.sql`](../plsql/setup/00_support_objects.sql) | `TKM_CONFIG`, `TKM_TEST_LOG` |
| 1 | [`plsql/functions/`](../plsql/functions/) `01_is_valid_reading`, `02_count_open_alerts`, `03_avg_miles_per_year` | standalone functions |
| 2 | [`plsql/packages/04_truekm_pkg_spec.sql`](../plsql/packages/04_truekm_pkg_spec.sql), [`05_truekm_pkg_body.sql`](../plsql/packages/05_truekm_pkg_body.sql) | package `truekm_pkg` |
| 3 | [`plsql/procedures/06_rescan_history.sql`](../plsql/procedures/06_rescan_history.sql) | explicit cursor, `BULK COLLECT` / `FORALL` |
| 4 | [`plsql/setup/07_compile_proof.sql`](../plsql/setup/07_compile_proof.sql) | compile status proof |
| 5 | [`plsql/analytics/`](../plsql/analytics/) `01_lag` … `05_lead` (all via `run_analytics.sql`) | window functions |

**6. Triggers and audit log (Phase VI)**: `@plsql/triggers/run_all.sql` runs [`00_alter_audit_log`](../plsql/triggers/00_alter_audit_log.sql), [`01_holidays`](../plsql/triggers/01_holidays.sql), [`02`/`03` `truekm_security_pkg`](../plsql/triggers/02_truekm_security_pkg_spec.sql), [`04_trg_simple_restrict`](../plsql/triggers/04_trg_simple_restrict.sql), [`05_trg_inspection_compound`](../plsql/triggers/05_trg_inspection_compound.sql), [`06_compile_proof`](../plsql/triggers/06_compile_proof.sql).

**7. Security** (`security/`, as `patrick_admin`; the two demo-account passwords come from environment variables, never from a file):

```bash
export TKM_PWD='<your_password>' TKM_INSPECTOR_PWD='<inspector_password>' TKM_BUYER_PWD='<buyer_password>'
for f in 01_roles_users_grants 02_access_tests 03_inspector_weekday_denial 04_search_vehicles 05_injection_tests; do
  security/run_security.sh security/$f.sql
done
```

**8. Tests** (`tests/`, as `patrick_admin`; they need steps 5 and 6): [`01_function_tests`](../tests/01_function_tests.sql) → [`02_procedure_tests`](../tests/02_procedure_tests.sql) → [`03_package_tests`](../tests/03_package_tests.sql) → [`04_bulk_rescan_tests`](../tests/04_bulk_rescan_tests.sql) → [`05_transaction_rollback_test`](../tests/05_transaction_rollback_test.sql) → [`06_final_counts_and_results`](../tests/06_final_counts_and_results.sql) → [`07_export_results_md`](../tests/07_export_results_md.sql) (writes [`tests/test_results.md`](../tests/test_results.md)), then the rule tests [`phase6_01_rule_tests`](../tests/phase6_01_rule_tests.sql), [`phase6_02_compound_trigger_tests`](../tests/phase6_02_compound_trigger_tests.sql), [`phase6_03_phase5_regression`](../tests/phase6_03_phase5_regression.sql). The Phase V tests run on a simulated Saturday set by [`phase6_00_clock_for_phase5.sql`](../tests/phase6_00_clock_for_phase5.sql), because the rule would otherwise deny their writes on a weekday. Shortcut for 5 + 8 (Phase V part): `sh plsql/run_phase5.sh`.

**9. SQL Trace / TKPROF** (`trace/`): `TKM_PWD='<your_password>' trace/run_trace.sh patrick_admin trace/01_txn1_buyer_read.sql`, then `02_txn2_write_rollback.sql` and `03_literals_vs_binds.sql`; format the `.trc` files with `tkprof` inside the container as described in [`trace/README.md`](../trace/README.md). Results: [`tkm_txn1_tkprof.txt`](../trace/tkm_txn1_tkprof.txt), [`tkm_txn2_tkprof.txt`](../trace/tkm_txn2_tkprof.txt), [`tkm_parse_contrast_tkprof.txt`](../trace/tkm_parse_contrast_tkprof.txt).

**10. Innovation app** (details in [`innovation/README.md`](../innovation/README.md)):

```bash
cd innovation
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt     # first time only
export TKM_DB_PASSWORD='<your_password>'
.venv/bin/streamlit run app.py                                         # http://localhost:8501
```

**Reset after a demo or test run:** [`database/tests/99_reset_demo_data.sql`](../database/tests/99_reset_demo_data.sql) removes the rows above the loaded baseline (INSPECTION back to 4,815, ODOMETER_ALERT to 11). Run it as `patrick_admin` on a weekend or with the test clock on a weekend, because the triggers deny the DELETEs on weekdays and holidays.

## 7. PL/SQL, triggers and security summary

- **Procedures:** `record_inspection` (saves a test; status VERIFIED, or FLAGGED plus an OPEN alert when the reading is lower than the last valid one), `review_alert` (CLOSED_TYPO archives the bad inspection, CONFIRMED_FRAUD confirms it; uses a SAVEPOINT), `vehicle_history_report` (REF CURSOR for the buyer report), `rescan_history` (batch re-check), plus the Phase IV helper `LOG_STEP`.
- **Functions:** `is_valid_reading`, `get_last_reading`, `count_open_alerts`, `rollback_risk_score` (risk level from the reading history), `avg_miles_per_year`.
- **Package `truekm_pkg`:** [spec](../plsql/packages/04_truekm_pkg_spec.sql) and [body](../plsql/packages/05_truekm_pkg_body.sql) group the core logic; private helpers `get_config_num`, `last_valid_inspection`, `risk_level_for`. The package never commits (the caller does). Design answers: [`plsql/README.md`](../plsql/README.md).
- **Explicit cursor:** `cur_missing_alerts` with `BULK COLLECT ... LIMIT` and `FORALL` in `rescan_history`.
- **Window functions:** [`plsql/analytics/`](../plsql/analytics/): `LAG` (mileage drops), `RANK`/`DENSE_RANK` (alert rate per make), running `SUM`/`AVG`, `NTILE`/`PERCENT_RANK` (annual mileage), `LEAD` (gap to next test).
- **Triggers:** the rule "no INSERT, UPDATE or DELETE on weekdays (Mon–Fri) or on public holidays" is decided by `truekm_security_pkg.restriction_reason`; four simple statement-level triggers (`trg_vehicle_restrict`, `trg_odometer_alert_restrict`, `trg_failure_item_restrict`, `trg_app_user_restrict`) and the **compound trigger `trg_inspection_compound`** (before statement / before row / after row / after statement: decides and denies once per statement, collects the keys and writes one summary row, so there is no ORA-04091 mutating-table error). Denials raise ORA-20101 (weekday) or ORA-20102 (holiday).
- **Audit log:** `AUDIT_LOG` records user, date, table, operation, result (ALLOWED/DENIED) and reason for every attempt, including the denied ones (queries in [`queries/05_audit_log.sql`](../queries/05_audit_log.sql)).
- **Access control:** roles `TRUEKM_INSPECTOR_ROLE`, `TRUEKM_BUYER_ROLE`, `TRUEKM_COMPLIANCE_ROLE` and users `TKM_INSPECTOR`, `TKM_BUYER` ([`security/01_roles_users_grants.sql`](../security/01_roles_users_grants.sql)); the buyer is blocked from every table except the read-only view `vw_vehicle_history` ([`02_access_tests.sql`](../security/02_access_tests.sql)).
- **SQL injection protection:** `SEARCH_VEHICLES` uses bind variables, `DBMS_ASSERT` and a whitelist ([`04_search_vehicles.sql`](../security/04_search_vehicles.sql)); the attacks in [`05_injection_tests.sql`](../security/05_injection_tests.sql) return no extra rows or an error. The app uses bind variables only.
- **Test clock:** `set_test_clock` / `clear_test_clock` (owner only, audited) simulate a weekday or holiday so the rule can be shown on any real day.
- **Report and evidence:** [`docs/phase6_report.pdf`](../docs/phase6_report.pdf), tests in [`tests/test_results.md`](../tests/test_results.md), index of evidence in [`screenshots/README.md`](../screenshots/README.md).

## 8. Innovation

**Option named in the proposal: User interface.** A **Streamlit** app (Streamlit 1.50.0, python-oracledb 4.0.2 in thin mode) connected to the PDB. Buyers check a vehicle (history table, mileage chart with FLAGGED points, risk score), inspectors record inspections through `truekm_pkg.record_inspection`, compliance officers review alerts, and an audit-log page shows ALLOWED/DENIED attempts. The app only shows data and calls PL/SQL; the rules stay in the database, so a change attempted on a weekday is still denied by the Phase VI trigger. The option was not changed. Source, run steps, security notes and all four screenshots: [`innovation/`](../innovation/) ([README](../innovation/README.md)).

![Buyer page of the TrueKm app, connected to c_20251sen120_patrick_tkm_db](../innovation/screenshots/page1_buyer.png)

## 9. Data pipeline

How the data travelled from the DfT source to the buyer's report (eight stages, Phases 0 to VII); editable source and notes in [`docs/pipeline/`](../docs/pipeline/).

![TrueKm data pipeline](../docs/pipeline/data_pipeline.png)

## 10. Challenges and future work

**Challenges (real problems and how they were solved)**

- **No km/miles unit column.** The published MOT layout has no unit, and before 2022 some readings are kilometres. The 2022–2023 files are read as miles, the dataset card says so, and the staging checks count zero and blank readings (24 blank, kept as `NULL`). The unit therefore cannot be validated per row.
- **Same-day ordering decision (11 vs 52 alerts).** Two tests of one vehicle on the same date have no order in the anonymised data. Ordering them by `test_id` flags 52 alerts, 43 of them same-day pairs 1–8 miles apart where the id order is arbitrary; keeping the raw-file order gives 11. I chose raw-file order (11) and documented it (confirmed with the project owner).
- **Emulated Oracle on Apple Silicon.** Oracle XE is an Intel image, so it runs in a colima x86_64 profile on an arm64 Mac. It is slow to start and heavy on memory, EM Express needed its own port (5520), and everything was scripted through `docker --context colima-oracle` so it can be repeated.
- **ERD tooling.** Graphviz and mermaid-cli were not available and drawing by hand drifts from the real schema, so the Phase II ERD is drawn with matplotlib ([`docs/design/erd.py`](../docs/design/erd.py)) and the final ERD is generated from `dba_tab_columns` / `dba_constraints` into draw.io XML ([`scripts/make_erd_drawio.py`](../scripts/make_erd_drawio.py)).
- **Holiday-rule interpretation.** "No changes on weekdays or on public holidays of the upcoming month" was first built as "deny the month before a holiday", which blocked ordinary weekends. It was corrected to the exact rule: deny only on a weekday or on a date that is itself in `HOLIDAYS` (for example Saturday 19 Dec 2026 is allowed, 25 Dec 2026 is denied). `HOLIDAYS` is seeded with the next month's real Rwanda holidays.
- **Cross-session test clock.** To show the rule on a weekend, the date has to be faked, but `ALTER SYSTEM SET fixed_date` is global and `SYSDATE` cannot be set per session. A session-level test clock in `truekm_security_pkg` (owner only, audited) solved it; the Phase V tests set it to a safe Saturday so they pass on any weekday, and the clock is cleared afterwards. The clock is per session, so the app and other sessions always use the real date.

**Future work**

- Add a unit column (km/miles) and convert pre-2022 readings, so the rollback check compares like with like.
- Tolerance setting in `TKM_CONFIG` for small same-day drops (typing errors), instead of one fixed rule.
- Load more years of MOT data and add a scheduled nightly job (`DBMS_SCHEDULER`) that rescans history and e-mails the compliance officer.
- A least-privilege application account for the Streamlit app (the roles already exist) and login for the three user types.
- A Rwanda inspection-centre integration: the same design could take readings from national inspection records, where the fraud problem is real.

## 11. References (APA)

Department for Transport. (2024). *Anonymised MOT tests and results* [Data set]. data.gov.uk. https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

GOV.UK. (n.d.). *Check the MOT history of a vehicle*. https://www.gov.uk/check-mot-history

Heflich, A. (2018). *Odometer manipulation in motor vehicles in the EU: European added value assessment* (PE 615.637). European Parliamentary Research Service. https://www.europarl.europa.eu/thinktank/en/document/EPRS_STU(2018)615637

Oracle. (n.d.). CREATE TRIGGER statement. In *Oracle Database PL/SQL language reference, 19c*. https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/CREATE-TRIGGER-statement.html

Pandey, K. (2020, October 30). Used vehicles on Africa's roads: UN report flags environment concerns. *Down To Earth*. https://www.downtoearth.org.in/amp/story/africa/used-vehicles-on-africa-s-roads-un-report-flags-environment-concerns-74024

Rosacker, T., Prabhudesai, K., Desai, H., Vengateshwaran, N., & Valsaraj, V. (2021). *Automated vehicle odometer reading using SAS for AI & computer vision* (Paper 1132-2021). SAS Institute. https://communities.sas.com/kntur85557/attachments/kntur85557/proceedings-2021/26/2/Paper%201132-2021_Automated%20Vehicle%20Odometer%20Reading%20Using%20SAS%20AI%20&%20Computer%20Vision.pdf

Wilson, R. E., Cairns, S., Notley, S., Anable, J., Chatterton, T., & McLeod, F. (2013). Techniques for the inference of mileage rates from MOT data. *Transportation Planning and Technology, 36*(1), 130–143. https://doi.org/10.1080/03081060.2012.745768

Oracle. (n.d.). *python-oracledb documentation*. https://python-oracledb.readthedocs.io/

Streamlit. (n.d.). *Streamlit documentation*. https://docs.streamlit.io/

## 12. Live demo (weekend)

Before demoing: run `git pull`, and keep Docker (colima) running.

```bash
colima start oracle && docker context use colima-oracle && docker start oracle-xe
cd innovation && export TKM_DB_PASSWORD='<your_password>' && .venv/bin/streamlit run app.py   # http://localhost:8501
```

Demo order (Phase VII, Task 6):

1. Open the GitHub repository and this README.
2. Connect to the PDB and show its name: `SELECT SYS_CONTEXT('USERENV','CON_NAME') FROM dual;` → `C_20251SEN120_PATRICK_TKM_DB`.
3. Run one procedure and one function (for example `truekm_pkg.record_inspection` and `rollback_risk_score` for vehicle 543620007) and show the result in the tables.
4. Trigger a denied action: `EXEC truekm_security_pkg.set_test_clock(DATE '2026-12-14')` (a Monday), try an INSERT → ORA-20101, then show the DENIED row in `AUDIT_LOG`; `EXEC truekm_security_pkg.clear_test_clock`.
5. Demonstrate the innovation live (Buyer → Inspector → Compliance → Audit log).
6. Present the data pipeline and answer questions on any part of the code.

Reset afterwards with [`database/tests/99_reset_demo_data.sql`](../database/tests/99_reset_demo_data.sql) (on a weekend; INSPECTION returns to 4,815 and ODOMETER_ALERT to 11).

## Appendix: phase-by-phase details

### Phase III – Database (PDB) creation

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

![EM Express Database Home for the PDB](../screenshots/phase3_em_home.png)

EM Express Database Home for `c_20251sen120_patrick_tkm_db`, logged in as `patrick_admin`.

![EM Express Tablespace page](../screenshots/phase3_em_tablespaces.png)

EM Express Tablespace page listing SYSAUX, SYSTEM, TEMP, TKM_DATA, TKM_IDX, TKM_TEMP and UNDOTBS1.

![EM Express TKM tablespaces with their datafiles](../screenshots/phase3_em_tablespaces_datafiles.png)

EM Express tablespace tree with the datafiles of TKM_DATA (`tkm_data01.dbf`), TKM_IDX (`tkm_idx01.dbf`) and TKM_TEMP (`tkm_temp01.dbf`).

> **Note:** EM Express 21c shows 'UNLIMITED' in its Max Size column even for the datafiles. The real per-file limits (TKM_DATA 1024 MB, TKM_IDX 500 MB, TKM_TEMP 500 MB, next 10 MB) are shown by dba_data_files/dba_temp_files in screenshots/phase3_05_output.txt.

### Phase IV – Tables, data loading and validation

**Part A – Design and build**

- Final design and justification: [`docs/design/data_dictionary.md`](../docs/design/data_dictionary.md) (Phase IV section: tables, 3NF, keys, column dictionary, referential actions, foreign-key decision table, key updates, indexes, views)
- Final ERD (Phase IV): [`docs/design/erd.drawio`](../docs/design/erd.drawio) (draw.io; open at app.diagrams.net), generated from the live schema by [`scripts/make_erd_drawio.py`](../scripts/make_erd_drawio.py) (queries `dba_tab_columns` / `dba_constraints` / `dba_cons_columns`, saves [`docs/design/erd_metadata.tsv`](../docs/design/erd_metadata.tsv), and checks all 18 foreign keys with their delete rules and the column counts). `docs/design/erd.png` is the draw.io export of `erd.drawio`; [`erd.py`](../docs/design/erd.py) generates only the Phase II logical ERD.
- DDL, run as `patrick_admin` in `c_20251sen120_patrick_tkm_db` (tables in `TKM_DATA`, indexes in `TKM_IDX`), in this order:
  1. [`database/ddl/00_drop_all.sql`](../database/ddl/00_drop_all.sql) – drop this project's views and tables (re-runnable build)
  2. [`database/ddl/01_create_tables.sql`](../database/ddl/01_create_tables.sql) – 14 tables, parents first
  3. [`database/ddl/02_constraints.sql`](../database/ddl/02_constraints.sql) – named PK, UNIQUE, CHECK and FK constraints (1 CASCADE, 2 SET NULL, 15 NO ACTION)
  4. [`database/ddl/03_indexes.sql`](../database/ddl/03_indexes.sql) – FK, composite and function-based indexes
  5. [`database/ddl/04_views.sql`](../database/ddl/04_views.sql) – `vw_vehicle_history` (WITH READ ONLY), `vw_inspections_per_month`, `vw_alerts_summary`
  6. [`database/ddl/05_verify_ddl.sql`](../database/ddl/05_verify_ddl.sql) – constraint/index/view listing
- `sh database/ddl/run_all.sh` runs 00–05 and spools the result (password prompted at run time, never stored). Output: [`screenshots/phase4_ddl_output.txt`](../screenshots/phase4_ddl_output.txt)

**Part B – Data loading, constraint/cascade tests, view results and execution plans **

Run order (`sh database/run_phase4_part2.sh` runs all of it; the password is prompted at run time or read from the `TKM_PWD` environment variable and is never stored). Every spool starts with the PDB name (`SYS_CONTEXT('USERENV','CON_NAME')`) and `SYSDATE`.

| # | Script | What it does | Spool |
|---|--------|--------------|-------|
| 0 | [`database/setup/06_staging_directory_sys.sql`](../database/setup/06_staging_directory_sys.sql) | **SYS-only step**: `DIRECTORY tkm_raw_dir` + `GRANT READ` to `patrick_admin` (raw files are `docker cp`'d to `/opt/oracle/tkm_raw`) | [`phase4_05a_sys_output.txt`](../screenshots/phase4_05a_sys_output.txt) |
| 1 | [`database/dml/05_staging_load.sql`](../database/dml/05_staging_load.sql) | External tables, then 8 `STG_` tables (all columns VARCHAR2); loaded vs file counts (all EQUAL) | [`phase4_05_output.txt`](../screenshots/phase4_05_output.txt) |
| 2 | [`database/dml/06_clean.sql`](../database/dml/06_clean.sql) | Cleaning into typed `CLN_` tables; every step logged in `CLEAN_LOG` | [`phase4_06_output.txt`](../screenshots/phase4_06_output.txt) |
| 3 | [`database/dml/07_load_tables.sql`](../database/dml/07_load_tables.sql) | Parents first, then children (set-based); inspection status and odometer alerts from history | [`phase4_07_output.txt`](../screenshots/phase4_07_output.txt) |
| 4 | [`database/tests/08_constraint_tests.sql`](../database/tests/08_constraint_tests.sql) | One failing statement per constraint type (PK, UNIQUE, FK, CHECK, NOT NULL) with its ORA error, DEFAULT demo, constraint status list | [`phase4_08_output.txt`](../screenshots/phase4_08_output.txt) |
| 5 | [`database/tests/09_cascade_tests.sql`](../database/tests/09_cascade_tests.sql) | CASCADE, SET NULL and NO ACTION (ORA-02292) demos, all rolled back | [`phase4_09_output.txt`](../screenshots/phase4_09_output.txt) |
| 6 | [`database/tests/10_validation.sql`](../database/tests/10_validation.sql) | Staging vs final counts, orphan checks, constraint status, table sizes, EXPLAIN PLAN before/after the composite index | [`phase4_10_output.txt`](../screenshots/phase4_10_output.txt) |
| 7 | [`queries/`](../queries/) `01_joins`, `02_group_by`, `03_subqueries`, `04_views` | Test queries (joins, GROUP BY/HAVING, subqueries, each view queried) | [`phase4_11_output.txt`](../screenshots/phase4_11_output.txt) |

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
- Execution plan for the history query: without the composite index `TABLE ACCESS FULL` + `SORT ORDER BY` (cost 14); with `idx_inspection_vehicle_id_test_date` in `TKM_IDX` an `INDEX RANGE SCAN` (cost 4), see [`phase4_10_output.txt`](../screenshots/phase4_10_output.txt).

### Phase V – PL/SQL development

Answers to the 8 design questions (written with the code): [`plsql/README.md`](../plsql/README.md). Nothing in the Phase IV tables was changed; two small supporting tables were added: `TKM_CONFIG` (thresholds) and `TKM_TEST_LOG` (test results), see [`plsql/setup/00_support_objects.sql`](../plsql/setup/00_support_objects.sql).

- **Procedures (4 + the Phase IV helper `LOG_STEP` = 5 in the schema):** `record_inspection` (VERIFIED, or FLAGGED + OPEN alert when the reading is lower; OUT inspection id and status), `review_alert` (CLOSED_TYPO archives the bad inspection, CONFIRMED_FRAUD confirms; SAVEPOINT), `vehicle_history_report` (OUT `SYS_REFCURSOR` + risk), and the standalone batch job `rescan_history` with an **IN OUT** running counter.
- **Functions (5):** `is_valid_reading` (validation), `get_last_reading` (lookup), `count_open_alerts` (lookup), `rollback_risk_score` and `avg_miles_per_year` (calculation).
- **Package `truekm_pkg`:** [spec](../plsql/packages/04_truekm_pkg_spec.sql) and [body](../plsql/packages/05_truekm_pkg_body.sql) group the core logic (3 procedures, 2 functions); `get_config_num`, `last_valid_inspection` and `risk_level_for` are private (body only).
- **Explicit cursor:** `cur_missing_alerts` with `BULK COLLECT ... LIMIT` and `FORALL` in `rescan_history`: 0 new alerts on the current data (the 11 exist), 1 when a drop is inserted (then rolled back).
- **Window functions:** [`plsql/analytics/`](../plsql/analytics/): `LAG`, `RANK`/`DENSE_RANK`, running `SUM`/`AVG`, `NTILE`/`PERCENT_RANK`, `LEAD`, each with its business question and the decision it supports.
- **Rules:** thresholds in `TKM_CONFIG`; `%TYPE`/`%ROWTYPE` everywhere; named exceptions and `RAISE_APPLICATION_ERROR` -20001..-20099 in every subprogram; no COMMIT inside the data-changing procedures (the caller commits; the batch job can commit per batch).
- **Tests:** [`tests/`](../tests/) (6 scripts, normal / edge / invalid for every subprogram and a part-way-failure transaction test); expected vs actual in [`tests/test_results.md`](../tests/test_results.md). After all tests INSPECTION is still 4,815 and ODOMETER_ALERT 11.
- **Evidence:** `screenshots/phase5_*_output.txt` (each starts with the PDB name and SYSDATE); compile proof in `phase5_01_build_output.txt`.

Run order (from the repository root; the password is typed at run time): `sh plsql/run_phase5.sh`, which runs `plsql/run_all.sql` (00 setup, functions 01–03, package spec 04, body 05, procedure 06, compile proof 07), then `tests/01`–`06`, `plsql/analytics/run_analytics.sql` and the markdown export.

### Phase VI – Advanced programming and auditing (part 1: rule, triggers, audit log; part 2: trace, security, report)


**The rule (corrected 12 Dec 2026).** Employees cannot INSERT, UPDATE or DELETE on weekdays (Mon–Fri) or on public holidays. Exact implementation, in `truekm_security_pkg.restriction_reason` ([spec](../plsql/triggers/02_truekm_security_pkg_spec.sql), [body](../plsql/triggers/03_truekm_security_pkg_body.sql)): for the effective date `d`:

1. `WEEKDAY` (ORA-20101) if `TRUNC(d) - TRUNC(d,'IW') < 5` (Monday–Friday, NLS-independent);
2. otherwise `HOLIDAY` (ORA-20102) if `d` itself is a row in `HOLIDAYS`;
3. otherwise `NULL` = allowed.

Nothing else is denied: a weekend that merely comes *before* a holiday is allowed (Saturday 19 Dec 2026 and today, Saturday 12 Dec 2026, are allowed although 1–2 Jan 2027 are holidays). "Public holidays of the upcoming month" describes what `HOLIDAYS` is seeded with (the next month's holidays, kept up to date), not a block on the month before a holiday. `upcoming_month_start(d) = ADD_MONTHS(TRUNC(d,'MM'),1)` and `vw_upcoming_month_holidays` list the upcoming month's holidays for report Q1; `ADD_MONTHS` makes Dec → Jan (year change) work with no special code. HOLIDAY message: `TrueKm rule: data changes are not allowed on public holidays (Saturday 26-Dec-2026, Boxing Day).`

**Holidays (`HOLIDAYS`, [01_holidays.sql](../plsql/triggers/01_holidays.sql)).** Real Rwanda dates, source per row: 25 and 26 Dec 2026 (Christmas, Boxing Day) from the official list <https://www.gov.rw/holidays> (it publishes 2026 only); 1 Jan, 2 Jan (New Year holiday by presidential order) and 1 Feb 2027 (National Heroes' Day) from <https://www.officeholidays.com/countries/rwanda/2027>, a third-party source because gov.rw has no 2027 list yet. **Not seeded (not verified):** Islamic/movable holidays and any substitute day for a weekend holiday. Re-check the 2027 rows against the official list when published. A TEST-only holiday is inserted and rolled back inside the test script, never seeded.

**Audit log.** Phase IV `AUDIT_LOG` is reused. [`00_alter_audit_log.sql`](../plsql/triggers/00_alter_audit_log.sql) adds `db_user`, `os_user`, `client_identifier`, `reason`, makes `user_id` nullable (the actor is a database session user, usually without an APP_USER row; it is filled when `APP_USER.username` matches) and allows `CLOCK_ON`/`CLOCK_OFF` operations. `log_attempt` is an `AUTONOMOUS_TRANSACTION` that commits on its own, so a DENIED row survives the rollback of the blocked statement (report Q3). User = `SYS_CONTEXT('USERENV','SESSION_USER')`.

**Triggers** ([`plsql/triggers/`](../plsql/triggers/)):

| Trigger | Table | Type | Role |
|---|---|---|---|
| `trg_odometer_alert_restrict`, `trg_vehicle_restrict`, `trg_failure_item_restrict`, `trg_app_user_restrict` | those tables | simple, BEFORE INSERT OR UPDATE OR DELETE, statement level | check once per statement; log ALLOWED, or log DENIED and raise ORA-20101 (weekday) / ORA-20102 (holiday) |
| `trg_inspection_compound` | INSPECTION | **COMPOUND** (before statement, before row, after row, after statement) | decide + deny once per statement; count rows; collect keys; write ONE ALLOWED summary with the keys |

Why compound (report Q2): simple row triggers cannot share state with the statement, so they would re-check and re-log per row (a bulk load = thousands of autonomous commits) and would hit ORA-04091 (mutating table) as soon as they query INSPECTION; the compound trigger collects keys in a collection and logs after the statement. INSPECTION has only the compound trigger (no simple one), so nothing is blocked or logged twice. `truekm_pkg.record_inspection` is blocked through these triggers (tested). The business rules stay in PL/SQL.

**Test clock (report Q7).** `truekm_security_pkg.set_test_clock(date)` / `clear_test_clock` set a session-level override of "today"; they are granted to nobody (owner patrick_admin only) and every call is written to AUDIT_LOG. Phase V tests now need the clock on a safe Saturday: `run_phase5.sh` runs [`tests/phase6_00_clock_for_phase5.sql`](../tests/phase6_00_clock_for_phase5.sql) first; the regression `phase6_03` shows all 131 Phase V checks still PASS.

**Tests and evidence** (each spool starts with the PDB name, session user and SYSDATE): [`phase6_01_rule_tests`](../tests/phase6_01_rule_tests.sql) (weekday INSERT/UPDATE/DELETE denied, weekend allowed, holiday denied, test-only holiday, audit rows), [`phase6_02_compound_trigger_tests`](../tests/phase6_02_compound_trigger_tests.sql), [`phase6_03_phase5_regression`](../tests/phase6_03_phase5_regression.sql); outputs `screenshots/phase6_*_output.txt`. Audit queries: [`queries/05_audit_log.sql`](../queries/05_audit_log.sql). Data after the tests: INSPECTION 4,815, ODOMETER_ALERT 11 (rolled back); AUDIT_LOG rows are kept as evidence. **The evidence was re-run on 12 Dec 2026 in real `patrick_admin` sessions** (first line of each spool: PDB, session user `PATRICK_ADMIN`, SYSDATE), so AUDIT_LOG shows `PATRICK_ADMIN`, ALLOWED and DENIED. The earlier spools ran as SYS with `CURRENT_SCHEMA` and showed `SYS`; they are replaced. App check: [`innovation/smoke_test_rule.py`](../innovation/smoke_test_rule.py) → [`screenshots/phase6_05_app_smoke_output.txt`](../screenshots/phase6_05_app_smoke_output.txt): on a simulated Monday the app shows `Business rule (ORA-20101): TrueKm rule: data changes are not allowed on weekdays (Monday 14-Dec-2026). Try again on the weekend.`, the attempt is in AUDIT_LOG as DENIED; on the real Saturday the insert works (rolled back).

**Run order** (repository root, inside the PDB): `@plsql/triggers/run_all.sql` (00 alter AUDIT_LOG, 01 holidays, 02/03 security package, 04 simple triggers, 05 compound trigger, 06 compile proof), then `tests/phase6_01…03`.

**Demo-day steps** (Sat 12 / Sun 13 Dec 2026, real clock, nothing to set): (1) data changes work today because it is a weekend and not a holiday; (2) to *show* the rule on a weekday, in a `patrick_admin` session run `EXEC truekm_security_pkg.set_test_clock(DATE '2026-12-14')` (Monday → INSERT/UPDATE/DELETE denied with ORA-20101) and `DATE '2026-12-26'` (Boxing Day → ORA-20102); `DATE '2026-12-19'` is allowed; (3) `EXEC truekm_security_pkg.clear_test_clock` when done (the clock is per session and ends with it); (4) show `SELECT db_user, operation, result, reason, detail FROM audit_log ORDER BY audit_id DESC` ([`queries/05_audit_log.sql`](../queries/05_audit_log.sql)); (5) after the demo, reset the data with [`database/tests/99_reset_demo_data.sql`](../database/tests/99_reset_demo_data.sql): it deletes inspections above id 19264, alerts above id 85 (and their failure items) to return to INSPECTION 4,815 / ODOMETER_ALERT 11, and keeps AUDIT_LOG. **Run it on a weekend, or set the test clock to a weekend first** (e.g. `DATE '2026-12-19'`): on a weekday or holiday the triggers deny its DELETEs and it reports `NOT RESET`. The DB password is never stored in the repository: set `TKM_DB_PASSWORD` (app) in the environment at run time.

### Phase VI part 2 – SQL Trace/TKPROF, security, SQL injection and report

| Deliverable | Where |
|---|---|
| **Report (Q1–Q7 answered with evidence, Q8 left as a placeholder for the student)** | [`docs/phase6_report.pdf`](../docs/phase6_report.pdf), source [`docs/phase6_report.md`](../docs/phase6_report.md), built by [`docs/make_phase6_report.py`](../docs/make_phase6_report.py) (Markdown → HTML → headless Chrome) |
| **SQL Trace + TKPROF (Task 5, Q4)** | [`trace/`](../trace/): [`tkm_txn1_tkprof.txt`](../trace/tkm_txn1_tkprof.txt) (buyer read path), [`tkm_txn2_tkprof.txt`](../trace/tkm_txn2_tkprof.txt) (write path, rolled back), [`tkm_parse_contrast_tkprof.txt`](../trace/tkm_parse_contrast_tkprof.txt) (literals vs binds), scripts, and [`trace/README.md`](../trace/README.md) comparing parse/execute/fetch counts and times with what I would change |
| **Access control (Task 6, Q5)** | [`security/01_roles_users_grants.sql`](../security/01_roles_users_grants.sql) (roles `TRUEKM_INSPECTOR_ROLE`, `TRUEKM_BUYER_ROLE`, `TRUEKM_COMPLIANCE_ROLE`, users `TKM_INSPECTOR`, `TKM_BUYER`), [`02_access_tests.sql`](../security/02_access_tests.sql) (buyer blocked from DML, the package and the test clock; inspector allowed through the package), [`03_inspector_weekday_denial.sql`](../security/03_inspector_weekday_denial.sql) (weekday and holiday denial of `TKM_INSPECTOR`, logged under that name) |
| **SQL injection (Task 6, Q6)** | [`security/04_search_vehicles.sql`](../security/04_search_vehicles.sql) (`SEARCH_VEHICLES`: binds + `DBMS_ASSERT` + whitelist), [`05_injection_tests.sql`](../security/05_injection_tests.sql) (attacks return no extra rows or an error; the concatenated variant exists only inside an anonymous block, never stored). The Streamlit app uses binds only: [`innovation/db.py:97`](../innovation/db.py) |
| **Evidence** (PDB name, session user, SYSDATE on top of each) | [`phase6_trace_01_txn1`](../screenshots/phase6_trace_01_txn1.txt), [`02_txn2`](../screenshots/phase6_trace_02_txn2.txt), [`03_literals_vs_binds`](../screenshots/phase6_trace_03_literals_vs_binds.txt), [`phase6_security_01_setup`](../screenshots/phase6_security_01_setup.txt), [`02_access_tests`](../screenshots/phase6_security_02_access_tests.txt), [`03_inspector_weekday_denial`](../screenshots/phase6_security_03_inspector_weekday_denial.txt), [`phase6_injection_01_tests`](../screenshots/phase6_injection_01_tests.txt) |

**Notes.** (1) The two demo accounts' passwords are supplied at run time by environment variables ([`security/run_security.sh`](../security/run_security.sh): `TKM_PWD`, `TKM_INSPECTOR_PWD`, `TKM_BUYER_PWD`, sent on stdin) and are not stored anywhere in the repository. (2) The test clock is a session variable granted to nobody, so `TKM_INSPECTOR` cannot use it; the weekday denial of that account was shown by SYS freezing the PDB's `SYSDATE` with the `FIXED_DATE` parameter for a few seconds and resetting it to `NONE` (the two audit rows made then carry the frozen dates 14 and 26 Dec 2026). The restriction package was not changed in part 2. (3) Data after every run: INSPECTION 4,815, ODOMETER_ALERT 11.
