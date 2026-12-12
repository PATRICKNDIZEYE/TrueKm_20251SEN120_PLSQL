-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Regression: the Phase V test suite (tests 01-05) still passes with the Phase VI triggers installed, when the test clock is on a
-- simulated Saturday (tests/phase6_00_clock_for_phase5.sql). Without the clock they would be DENIED on a weekday, as the rule intends.
-- Run inside c_20251sen120_patrick_tkm_db as patrick_admin (or SYS with CURRENT_SCHEMA=patrick_admin) from the repository root.
SET ECHO OFF
@tests/phase6_00_clock_for_phase5.sql
@tests/01_function_tests.sql
@tests/02_procedure_tests.sql
@tests/03_package_tests.sql
@tests/04_bulk_rescan_tests.sql
@tests/05_transaction_rollback_test.sql
SET ECHO ON
PROMPT ==== Phase V results in TKM_TEST_LOG (latest run) and final counts
SELECT result, COUNT(*) AS tests FROM tkm_test_log GROUP BY result;
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows FROM dual;
EXEC truekm_security_pkg.clear_test_clock
