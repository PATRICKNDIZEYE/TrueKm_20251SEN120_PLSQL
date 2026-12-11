-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: After ALL tests: (1) Phase IV row counts must be unchanged (INSPECTION 4,815, ODOMETER_ALERT 11, ...),
-- (2) the full TKM_TEST_LOG as a table (expected vs actual for every subprogram), (3) PASS/FAIL summary per subprogram.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after tests/05_transaction_rollback_test.sql.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 250 PAGESIZE 200 SQLBLANKLINES ON
COLUMN table_name FORMAT A18
COLUMN subprogram FORMAT A24
COLUMN test_group FORMAT A12
COLUMN test_case FORMAT A70 WORD_WRAPPED
COLUMN expected FORMAT A32 WORD_WRAPPED
COLUMN actual FORMAT A44 WORD_WRAPPED

PROMPT === 1. Phase IV counts after all tests ===
DECLARE
  PROCEDURE cmp(p_table VARCHAR2, p_expected NUMBER) IS
    v_n NUMBER;
  BEGIN
    EXECUTE IMMEDIATE 'SELECT COUNT(*) FROM ' || p_table INTO v_n;
    DBMS_OUTPUT.PUT_LINE(RPAD(p_table, 18) || LPAD(v_n, 7) || '   expected ' || LPAD(p_expected, 7) || '   ' || CASE WHEN v_n = p_expected THEN 'OK' ELSE 'DIFFERENT' END);
  END;
BEGIN
  cmp('INSPECTION', 4815);  cmp('ODOMETER_ALERT', 11);  cmp('FAILURE_ITEM', 6939);  cmp('VEHICLE', 2162);
  cmp('REJECTION_REASON', 7505);  cmp('TEST_ITEM', 1273);  cmp('MODEL', 495);  cmp('RFR_LOCATION', 129);
  cmp('MAKE', 61);  cmp('FUEL_TYPE', 14);  cmp('TEST_OUTCOME', 7);  cmp('TEST_TYPE', 6);  cmp('APP_USER', 3);  cmp('AUDIT_LOG', 0);
END;
/
SELECT status, COUNT(*) AS inspections FROM inspection GROUP BY status ORDER BY status;
SELECT status, COUNT(*) AS alerts FROM odometer_alert GROUP BY status ORDER BY status;
SELECT 'temporary test objects left behind' AS check_name, COUNT(*) AS n FROM user_triggers WHERE trigger_name LIKE 'TKM_TMP%';

PROMPT === 2. Summary per subprogram ===
SELECT subprogram, COUNT(*) AS tests, SUM(CASE WHEN result = 'PASS' THEN 1 ELSE 0 END) AS passed,
       SUM(CASE WHEN result = 'FAIL' THEN 1 ELSE 0 END) AS failed,
       SUM(CASE WHEN test_group = 'NORMAL' THEN 1 ELSE 0 END) AS normal_cases,
       SUM(CASE WHEN test_group = 'EDGE' THEN 1 ELSE 0 END) AS edge_cases,
       SUM(CASE WHEN test_group = 'INVALID' THEN 1 ELSE 0 END) AS invalid_cases,
       SUM(CASE WHEN test_group = 'TRANSACTION' THEN 1 ELSE 0 END) AS transaction_cases
FROM   tkm_test_log GROUP BY subprogram ORDER BY subprogram;
SELECT COUNT(*) AS total_tests, SUM(CASE WHEN result = 'PASS' THEN 1 ELSE 0 END) AS passed, SUM(CASE WHEN result = 'FAIL' THEN 1 ELSE 0 END) AS failed FROM tkm_test_log;

PROMPT === 3. Every test: expected vs actual ===
SELECT test_id, subprogram, test_group, test_case, expected, actual, result FROM tkm_test_log ORDER BY test_id;
