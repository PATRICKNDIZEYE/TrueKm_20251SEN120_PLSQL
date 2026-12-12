-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: return the demo data to the Phase IV/V baseline (INSPECTION 4,815 / ODOMETER_ALERT 11) after live-demo or test inserts.
-- Baseline = the loaded data: INSPECTION ids up to 19264, ODOMETER_ALERT ids up to 85 (checked 2026-12-12). It removes rows ABOVE those ids:
--   alerts first (their FKs to INSPECTION are NO ACTION), then the inspections (FAILURE_ITEM rows go with them: ON DELETE CASCADE).
-- AUDIT_LOG, HOLIDAYS and every other table are left untouched (audit rows are kept as evidence).
-- WARNING: the Phase VI triggers deny these DELETEs on a weekday or a holiday (ORA-20101 / ORA-20102).
--   => Run it on a weekend, or set the test clock to a weekend first:  EXEC truekm_security_pkg.set_test_clock(DATE '2026-12-19')
--   and clear it afterwards:  EXEC truekm_security_pkg.clear_test_clock   (only patrick_admin or SYS can call them).
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db. Re-runnable: when nothing is above the baseline it deletes 0 rows.
SET ECHO ON SERVEROUTPUT ON SQLBLANKLINES ON LINESIZE 200
PROMPT ==== Rule check: effective date and restriction reason (NULL = allowed)
SELECT TO_CHAR(truekm_security_pkg.effective_date,'DY YYYY-MM-DD','NLS_DATE_LANGUAGE=ENGLISH') AS effective_date,
       NVL(truekm_security_pkg.restriction_reason,'NULL (allowed)') AS reason FROM dual;
PROMPT ==== Counts before
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows,
       (SELECT COUNT(*) FROM failure_item) AS failure_item_rows FROM dual;
DECLARE
  c_max_inspection CONSTANT NUMBER := 19264;   -- highest INSPECTION_ID of the loaded baseline
  c_max_alert      CONSTANT NUMBER := 85;      -- highest ALERT_ID of the loaded baseline
  v_alert NUMBER; v_insp NUMBER;
BEGIN
  DELETE FROM odometer_alert
   WHERE alert_id > c_max_alert OR flagged_inspection_id > c_max_inspection
      OR previous_inspection_id > c_max_inspection OR corrected_inspection_id > c_max_inspection;
  v_alert := SQL%ROWCOUNT;
  DELETE FROM inspection WHERE inspection_id > c_max_inspection;   -- failure items cascade
  v_insp := SQL%ROWCOUNT;
  COMMIT;
  DBMS_OUTPUT.PUT_LINE('Deleted ' || v_alert || ' alert(s) and ' || v_insp || ' inspection(s) above the baseline.');
EXCEPTION WHEN OTHERS THEN
  ROLLBACK;
  DBMS_OUTPUT.PUT_LINE('NOT RESET: ' || SQLERRM);
  DBMS_OUTPUT.PUT_LINE('If this is a weekday/holiday: run on a weekend, or EXEC truekm_security_pkg.set_test_clock(DATE ''2026-12-19'') first.');
END;
/
PROMPT ==== Counts after (expected INSPECTION 4815, ODOMETER_ALERT 11)
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows,
       (SELECT COUNT(*) FROM failure_item) AS failure_item_rows FROM dual;
