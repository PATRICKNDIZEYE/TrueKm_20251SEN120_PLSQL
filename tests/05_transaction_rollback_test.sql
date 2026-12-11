-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Transaction proof: a procedure that fails PART-WAY leaves the data unchanged (SAVEPOINT / ROLLBACK).
-- A temporary trigger forces the second statement of each procedure to fail after the first one already succeeded:
--   A. review_alert:      1st UPDATE (alert -> CLOSED_TYPO) succeeds, 2nd UPDATE (inspection -> ARCHIVED) fails.
--   B. record_inspection: INSERT of the FLAGGED inspection succeeds, INSERT of its alert fails.
--   C. caller-side SAVEPOINT: two calls in one transaction, the second fails; the caller rolls back to its own savepoint.
-- Counts and a row checksum are taken before and after; both must be identical. The triggers are dropped at the end.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after tests/04_bulk_rescan_tests.sql.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 220 SQLBLANKLINES ON

-- temporary triggers that make the second step of each procedure fail (dropped below)
CREATE OR REPLACE TRIGGER tkm_tmp_fail_archive BEFORE UPDATE OF status ON inspection FOR EACH ROW
WHEN (NEW.status = 'ARCHIVED')
BEGIN
  RAISE_APPLICATION_ERROR(-20999, 'TEST: forced failure while archiving the inspection');
END;
/
CREATE OR REPLACE TRIGGER tkm_tmp_fail_alert BEFORE INSERT ON odometer_alert FOR EACH ROW
BEGIN
  RAISE_APPLICATION_ERROR(-20998, 'TEST: forced failure while creating the alert');
END;
/

DECLARE
  v_act     VARCHAR2(300);
  v_note    VARCHAR2(300);
  v_before  VARCHAR2(200);
  v_after   VARCHAR2(200);
  v_mid     VARCHAR2(200);
  v_alert   odometer_alert.alert_id%TYPE;
  v_veh     vehicle.vehicle_id%TYPE;
  v_officer app_user.user_id%TYPE;
  v_last    inspection%ROWTYPE;
  v_type    inspection.test_type_code%TYPE;
  v_out     inspection.test_outcome_code%TYPE;
  v_pc      inspection.postcode_area%TYPE;
  v_id      inspection.inspection_id%TYPE;
  v_st      inspection.status%TYPE;
  v_ast     odometer_alert.status%TYPE;
  v_n       NUMBER;
  PROCEDURE chk(p_group VARCHAR2, p_sub VARCHAR2, p_case VARCHAR2, p_expected VARCHAR2, p_actual VARCHAR2, p_note VARCHAR2 DEFAULT NULL) IS
    PRAGMA AUTONOMOUS_TRANSACTION;   -- the log survives the ROLLBACK of the test data
    v_res tkm_test_log.result%TYPE := CASE WHEN p_expected = p_actual OR (p_expected IS NULL AND p_actual IS NULL) THEN 'PASS' ELSE 'FAIL' END;
  BEGIN
    INSERT INTO tkm_test_log (test_group, subprogram, test_case, expected, actual, result)
    VALUES (p_group, p_sub, SUBSTR(p_case, 1, 200), SUBSTR(p_expected, 1, 300),
            SUBSTR(p_actual || CASE WHEN p_note IS NOT NULL THEN ' [' || p_note || ']' END, 1, 300), v_res);
    COMMIT;
    DBMS_OUTPUT.PUT_LINE(RPAD(v_res, 5) || RPAD(p_sub, 24) || RPAD(p_group, 12) || p_case || ' | expected=' || NVL(p_expected, 'NULL') || ' | actual=' || NVL(p_actual, 'NULL'));
  END chk;
  FUNCTION snap RETURN VARCHAR2 IS      -- fingerprint of the data the two procedures touch: counts + a checksum of every row
    v_i NUMBER; v_a NUMBER; v_hi NUMBER; v_ha NUMBER;
  BEGIN
    SELECT COUNT(*), SUM(ORA_HASH(inspection_id || '|' || status || '|' || odometer_reading || '|' || test_date)) INTO v_i, v_hi FROM inspection;
    SELECT COUNT(*), SUM(ORA_HASH(alert_id || '|' || status || '|' || NVL(reviewed_by_user_id, 0) || '|' || TO_CHAR(reviewed_at, 'YYYYMMDDHH24MISS') || '|' || NVL(corrected_inspection_id, 0)))
      INTO v_a, v_ha FROM odometer_alert;
    RETURN 'INSPECTION=' || v_i || ' ALERT=' || v_a || ' checksum=' || v_hi || '/' || v_ha;
  END snap;
BEGIN
  SELECT alert_id INTO v_alert FROM odometer_alert WHERE status = 'OPEN' ORDER BY alert_id FETCH FIRST 1 ROW ONLY;
  SELECT user_id INTO v_officer FROM app_user WHERE role = 'COMPLIANCE_OFFICER';
  SELECT i.vehicle_id INTO v_veh FROM odometer_alert a JOIN inspection i ON i.inspection_id = a.flagged_inspection_id WHERE a.alert_id = v_alert;
  SELECT * INTO v_last FROM (SELECT * FROM inspection WHERE vehicle_id = v_veh AND odometer_reading IS NOT NULL AND status <> 'ARCHIVED'
                             ORDER BY test_date DESC, inspection_id DESC) WHERE ROWNUM = 1;
  SELECT test_type_code, test_outcome_code, postcode_area INTO v_type, v_out, v_pc FROM inspection WHERE ROWNUM = 1;

  ---------------------------------------------------------------- A. review_alert fails part-way
  v_before := snap;
  DBMS_OUTPUT.PUT_LINE('A before: ' || v_before);
  BEGIN
    truekm_pkg.review_alert(v_alert, 'CLOSED_TYPO', v_officer, NULL, v_ast);
    v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 160); END;
  chk('TRANSACTION', 'review_alert', 'A: 2nd statement fails -> procedure re-raises the clear error', '-20999', v_act, v_note);
  v_after := snap;                      -- NO rollback by the test: the procedure's own ROLLBACK TO SAVEPOINT must have undone the 1st UPDATE
  DBMS_OUTPUT.PUT_LINE('A after : ' || v_after);
  chk('TRANSACTION', 'review_alert', 'A: alert and inspection data identical before and after (counts + checksum)', v_before, v_after);
  SELECT status INTO v_ast FROM odometer_alert WHERE alert_id = v_alert;
  chk('TRANSACTION', 'review_alert', 'A: alert is still OPEN (the 1st UPDATE was undone, not left half done)', 'OPEN', v_ast);

  ---------------------------------------------------------------- B. record_inspection fails part-way
  v_before := snap;
  DBMS_OUTPUT.PUT_LINE('B before: ' || v_before);
  BEGIN
    truekm_pkg.record_inspection(v_veh, v_type, v_out, TRUNC(SYSDATE), 4, v_last.odometer_reading - 1, v_pc, NULL, v_id, v_st);
    v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 160); END;
  chk('TRANSACTION', 'record_inspection', 'B: alert INSERT fails after the inspection INSERT -> clear error re-raised', '-20998', v_act, v_note);
  v_after := snap;
  DBMS_OUTPUT.PUT_LINE('B after : ' || v_after);
  chk('TRANSACTION', 'record_inspection', 'B: no orphan FLAGGED inspection; data identical before and after', v_before, v_after);
  chk('TRANSACTION', 'record_inspection', 'B: OUT parameters are NULL after the failure', 'NULL/NULL', NVL(TO_CHAR(v_id), 'NULL') || '/' || NVL(v_st, 'NULL'));

  ---------------------------------------------------------------- C. caller's SAVEPOINT around two calls
  -- remove the alert trigger so the 1st call (a normal higher reading) and a failing 2nd call can be told apart
  EXECUTE IMMEDIATE 'DROP TRIGGER tkm_tmp_fail_alert';
  v_before := snap;
  SAVEPOINT caller_sp;
  truekm_pkg.record_inspection(v_veh, v_type, v_out, TRUNC(SYSDATE), 4, v_last.odometer_reading + 10, v_pc, NULL, v_id, v_st);   -- succeeds
  v_mid := snap;
  BEGIN
    truekm_pkg.record_inspection(v_veh, v_type, v_out, TRUNC(SYSDATE), 4, -7, v_pc, NULL, v_id, v_st);                        -- fails (negative)
    v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 160); END;
  chk('TRANSACTION', 'record_inspection', 'C: 2nd call fails (negative reading)', '-20002', v_act, v_note);
  chk('TRANSACTION', 'record_inspection', 'C: the failed call undid only its own work; the 1st call is still pending', v_mid, snap);
  ROLLBACK TO SAVEPOINT caller_sp;      -- the caller decides to cancel the whole unit
  v_after := snap;
  chk('TRANSACTION', 'record_inspection', 'C: caller ROLLBACK TO SAVEPOINT -> data identical to before the unit', v_before, v_after);
  ROLLBACK;
END;
/
DROP TRIGGER tkm_tmp_fail_archive;
BEGIN
  EXECUTE IMMEDIATE 'DROP TRIGGER tkm_tmp_fail_alert';
EXCEPTION WHEN OTHERS THEN NULL;   -- already dropped inside the test
END;
/
SELECT trigger_name FROM user_triggers WHERE trigger_name LIKE 'TKM_TMP%';
