-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Tests of truekm_pkg.get_last_reading, truekm_pkg.rollback_risk_score and truekm_pkg.vehicle_history_report
-- (normal, edge, invalid). Logged in TKM_TEST_LOG; all test rows are rolled back.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after tests/02_procedure_tests.sql.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 220 SQLBLANKLINES ON

DECLARE
  v_act    VARCHAR2(300);
  v_note   VARCHAR2(300);
  v_n      NUMBER;
  v_exp    NUMBER;
  v_veh    vehicle.vehicle_id%TYPE;        -- vehicle with an OPEN alert
  v_clean  vehicle.vehicle_id%TYPE;        -- vehicle without alerts
  v_new    vehicle.vehicle_id%TYPE;        -- vehicle without inspections
  v_tpl    vehicle%ROWTYPE;
  v_alert  odometer_alert.alert_id%TYPE;
  v_officer app_user.user_id%TYPE;
  v_st     odometer_alert.status%TYPE;
  v_first  inspection%ROWTYPE;
  v_second inspection%ROWTYPE;
  v_cnt    NUMBER;
  v_cur    SYS_REFCURSOR;
  v_score  NUMBER;
  v_level  VARCHAR2(6);
  r_id     inspection.inspection_id%TYPE;   r_date  inspection.test_date%TYPE;
  r_tt     test_type.test_type_name%TYPE;   r_out   test_outcome.outcome_name%TYPE;
  r_rd     inspection.odometer_reading%TYPE; r_prev inspection.odometer_reading%TYPE;
  r_ist    inspection.status%TYPE;          r_alid  odometer_alert.alert_id%TYPE;
  r_alst   odometer_alert.status%TYPE;      r_rs    NUMBER;  r_rl VARCHAR2(6);
  v_rows   NUMBER;
  v_flagged_rows NUMBER;
  v_cap    VARCHAR2(100);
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

  -- fetches a whole report cursor and returns the number of rows and the number of rows that carry an alert
  PROCEDURE drain(p_cur IN OUT SYS_REFCURSOR, p_rows OUT NUMBER, p_alert_rows OUT NUMBER) IS
  BEGIN
    p_rows := 0; p_alert_rows := 0;
    LOOP
      FETCH p_cur INTO r_id, r_date, r_tt, r_out, r_rd, r_prev, r_ist, r_alid, r_alst, r_rs, r_rl;
      EXIT WHEN p_cur%NOTFOUND;
      p_rows := p_rows + 1;
      IF r_alid IS NOT NULL THEN p_alert_rows := p_alert_rows + 1; END IF;
    END LOOP;
    CLOSE p_cur;
  END drain;
BEGIN
  SELECT i.vehicle_id, a.alert_id INTO v_veh, v_alert FROM odometer_alert a JOIN inspection i ON i.inspection_id = a.flagged_inspection_id
   WHERE a.status = 'OPEN' ORDER BY a.alert_id FETCH FIRST 1 ROW ONLY;
  SELECT vehicle_id INTO v_clean FROM vehicle v WHERE NOT EXISTS (SELECT 1 FROM inspection i JOIN odometer_alert a ON a.flagged_inspection_id = i.inspection_id WHERE i.vehicle_id = v.vehicle_id)
   AND EXISTS (SELECT 1 FROM inspection i WHERE i.vehicle_id = v.vehicle_id HAVING COUNT(*) >= 3) ORDER BY vehicle_id FETCH FIRST 1 ROW ONLY;
  SELECT user_id INTO v_officer FROM app_user WHERE role = 'COMPLIANCE_OFFICER';
  SELECT * INTO v_tpl FROM vehicle WHERE ROWNUM = 1;
  INSERT INTO vehicle (model_id, fuel_type_code, colour, cylinder_capacity, first_use_date)
  VALUES (v_tpl.model_id, v_tpl.fuel_type_code, v_tpl.colour, v_tpl.cylinder_capacity, v_tpl.first_use_date) RETURNING vehicle_id INTO v_new;
  SAVEPOINT t_base;
  DBMS_OUTPUT.PUT_LINE('vehicle with alert ' || v_veh || ' (alert ' || v_alert || '), vehicle without alerts ' || v_clean || ', vehicle without inspections ' || v_new);

  ------------------------------------------------------------------ get_last_reading
  SELECT * INTO v_first FROM (SELECT * FROM inspection WHERE vehicle_id = v_clean AND odometer_reading IS NOT NULL ORDER BY test_date, inspection_id) WHERE ROWNUM = 1;
  SELECT * INTO v_second FROM (SELECT * FROM inspection WHERE vehicle_id = v_clean AND odometer_reading IS NOT NULL ORDER BY test_date DESC, inspection_id DESC) WHERE ROWNUM = 1;
  chk('NORMAL', 'get_last_reading', 'latest reading of vehicle ' || v_clean, TO_CHAR(v_second.odometer_reading), TO_CHAR(truekm_pkg.get_last_reading(v_clean)));
  chk('NORMAL', 'get_last_reading', 'as of the date of the first test = the first reading (boundary: date included)', TO_CHAR(v_first.odometer_reading),
      TO_CHAR(truekm_pkg.get_last_reading(v_clean, v_first.test_date)));
  chk('EDGE', 'get_last_reading', 'as of a date before the first test -> NULL', NULL, TO_CHAR(truekm_pkg.get_last_reading(v_clean, v_first.test_date - 1)));
  chk('EDGE', 'get_last_reading', 'vehicle without inspections -> NULL', NULL, TO_CHAR(truekm_pkg.get_last_reading(v_new)));
  -- an ARCHIVED reading is not a valid reading any more
  UPDATE inspection SET status = 'ARCHIVED' WHERE inspection_id = v_second.inspection_id;
  chk('EDGE', 'get_last_reading', 'newest reading ARCHIVED -> the one before it is returned', 'not ' || v_second.odometer_reading,
      CASE WHEN truekm_pkg.get_last_reading(v_clean) <> v_second.odometer_reading OR truekm_pkg.get_last_reading(v_clean) IS NULL THEN 'not ' || v_second.odometer_reading END);
  ROLLBACK TO SAVEPOINT t_base;
  BEGIN v_n := truekm_pkg.get_last_reading(99999999); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'get_last_reading', 'unknown vehicle 99999999', '-20001', v_act, v_note);
  BEGIN v_n := truekm_pkg.get_last_reading(NULL); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'get_last_reading', 'NULL vehicle', '-20001', v_act, v_note);

  ------------------------------------------------------------------ rollback_risk_score (points come from TKM_CONFIG)
  SELECT TO_NUMBER(param_value) INTO v_exp FROM tkm_config WHERE param_name = 'PTS_OPEN_ALERT';
  chk('NORMAL', 'rollback_risk_score', 'vehicle with one OPEN alert = PTS_OPEN_ALERT', TO_CHAR(v_exp), TO_CHAR(truekm_pkg.rollback_risk_score(v_veh)));
  chk('EDGE', 'rollback_risk_score', 'vehicle without alerts = 0', '0', TO_CHAR(truekm_pkg.rollback_risk_score(v_clean)));
  chk('EDGE', 'rollback_risk_score', 'vehicle without inspections = 0', '0', TO_CHAR(truekm_pkg.rollback_risk_score(v_new)));
  truekm_pkg.review_alert(v_alert, 'CONFIRMED_FRAUD', v_officer, NULL, v_st);
  SELECT TO_NUMBER(param_value) INTO v_exp FROM tkm_config WHERE param_name = 'PTS_CONFIRMED_FRAUD';
  chk('NORMAL', 'rollback_risk_score', 'after CONFIRMED_FRAUD = PTS_CONFIRMED_FRAUD', TO_CHAR(v_exp), TO_CHAR(truekm_pkg.rollback_risk_score(v_veh)));
  ROLLBACK TO SAVEPOINT t_base;
  truekm_pkg.review_alert(v_alert, 'CLOSED_TYPO', v_officer, NULL, v_st);
  SELECT TO_NUMBER(param_value) INTO v_exp FROM tkm_config WHERE param_name = 'PTS_CLOSED_TYPO';
  chk('NORMAL', 'rollback_risk_score', 'after CLOSED_TYPO = PTS_CLOSED_TYPO', TO_CHAR(v_exp), TO_CHAR(truekm_pkg.rollback_risk_score(v_veh)));
  ROLLBACK TO SAVEPOINT t_base;
  UPDATE tkm_config SET param_value = '10' WHERE param_name = 'RISK_SCORE_CAP';
  chk('EDGE', 'rollback_risk_score', 'score never exceeds RISK_SCORE_CAP (cap set to 10 for this test)', '10', TO_CHAR(truekm_pkg.rollback_risk_score(v_veh)));
  ROLLBACK TO SAVEPOINT t_base;
  DELETE FROM tkm_config WHERE param_name = 'PTS_OPEN_ALERT';
  BEGIN v_n := truekm_pkg.rollback_risk_score(v_veh); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'rollback_risk_score', 'PTS_OPEN_ALERT missing from TKM_CONFIG', '-20010', v_act, v_note);
  ROLLBACK TO SAVEPOINT t_base;
  BEGIN v_n := truekm_pkg.rollback_risk_score(99999999); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'rollback_risk_score', 'unknown vehicle 99999999', '-20001', v_act, v_note);
  BEGIN v_n := truekm_pkg.rollback_risk_score(NULL); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'rollback_risk_score', 'NULL vehicle', '-20001', v_act, v_note);

  ------------------------------------------------------------------ vehicle_history_report
  SELECT COUNT(*) INTO v_cnt FROM inspection WHERE vehicle_id = v_veh;
  truekm_pkg.vehicle_history_report(v_veh, v_cur, v_score, v_level);
  drain(v_cur, v_rows, v_flagged_rows);
  chk('NORMAL', 'vehicle_history_report', 'vehicle with alert: one row per inspection', TO_CHAR(v_cnt), TO_CHAR(v_rows));
  chk('NORMAL', 'vehicle_history_report', 'vehicle with alert: exactly one row carries the alert', '1', TO_CHAR(v_flagged_rows));
  chk('NORMAL', 'vehicle_history_report', 'vehicle with alert: OPEN alert = 25 points = MEDIUM', '25/MEDIUM', v_score || '/' || v_level);
  chk('NORMAL', 'vehicle_history_report', 'risk columns inside the cursor match the OUT parameters', v_score || '/' || v_level, r_rs || '/' || r_rl);
  -- readable copy of the report for the screenshot
  truekm_pkg.vehicle_history_report(v_veh, v_cur, v_score, v_level);
  DBMS_OUTPUT.PUT_LINE('--- report of vehicle ' || v_veh || ': risk ' || v_score || ' ' || v_level);
  LOOP
    FETCH v_cur INTO r_id, r_date, r_tt, r_out, r_rd, r_prev, r_ist, r_alid, r_alst, r_rs, r_rl;
    EXIT WHEN v_cur%NOTFOUND;
    DBMS_OUTPUT.PUT_LINE(RPAD(r_id, 7) || TO_CHAR(r_date, 'YYYY-MM-DD') || ' ' || RPAD(r_tt, 22) || RPAD(r_out, 8) || LPAD(NVL(TO_CHAR(r_rd), '-'), 8)
                         || LPAD(NVL(TO_CHAR(r_prev), '-'), 8) || ' ' || RPAD(r_ist, 9) || NVL(r_alst, ''));
  END LOOP;
  CLOSE v_cur;
  truekm_pkg.review_alert(v_alert, 'CONFIRMED_FRAUD', v_officer, NULL, v_st);
  truekm_pkg.vehicle_history_report(v_veh, v_cur, v_score, v_level);  drain(v_cur, v_rows, v_flagged_rows);
  chk('NORMAL', 'vehicle_history_report', 'after CONFIRMED_FRAUD: 50 points = HIGH', '50/HIGH', v_score || '/' || v_level);
  ROLLBACK TO SAVEPOINT t_base;
  truekm_pkg.vehicle_history_report(v_clean, v_cur, v_score, v_level);  drain(v_cur, v_rows, v_flagged_rows);
  chk('NORMAL', 'vehicle_history_report', 'vehicle without alerts: 0 points = LOW', '0/LOW', v_score || '/' || v_level);
  truekm_pkg.vehicle_history_report(v_new, v_cur, v_score, v_level);  drain(v_cur, v_rows, v_flagged_rows);
  chk('EDGE', 'vehicle_history_report', 'vehicle without inspections: empty report, LOW', '0 rows/LOW', v_rows || ' rows/' || v_level);
  BEGIN truekm_pkg.vehicle_history_report(99999999, v_cur, v_score, v_level); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'vehicle_history_report', 'unknown vehicle 99999999', '-20001', v_act, v_note);
  BEGIN truekm_pkg.vehicle_history_report(NULL, v_cur, v_score, v_level); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'vehicle_history_report', 'NULL vehicle', '-20001', v_act, v_note);

  DELETE FROM tkm_config WHERE param_name = 'RISK_HIGH_MIN';
  BEGIN truekm_pkg.vehicle_history_report(v_veh, v_cur, v_score, v_level); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'vehicle_history_report', 'RISK_HIGH_MIN missing from TKM_CONFIG', '-20010', v_act, v_note);

  ROLLBACK;
  SELECT COUNT(*) INTO v_n FROM vehicle;
  chk('EDGE', 'vehicle_history_report', 'test data rolled back: VEHICLE 2162, open alerts 11', '2162/11', v_n || '/' || count_open_alerts);
END;
/
