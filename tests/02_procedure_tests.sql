-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Tests of truekm_pkg.record_inspection and truekm_pkg.review_alert:
-- normal, edge (equal reading, first-ever inspection, reading 0, MAX) and invalid cases (unknown vehicle, negative reading,
-- bad decision, bad reviewer...). Each case is logged in TKM_TEST_LOG; all test rows are rolled back.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after tests/01_function_tests.sql.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 220 SQLBLANKLINES ON

DECLARE
  v_act    VARCHAR2(300);
  v_note   VARCHAR2(300);
  v_max    NUMBER;
  v_n      NUMBER;
  v_veh    vehicle.vehicle_id%TYPE;       -- an existing vehicle with history and a high last reading
  v_new    vehicle.vehicle_id%TYPE;       -- a vehicle without any inspection
  v_last   inspection%ROWTYPE;
  v_type   inspection.test_type_code%TYPE;
  v_out    inspection.test_outcome_code%TYPE;
  v_pc     inspection.postcode_area%TYPE;
  v_user   app_user.user_id%TYPE;
  v_tpl    vehicle%ROWTYPE;
  v_id     inspection.inspection_id%TYPE;
  v_st     inspection.status%TYPE;
  v_before NUMBER;
  v_after  NUMBER;
  v_alerts NUMBER;
  v_alert  odometer_alert%ROWTYPE;
  v_today  DATE := TRUNC(SYSDATE);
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

  -- calls record_inspection and logs: returned status/error code plus how many INSPECTION rows it added
  PROCEDURE ri(p_group VARCHAR2, p_case VARCHAR2, p_expected VARCHAR2, p_veh NUMBER, p_reading NUMBER, p_date DATE DEFAULT NULL,
               p_type VARCHAR2 DEFAULT NULL, p_outc VARCHAR2 DEFAULT NULL, p_class NUMBER DEFAULT 4, p_pc VARCHAR2 DEFAULT NULL, p_user NUMBER DEFAULT NULL,
               p_keep BOOLEAN DEFAULT FALSE) IS
    v_c0 NUMBER; v_c1 NUMBER; v_a0 NUMBER; v_a1 NUMBER; v_res VARCHAR2(200); v_msg VARCHAR2(200);
  BEGIN
    SELECT COUNT(*) INTO v_c0 FROM inspection;  SELECT COUNT(*) INTO v_a0 FROM odometer_alert;
    BEGIN
      truekm_pkg.record_inspection(p_veh, NVL(p_type, v_type), NVL(p_outc, v_out), NVL(p_date, v_today), p_class, p_reading, NVL(p_pc, v_pc), p_user, v_id, v_st);
      v_res := v_st; v_msg := 'id=' || v_id;
    EXCEPTION WHEN OTHERS THEN v_res := TO_CHAR(SQLCODE); v_msg := SUBSTR(SQLERRM, 1, 150); v_id := NULL; v_st := NULL;
    END;
    SELECT COUNT(*) INTO v_c1 FROM inspection;  SELECT COUNT(*) INTO v_a1 FROM odometer_alert;
    chk(p_group, 'record_inspection', p_case, p_expected, v_res || ' +' || (v_c1 - v_c0) || 'insp +' || (v_a1 - v_a0) || 'alert', v_msg);
    IF NOT p_keep THEN ROLLBACK TO SAVEPOINT t_base; END IF;
  END ri;
BEGIN
  SELECT TO_NUMBER(param_value) INTO v_max FROM tkm_config WHERE param_name = 'MAX_READING';
  -- a vehicle whose last valid reading is high enough to test lower values (and well below MAX)
  SELECT vehicle_id INTO v_veh FROM (SELECT i.vehicle_id FROM inspection i WHERE odometer_reading IS NOT NULL AND status <> 'ARCHIVED'
         GROUP BY i.vehicle_id HAVING MAX(odometer_reading) BETWEEN 1000 AND 200000 ORDER BY i.vehicle_id) WHERE ROWNUM = 1;
  SELECT * INTO v_last FROM (SELECT * FROM inspection WHERE vehicle_id = v_veh AND odometer_reading IS NOT NULL AND status <> 'ARCHIVED'
                             ORDER BY test_date DESC, inspection_id DESC) WHERE ROWNUM = 1;
  SELECT test_type_code, test_outcome_code, postcode_area INTO v_type, v_out, v_pc FROM inspection WHERE ROWNUM = 1;
  SELECT user_id INTO v_user FROM app_user WHERE role = 'INSPECTOR' AND ROWNUM = 1;
  SELECT * INTO v_tpl FROM vehicle WHERE ROWNUM = 1;
  INSERT INTO vehicle (model_id, fuel_type_code, colour, cylinder_capacity, first_use_date)
  VALUES (v_tpl.model_id, v_tpl.fuel_type_code, v_tpl.colour, v_tpl.cylinder_capacity, v_tpl.first_use_date) RETURNING vehicle_id INTO v_new;
  SAVEPOINT t_base;   -- every test case rolls back to here; the helper vehicle itself is rolled back at the very end
  DBMS_OUTPUT.PUT_LINE('vehicle ' || v_veh || ' last valid reading ' || v_last.odometer_reading || ' on ' || TO_CHAR(v_last.test_date, 'YYYY-MM-DD')
                       || ' (inspection ' || v_last.inspection_id || '); helper vehicle without inspections: ' || v_new);

  ------------------------------------------------------------------ record_inspection: normal
  ri('NORMAL', 'higher reading (last + 100) -> VERIFIED, no alert', 'VERIFIED +1insp +0alert', v_veh, v_last.odometer_reading + 100, p_user => v_user);
  ri('NORMAL', 'lower reading (last - 1) -> FLAGGED + OPEN alert', 'FLAGGED +1insp +1alert', v_veh, v_last.odometer_reading - 1, p_user => v_user);
  -- inspect the alert that a flagged recording creates
  ri('NORMAL', 'lower reading again, kept for inspection of the alert', 'FLAGGED +1insp +1alert', v_veh, v_last.odometer_reading - 50, p_keep => TRUE);
  SELECT * INTO v_alert FROM odometer_alert WHERE flagged_inspection_id = v_id;
  chk('NORMAL', 'record_inspection', 'alert links flagged inspection to the previous one, status OPEN',
      v_last.inspection_id || '/OPEN', v_alert.previous_inspection_id || '/' || v_alert.status, 'alert ' || v_alert.alert_id);
  SELECT COUNT(*) INTO v_n FROM inspection WHERE inspection_id = v_id AND status = 'FLAGGED' AND odometer_reading = v_last.odometer_reading - 50;
  chk('NORMAL', 'record_inspection', 'the flagged row holds the reading as entered (no overwrite)', '1', TO_CHAR(v_n));
  SELECT odometer_reading INTO v_n FROM inspection WHERE inspection_id = v_last.inspection_id;
  chk('NORMAL', 'record_inspection', 'the OLD reading was never updated', TO_CHAR(v_last.odometer_reading), TO_CHAR(v_n));
  ROLLBACK TO SAVEPOINT t_base;

  ------------------------------------------------------------------ record_inspection: edge
  ri('EDGE', 'equal reading (== last) -> VERIFIED (boundary: only lower is flagged)', 'VERIFIED +1insp +0alert', v_veh, v_last.odometer_reading);
  ri('EDGE', 'first-ever inspection of a vehicle -> VERIFIED', 'VERIFIED +1insp +0alert', v_new, 5);
  ri('EDGE', 'first-ever inspection with reading 0 -> VERIFIED', 'VERIFIED +1insp +0alert', v_new, 0);
  ri('EDGE', 'reading 0 after a real reading -> FLAGGED', 'FLAGGED +1insp +1alert', v_veh, 0);
  ri('EDGE', 'reading = MAX_READING -> VERIFIED', 'VERIFIED +1insp +0alert', v_veh, v_max);
  ri('EDGE', 'reading = MAX_READING + 1 -> rejected', '-20002 +0insp +0alert', v_veh, v_max + 1);
  ri('EDGE', 'test date = today (boundary of the future-date rule) accepted', 'VERIFIED +1insp +0alert', v_veh, v_last.odometer_reading + 1, v_today);
  ri('EDGE', 'backdated test (before every existing test) with a low reading -> VERIFIED (nothing earlier to compare)', 'VERIFIED +1insp +0alert', v_veh, 1, DATE '1990-01-01');
  -- a correction after a typo is a NEW inspection with the right reading, VERIFIED
  ri('EDGE', 'correction = new inspection with the right reading -> VERIFIED', 'VERIFIED +1insp +0alert', v_veh, v_last.odometer_reading + 10);

  ------------------------------------------------------------------ record_inspection: invalid
  ri('INVALID', 'unknown vehicle 99999999', '-20001 +0insp +0alert', 99999999, 1000);
  ri('INVALID', 'NULL vehicle', '-20003 +0insp +0alert', NULL, 1000);
  ri('INVALID', 'negative reading -5', '-20002 +0insp +0alert', v_veh, -5);
  ri('INVALID', 'NULL reading', '-20002 +0insp +0alert', v_veh, NULL);
  ri('INVALID', 'fractional reading 100.5', '-20002 +0insp +0alert', v_veh, 100.5);
  ri('INVALID', 'future test date (tomorrow)', '-20003 +0insp +0alert', v_veh, 1000, v_today + 1);
  ri('INVALID', 'unknown test type ZZ (ORA-02291)', '-20007 +0insp +0alert', v_veh, 1000, p_type => 'ZZ');
  ri('INVALID', 'unknown outcome ZZZ (ORA-02291)', '-20007 +0insp +0alert', v_veh, 1000, p_outc => 'ZZZ');
  ri('INVALID', 'unknown recording user 999999 (ORA-02291)', '-20007 +0insp +0alert', v_veh, 1000, p_user => 999999);
  ri('INVALID', 'test class 9 breaks CHECK (ORA-02290)', '-20012 +0insp +0alert', v_veh, 1000, p_class => 9);
  ri('INVALID', 'postcode area a1 breaks CHECK (ORA-02290)', '-20012 +0insp +0alert', v_veh, 1000, p_pc => 'a1');
  ri('INVALID', 'postcode area ABC too long for the column (ORA-12899)', '-20009 +0insp +0alert', v_veh, 1000, p_pc => 'ABC');
  ri('INVALID', 'test date before 1960 breaks CHECK (ORA-02290)', '-20012 +0insp +0alert', v_veh, 1000, DATE '1950-01-01');

  ------------------------------------------------------------------ review_alert
  DECLARE
    v_alert_id   odometer_alert.alert_id%TYPE;
    v_flagged    odometer_alert.flagged_inspection_id%TYPE;
    v_prevalert  odometer_alert.previous_inspection_id%TYPE;
    v_status     odometer_alert.status%TYPE;
    v_officer    app_user.user_id%TYPE;
    v_inspector  app_user.user_id%TYPE;
    v_buyer      app_user.user_id%TYPE;
    v_other_veh  inspection.inspection_id%TYPE;
    v_corr       inspection.inspection_id%TYPE;
    v_veh2       vehicle.vehicle_id%TYPE;
    v_row        odometer_alert%ROWTYPE;
    v_insp_st    inspection.status%TYPE;
    v_cnt        NUMBER;
    v_c0         NUMBER;
    v_c1         NUMBER;

    PROCEDURE rv(p_group VARCHAR2, p_case VARCHAR2, p_expected VARCHAR2, p_alert NUMBER, p_decision VARCHAR2, p_user NUMBER, p_corr NUMBER DEFAULT NULL) IS
      v_res VARCHAR2(200); v_msg VARCHAR2(200);
    BEGIN
      BEGIN
        truekm_pkg.review_alert(p_alert, p_decision, p_user, p_corr, v_status);
        v_res := v_status; v_msg := NULL;
      EXCEPTION WHEN OTHERS THEN v_res := TO_CHAR(SQLCODE); v_msg := SUBSTR(SQLERRM, 1, 160);
      END;
      chk(p_group, 'review_alert', p_case, p_expected, v_res, v_msg);
    END rv;
  BEGIN
    SELECT alert_id, flagged_inspection_id, previous_inspection_id INTO v_alert_id, v_flagged, v_prevalert
      FROM odometer_alert WHERE status = 'OPEN' ORDER BY alert_id FETCH FIRST 1 ROW ONLY;
    SELECT user_id INTO v_officer   FROM app_user WHERE role = 'COMPLIANCE_OFFICER';
    SELECT user_id INTO v_inspector FROM app_user WHERE role = 'INSPECTOR';
    SELECT user_id INTO v_buyer     FROM app_user WHERE role = 'BUYER';
    DBMS_OUTPUT.PUT_LINE('reviewing alert ' || v_alert_id || ' (flagged inspection ' || v_flagged || ')');

    -- NORMAL: CLOSED_TYPO
    rv('NORMAL', 'CLOSED_TYPO by compliance officer', 'CLOSED_TYPO', v_alert_id, 'CLOSED_TYPO', v_officer);
    SELECT * INTO v_row FROM odometer_alert WHERE alert_id = v_alert_id;
    chk('NORMAL', 'review_alert', 'CLOSED_TYPO: reviewer and time recorded', v_officer || '/time set', v_row.reviewed_by_user_id || '/' || CASE WHEN v_row.reviewed_at IS NOT NULL THEN 'time set' END);
    SELECT status INTO v_insp_st FROM inspection WHERE inspection_id = v_flagged;
    chk('NORMAL', 'review_alert', 'CLOSED_TYPO: bad inspection is ARCHIVED, not deleted', 'ARCHIVED', v_insp_st);
    rv('EDGE', 'second decision on an alert already decided', '-20005', v_alert_id, 'CONFIRMED_FRAUD', v_officer);
    ROLLBACK TO SAVEPOINT t_base;

    -- NORMAL: CONFIRMED_FRAUD
    rv('NORMAL', 'CONFIRMED_FRAUD by compliance officer', 'CONFIRMED_FRAUD', v_alert_id, 'CONFIRMED_FRAUD', v_officer);
    SELECT * INTO v_row FROM odometer_alert WHERE alert_id = v_alert_id;
    chk('NORMAL', 'review_alert', 'CONFIRMED_FRAUD: status, reviewer and time stored', 'CONFIRMED_FRAUD/' || v_officer || '/time set',
        v_row.status || '/' || v_row.reviewed_by_user_id || '/' || CASE WHEN v_row.reviewed_at IS NOT NULL THEN 'time set' END);
    SELECT status INTO v_insp_st FROM inspection WHERE inspection_id = v_flagged;
    chk('NORMAL', 'review_alert', 'CONFIRMED_FRAUD: the flagged inspection stays FLAGGED (visible warning)', 'FLAGGED', v_insp_st);
    ROLLBACK TO SAVEPOINT t_base;

    -- NORMAL: CLOSED_TYPO with the corrected inspection recorded as a NEW inspection
    SELECT vehicle_id INTO v_veh2 FROM inspection WHERE inspection_id = v_flagged;
    truekm_pkg.record_inspection(v_veh2, v_type, v_out, v_today, 4, v_max - 1, v_pc, v_inspector, v_corr, v_st);
    rv('NORMAL', 'CLOSED_TYPO linked to the corrected (new) inspection', 'CLOSED_TYPO', v_alert_id, 'CLOSED_TYPO', v_officer, v_corr);
    SELECT corrected_inspection_id INTO v_cnt FROM odometer_alert WHERE alert_id = v_alert_id;
    chk('NORMAL', 'review_alert', 'corrected_inspection_id stored', TO_CHAR(v_corr), TO_CHAR(v_cnt));
    ROLLBACK TO SAVEPOINT t_base;

    -- EDGE: the alert still OPEN after a failed attempt, and the flagged inspection untouched
    rv('INVALID', 'CONFIRMED_FRAUD by an INSPECTOR is refused', '-20006', v_alert_id, 'CONFIRMED_FRAUD', v_inspector);
    SELECT status INTO v_status FROM odometer_alert WHERE alert_id = v_alert_id;
    chk('EDGE', 'review_alert', 'after a refused decision the alert is still OPEN', 'OPEN', v_status);

    -- INVALID
    rv('INVALID', 'buyer as reviewer', '-20006', v_alert_id, 'CLOSED_TYPO', v_buyer);
    rv('INVALID', 'unknown reviewer 999999', '-20006', v_alert_id, 'CLOSED_TYPO', 999999);
    UPDATE app_user SET is_active = 'N' WHERE user_id = v_officer;
    rv('INVALID', 'deactivated compliance officer', '-20006', v_alert_id, 'CLOSED_TYPO', v_officer);
    ROLLBACK TO SAVEPOINT t_base;
    rv('INVALID', 'unknown alert 99999999', '-20004', 99999999, 'CLOSED_TYPO', v_officer);
    rv('INVALID', 'NULL alert id', '-20003', NULL, 'CLOSED_TYPO', v_officer);
    rv('INVALID', 'bad decision REOPENED', '-20003', v_alert_id, 'REOPENED', v_officer);
    rv('INVALID', 'decision OPEN (not a decision)', '-20003', v_alert_id, 'OPEN', v_officer);
    rv('INVALID', 'NULL decision', '-20003', v_alert_id, NULL, v_officer);
    rv('INVALID', 'NULL reviewer', '-20003', v_alert_id, 'CLOSED_TYPO', NULL);
    rv('INVALID', 'corrected inspection together with CONFIRMED_FRAUD', '-20003', v_alert_id, 'CONFIRMED_FRAUD', v_officer, v_last.inspection_id);
    SELECT inspection_id INTO v_other_veh FROM inspection WHERE vehicle_id <> v_veh2 AND ROWNUM = 1;
    rv('INVALID', 'corrected inspection of a different vehicle', '-20003', v_alert_id, 'CLOSED_TYPO', v_officer, v_other_veh);
    rv('INVALID', 'corrected inspection that does not exist', '-20003', v_alert_id, 'CLOSED_TYPO', v_officer, 99999999);
    rv('INVALID', 'corrected inspection = the flagged one (CHECK, ORA-02290)', '-20012', v_alert_id, 'CLOSED_TYPO', v_officer, v_flagged);
    SELECT status INTO v_status FROM odometer_alert WHERE alert_id = v_alert_id;
    chk('INVALID', 'review_alert', 'none of the refused decisions changed the alert', 'OPEN', v_status);
    ROLLBACK TO SAVEPOINT t_base;
  END;

  ROLLBACK;   -- also removes the helper vehicle
  SELECT COUNT(*) INTO v_n FROM vehicle;
  chk('EDGE', 'record_inspection', 'helper vehicle rolled back: VEHICLE count 2162', '2162', TO_CHAR(v_n));
END;
/
