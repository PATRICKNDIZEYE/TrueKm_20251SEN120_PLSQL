-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Tests of the standalone procedure rescan_history (explicit cursor + BULK COLLECT LIMIT + FORALL):
-- 1. on the real data it finds 0 new alerts (the 11 already exist), 2. a drop inserted behind the procedure's back is
-- found and gets an alert, then ROLLBACK, 3. BULK_LIMIT = 2 with 5 drops = 3 batches, 4. invalid parameter,
-- 5. per-batch COMMIT mode (the only committing mode): the test drop is committed by the job, then deleted by the test.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after tests/03_package_tests.sql.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 220 SQLBLANKLINES ON

DECLARE
  v_act     VARCHAR2(300);
  v_note    VARCHAR2(300);
  v_created NUMBER;
  v_batches NUMBER;
  v_n       NUMBER;
  v_insp0   NUMBER;
  v_alert0  NUMBER;
  v_type    inspection.test_type_code%TYPE;
  v_out     inspection.test_outcome_code%TYPE;
  v_pc      inspection.postcode_area%TYPE;
  v_new_id  inspection.inspection_id%TYPE;
  v_prev_id inspection.inspection_id%TYPE;
  v_last    inspection%ROWTYPE;
  v_a       odometer_alert%ROWTYPE;
  v_st      inspection.status%TYPE;
  TYPE t_veh IS TABLE OF vehicle.vehicle_id%TYPE INDEX BY PLS_INTEGER;
  v_vehs    t_veh;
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

  -- inserts a raw drop (status VERIFIED, bypassing record_inspection and the alert logic): reading = last valid reading - 1
  FUNCTION add_drop(p_vehicle vehicle.vehicle_id%TYPE) RETURN inspection.inspection_id%TYPE IS
    v_row inspection%ROWTYPE;
    v_id  inspection.inspection_id%TYPE;
  BEGIN
    SELECT * INTO v_row FROM (SELECT * FROM inspection WHERE vehicle_id = p_vehicle AND odometer_reading IS NOT NULL AND status <> 'ARCHIVED'
                              ORDER BY test_date DESC, inspection_id DESC) WHERE ROWNUM = 1;
    INSERT INTO inspection (vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, odometer_reading, postcode_area, status)
    VALUES (p_vehicle, v_type, v_out, TRUNC(SYSDATE), 4, v_row.odometer_reading - 1, v_pc, 'VERIFIED') RETURNING inspection_id INTO v_id;
    RETURN v_id;
  END add_drop;
BEGIN
  SELECT test_type_code, test_outcome_code, postcode_area INTO v_type, v_out, v_pc FROM inspection WHERE ROWNUM = 1;
  SELECT COUNT(*) INTO v_insp0 FROM inspection;
  SELECT COUNT(*) INTO v_alert0 FROM odometer_alert;
  -- vehicles with a last reading >= 100 and no alert yet
  SELECT vehicle_id BULK COLLECT INTO v_vehs FROM (SELECT i.vehicle_id FROM inspection i WHERE i.odometer_reading IS NOT NULL AND i.status <> 'ARCHIVED'
     AND NOT EXISTS (SELECT 1 FROM inspection f JOIN odometer_alert a ON a.flagged_inspection_id = f.inspection_id WHERE f.vehicle_id = i.vehicle_id)
     GROUP BY i.vehicle_id HAVING MAX(i.odometer_reading) >= 100 ORDER BY i.vehicle_id) WHERE ROWNUM <= 5;
  SAVEPOINT t_base;

  -- 1. real data
  v_created := 0; rescan_history('N', v_created, v_batches);
  chk('NORMAL', 'rescan_history', 'current data: 11 alerts already exist -> 0 new alerts', '0/0', v_created || '/' || v_batches);
  SELECT COUNT(*) INTO v_n FROM odometer_alert;
  chk('NORMAL', 'rescan_history', 'ODOMETER_ALERT count unchanged after the scan', TO_CHAR(v_alert0), TO_CHAR(v_n));

  -- 2. one drop inserted behind the back of record_inspection, then ROLLBACK
  v_new_id := add_drop(v_vehs(1));
  SELECT inspection_id INTO v_prev_id FROM (SELECT inspection_id FROM inspection WHERE vehicle_id = v_vehs(1) AND inspection_id <> v_new_id
                                            ORDER BY test_date DESC, inspection_id DESC) WHERE ROWNUM = 1;
  v_created := 0; rescan_history('N', v_created, v_batches);
  chk('NORMAL', 'rescan_history', 'inserted drop (no alert) -> exactly 1 new alert in 1 batch', '1/1', v_created || '/' || v_batches);
  SELECT * INTO v_a FROM odometer_alert WHERE flagged_inspection_id = v_new_id;
  SELECT status INTO v_st FROM inspection WHERE inspection_id = v_new_id;
  chk('NORMAL', 'rescan_history', 'new alert is OPEN and links the drop to the previous inspection', 'OPEN/' || v_prev_id, v_a.status || '/' || v_a.previous_inspection_id);
  chk('NORMAL', 'rescan_history', 'the dropped inspection is now FLAGGED', 'FLAGGED', v_st);
  v_created := 0; rescan_history('N', v_created, v_batches);
  chk('EDGE', 'rescan_history', 'running it again finds nothing (idempotent)', '0/0', v_created || '/' || v_batches);
  v_created := 100; rescan_history('N', v_created, v_batches);
  chk('EDGE', 'rescan_history', 'IN OUT counter: caller passes 100, nothing new found -> still 100', '100', TO_CHAR(v_created));
  v_created := NULL; rescan_history('N', v_created, v_batches);
  chk('EDGE', 'rescan_history', 'IN OUT counter: NULL from the caller is treated as 0', '0', TO_CHAR(v_created));
  ROLLBACK TO SAVEPOINT t_base;
  SELECT COUNT(*) INTO v_n FROM odometer_alert;
  chk('NORMAL', 'rescan_history', 'after ROLLBACK the alert count is back to 11', '11', TO_CHAR(v_n));

  -- 3. several batches: BULK_LIMIT 2 (changed inside the transaction), 5 drops -> batches of 2, 2, 1
  UPDATE tkm_config SET param_value = '2' WHERE param_name = 'BULK_LIMIT';
  FOR i IN 1 .. v_vehs.COUNT LOOP v_new_id := add_drop(v_vehs(i)); END LOOP;
  v_created := 10; rescan_history('N', v_created, v_batches);
  chk('EDGE', 'rescan_history', 'BULK_LIMIT=2, 5 drops, IN OUT counter starts at 10 -> 15 in 3 batches', '15/3', v_created || '/' || v_batches);
  ROLLBACK TO SAVEPOINT t_base;

  -- 4. invalid parameters
  v_created := 42;
  BEGIN rescan_history('X', v_created, v_batches); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'rescan_history', 'p_commit_each_batch = X', '-20003', v_act, v_note);
  chk('INVALID', 'rescan_history', 'after the error the IN OUT counter is unchanged', '42', TO_CHAR(v_created));
  BEGIN v_created := 0; rescan_history(NULL, v_created, v_batches); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'rescan_history', 'p_commit_each_batch = NULL', '-20003', v_act, v_note);
  DELETE FROM tkm_config WHERE param_name = 'BULK_LIMIT';
  BEGIN v_created := 0; rescan_history('N', v_created, v_batches); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'rescan_history', 'BULK_LIMIT missing from TKM_CONFIG', '-20010', v_act, v_note);
  ROLLBACK TO SAVEPOINT t_base;
  -- a duplicate alert: an alert row is inserted for a drop but the inspection is still VERIFIED -> the scan skips it (NOT EXISTS) -> 0
  v_new_id := add_drop(v_vehs(1));
  INSERT INTO odometer_alert (flagged_inspection_id, previous_inspection_id, status) VALUES (v_new_id, v_prev_id, 'OPEN');
  v_created := 0; rescan_history('N', v_created, v_batches);
  chk('EDGE', 'rescan_history', 'a drop that already has an alert is not alerted twice', '0/0', v_created || '/' || v_batches);
  ROLLBACK TO SAVEPOINT t_base;
  ROLLBACK;

  -- 5. batch-commit mode: the job commits each batch, so ROLLBACK cannot undo it; the test removes its own rows afterwards
  v_new_id := add_drop(v_vehs(1));
  COMMIT;   -- the raw test drop is committed on purpose; it is deleted again below
  BEGIN
    v_created := 0; rescan_history('Y', v_created, v_batches);
    chk('NORMAL', 'rescan_history', 'p_commit_each_batch=Y: 1 alert created and committed', '1/1', v_created || '/' || v_batches);
    ROLLBACK;
    SELECT COUNT(*) INTO v_n FROM odometer_alert WHERE flagged_inspection_id = v_new_id;
    chk('NORMAL', 'rescan_history', 'after ROLLBACK the committed batch is still there (batch job commits itself)', '1', TO_CHAR(v_n));
  EXCEPTION WHEN OTHERS THEN
    chk('NORMAL', 'rescan_history', 'p_commit_each_batch=Y ran without error', 'no error', SQLCODE, SQLERRM);
  END;
  DELETE FROM odometer_alert WHERE flagged_inspection_id = v_new_id;
  DELETE FROM inspection WHERE inspection_id = v_new_id;
  COMMIT;
  SELECT COUNT(*) INTO v_n FROM inspection;
  chk('NORMAL', 'rescan_history', 'test rows cleaned up: INSPECTION count as before', TO_CHAR(v_insp0), TO_CHAR(v_n));
  SELECT COUNT(*) INTO v_n FROM odometer_alert;
  chk('NORMAL', 'rescan_history', 'test rows cleaned up: ODOMETER_ALERT count as before', TO_CHAR(v_alert0), TO_CHAR(v_n));
END;
/
