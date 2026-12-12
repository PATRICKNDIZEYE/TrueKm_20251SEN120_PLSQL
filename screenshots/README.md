# Evidence index (screenshots/)

Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
PDB: **`c_20251sen120_patrick_tkm_db`** (every `.txt` spool below starts with `SYS_CONTEXT('USERENV','CON_NAME')`, the session user and `SYSDATE`; the `.png` files show the PDB name in EM Express or in the app header).

Each spool is produced by the run script named in the last column; open the file to see the real SQL*Plus output.

## Phase III – PDB creation

| Evidence file | Proves | Produced by |
|---|---|---|
| [phase3_01_output.txt](phase3_01_output.txt) | PDB created, opened and saved; EM Express port | `database/setup/01_create_pdb.sql` |
| [phase3_02_output.txt](phase3_02_output.txt) | `patrick_admin` created with the DBA role | `02_create_user.sql` |
| [phase3_03_output.txt](phase3_03_output.txt) | tablespaces `tkm_data`, `tkm_idx`, `tkm_temp`, user defaults and quotas | `03_tablespaces.sql` |
| [phase3_04_output.txt](phase3_04_output.txt) | ARCHIVELOG enabled | `04_archive_log.sql` |
| [phase3_05_output.txt](phase3_05_output.txt) | verification: PDB name, users, datafile limits | `05_verify.sql` |
| [phase3_em_home.png](phase3_em_home.png), [phase3_em_tablespaces.png](phase3_em_tablespaces.png), [phase3_em_tablespaces_datafiles.png](phase3_em_tablespaces_datafiles.png) | the PDB, its tablespaces and datafiles in EM Express | EM Express (https://localhost:5520/em) |

## Phase IV – Tables, loading and validation

| Evidence file | Proves | Produced by |
|---|---|---|
| [phase4_ddl_output.txt](phase4_ddl_output.txt) | 14 tables, constraints, indexes and views created | `database/ddl/run_all.sh` |
| [phase4_05a_sys_output.txt](phase4_05a_sys_output.txt), [phase4_05_output.txt](phase4_05_output.txt) | staging load; loaded counts equal file counts | `06_staging_directory_sys.sql`, `dml/05_staging_load.sql` |
| [phase4_06_output.txt](phase4_06_output.txt) | cleaning steps and `CLEAN_LOG` counts | `dml/06_clean.sql` |
| [phase4_07_output.txt](phase4_07_output.txt) | final tables loaded (sample data, 4,815 inspections, 11 alerts) | `dml/07_load_tables.sql` |
| [phase4_08_output.txt](phase4_08_output.txt) | PK, UNIQUE, FK, CHECK, NOT NULL violations rejected | `tests/08_constraint_tests.sql` |
| [phase4_09_output.txt](phase4_09_output.txt) | CASCADE, SET NULL, NO ACTION behaviour | `tests/09_cascade_tests.sql` |
| [phase4_10_output.txt](phase4_10_output.txt) | counts, orphan checks, EXPLAIN PLAN before/after index | `tests/10_validation.sql` |
| [phase4_11_output.txt](phase4_11_output.txt) | joins, GROUP BY, subqueries, views | `queries/01–04` |

## Phase V – PL/SQL

| Evidence file | Proves | Produced by |
|---|---|---|
| [phase5_01_build_output.txt](phase5_01_build_output.txt) | every function, package and procedure compiles (no errors) | `plsql/run_all.sql` |
| [phase5_02_function_tests_output.txt](phase5_02_function_tests_output.txt) | functions: normal, edge and invalid inputs | `tests/01_function_tests.sql` |
| [phase5_03_procedure_tests_output.txt](phase5_03_procedure_tests_output.txt) | procedures, exceptions and FLAGGED alerts | `tests/02_procedure_tests.sql` |
| [phase5_04_package_tests_output.txt](phase5_04_package_tests_output.txt) | package `truekm_pkg` end to end | `tests/03_package_tests.sql` |
| [phase5_05_bulk_tests_output.txt](phase5_05_bulk_tests_output.txt) | cursor with `BULK COLLECT` / `FORALL` | `tests/04_bulk_rescan_tests.sql` |
| [phase5_06_transaction_output.txt](phase5_06_transaction_output.txt) | part-way failure leaves data unchanged | `tests/05_transaction_rollback_test.sql` |
| [phase5_07_analytics_output.txt](phase5_07_analytics_output.txt) | window-function analyses | `plsql/analytics/run_analytics.sql` |
| [phase5_08_final_counts_output.txt](phase5_08_final_counts_output.txt), [phase5_09_export_md_output.txt](phase5_09_export_md_output.txt) | data unchanged after the tests; results exported to `tests/test_results.md` | `tests/06`, `tests/07` |

## Phase VI – Triggers, audit, trace and security

| Evidence file | Proves | Produced by |
|---|---|---|
| [phase6_00_build_output.txt](phase6_00_build_output.txt) | audit-log changes, `HOLIDAYS`, security package and triggers compile | `plsql/triggers/run_all.sql` |
| [phase6_01_rule_tests_output.txt](phase6_01_rule_tests_output.txt) | weekday/holiday INSERT, UPDATE, DELETE denied; weekend allowed; audit rows written | `tests/phase6_01_rule_tests.sql` |
| [phase6_02_compound_trigger_tests_output.txt](phase6_02_compound_trigger_tests_output.txt) | compound trigger: one decision per statement, no mutating-table error | `tests/phase6_02_compound_trigger_tests.sql` |
| [phase6_03_phase5_regression_output.txt](phase6_03_phase5_regression_output.txt) | Phase V tests still pass with the triggers active | `tests/phase6_03_phase5_regression.sql` |
| [phase6_04_audit_queries_output.txt](phase6_04_audit_queries_output.txt) | audit log queries: DENIED and ALLOWED rows with user, date, table, operation | `queries/05_audit_log.sql` |
| [phase6_05_app_smoke_output.txt](phase6_05_app_smoke_output.txt) | the app cannot bypass the trigger (denied on a simulated weekday) | `innovation/smoke_test_rule.py` |
| [phase6_06_reset_demo_data_output.txt](phase6_06_reset_demo_data_output.txt) | demo data reset to the baseline | `database/tests/99_reset_demo_data.sql` |
| [phase6_trace_01_txn1.txt](phase6_trace_01_txn1.txt), [phase6_trace_02_txn2.txt](phase6_trace_02_txn2.txt), [phase6_trace_03_literals_vs_binds.txt](phase6_trace_03_literals_vs_binds.txt) | SQL Trace sessions (TKPROF output is in [`trace/`](../trace/)) | `trace/01–03` |
| [phase6_security_01_setup.txt](phase6_security_01_setup.txt) | roles, users and grants created | `security/01_roles_users_grants.sql` |
| [phase6_security_02_access_tests.txt](phase6_security_02_access_tests.txt) | access control: buyer blocked from tables, audit log and package | `security/02_access_tests.sql` |
| [phase6_security_03_inspector_weekday_denial.txt](phase6_security_03_inspector_weekday_denial.txt) | inspector denied on a weekday and the DENIED row logged | `security/03_inspector_weekday_denial.sql` |
| [phase6_injection_01_tests.txt](phase6_injection_01_tests.txt) | SQL injection attempts fail; bind variables, `DBMS_ASSERT`, whitelist | `security/05_injection_tests.sql` |

## Phase VII – Innovation

The app screenshots are in [`../innovation/screenshots/`](../innovation/screenshots/) (live PDB `c_20251sen120_patrick_tkm_db`; the top bar shows the connection and the change policy): `page0_dashboard.png` (dashboard), `page1_buyer.png` (history, chart, risk), `page2_inspector.png` (record an inspection), `page3_compliance.png` (review an alert), `page4_audit_log.png` (ALLOWED/DENIED attempts from the real `AUDIT_LOG`), `page6_insights.png` (window-function analyses).

## Phases 0–II (documents, no database output)

Research log [`docs/research/research_log.md`](../docs/research/research_log.md), proposal [`docs/proposal/`](../docs/proposal/), business process [`docs/business_process/`](../docs/business_process/), design (normalization, ERD, data dictionary) [`docs/design/`](../docs/design/), pipeline [`docs/pipeline/`](../docs/pipeline/).
