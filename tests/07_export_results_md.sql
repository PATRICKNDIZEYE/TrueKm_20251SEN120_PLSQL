-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Writes the rows of TKM_TEST_LOG as markdown table rows (used by plsql/run_phase5.sh to build tests/test_results.md).
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after tests/06_final_counts_and_results.sql.
SET ECHO OFF FEEDBACK OFF HEADING OFF PAGESIZE 0 LINESIZE 1000 TRIMSPOOL ON VERIFY OFF
SPOOL /tmp/tkm_results_rows.md
SELECT '| ' || test_id || ' | ' || subprogram || ' | ' || test_group || ' | ' || REPLACE(test_case, '|', '/') || ' | ' || REPLACE(expected, '|', '/') || ' | '
       || REPLACE(actual, '|', '/') || ' | ' || result || ' |'
FROM   tkm_test_log ORDER BY test_id;
SPOOL OFF
SPOOL /tmp/tkm_results_summary.md
SELECT '| ' || subprogram || ' | ' || COUNT(*) || ' | ' || SUM(CASE WHEN test_group = 'NORMAL' THEN 1 ELSE 0 END) || ' | ' || SUM(CASE WHEN test_group = 'EDGE' THEN 1 ELSE 0 END)
       || ' | ' || SUM(CASE WHEN test_group = 'INVALID' THEN 1 ELSE 0 END) || ' | ' || SUM(CASE WHEN test_group = 'TRANSACTION' THEN 1 ELSE 0 END)
       || ' | ' || SUM(CASE WHEN result = 'PASS' THEN 1 ELSE 0 END) || ' / ' || COUNT(*) || ' |'
FROM   tkm_test_log GROUP BY subprogram ORDER BY subprogram;
SPOOL OFF
SPOOL /tmp/tkm_results_meta.txt
SELECT SYS_CONTEXT('USERENV','CON_NAME') || ' | ' || TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') FROM dual;
SPOOL OFF
