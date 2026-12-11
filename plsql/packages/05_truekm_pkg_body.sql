-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Package TRUEKM_PKG (body). Every subprogram: SAVEPOINT where it changes data, named + predefined
-- exception handling mapped to ORA-20001..20099, %TYPE/%ROWTYPE for every variable. Thresholds come from TKM_CONFIG.
-- Private (not in the spec): get_config_num, last_valid_inspection, risk_level_for.
-- (The bulk re-scan is the standalone procedure rescan_history, procedures/06_rescan_history.sql.)
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db, after 04_truekm_pkg_spec.sql.
SET ECHO ON
SET SQLBLANKLINES ON

CREATE OR REPLACE PACKAGE BODY truekm_pkg AS

  e_parent_missing EXCEPTION;  PRAGMA EXCEPTION_INIT(e_parent_missing, -2291);   -- integrity constraint: parent key not found
  e_rule_violated  EXCEPTION;  PRAGMA EXCEPTION_INIT(e_rule_violated,  -2290);   -- CHECK constraint violated
  e_too_large      EXCEPTION;  PRAGMA EXCEPTION_INIT(e_too_large,      -12899);  -- value too large for column

  ---------------------------------------------------------------------------------------------------------------
  -- PRIVATE: one numeric setting from TKM_CONFIG
  ---------------------------------------------------------------------------------------------------------------
  FUNCTION get_config_num (p_name IN tkm_config.param_name%TYPE) RETURN NUMBER IS
    v_text tkm_config.param_value%TYPE;
  BEGIN
    SELECT param_value INTO v_text FROM tkm_config WHERE param_name = p_name;
    RETURN TO_NUMBER(v_text);
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      RAISE_APPLICATION_ERROR(c_err_config, 'Setting ' || p_name || ' is missing from TKM_CONFIG');
    WHEN VALUE_ERROR THEN
      RAISE_APPLICATION_ERROR(c_err_config, 'Setting ' || p_name || ' in TKM_CONFIG is not a number');
  END get_config_num;

  ---------------------------------------------------------------------------------------------------------------
  -- PRIVATE: the last valid inspection (reading present, not ARCHIVED) of a vehicle on or before a date.
  -- Order = test_date, then inspection_id (same order the Phase IV load used). Empty record when there is none.
  ---------------------------------------------------------------------------------------------------------------
  FUNCTION last_valid_inspection (
    p_vehicle_id IN vehicle.vehicle_id%TYPE,
    p_as_of_date IN inspection.test_date%TYPE
  ) RETURN inspection%ROWTYPE IS
    v_row   inspection%ROWTYPE;
    v_empty inspection%ROWTYPE;
  BEGIN
    SELECT * INTO v_row
    FROM  (SELECT i.* FROM inspection i
           WHERE  i.vehicle_id = p_vehicle_id
           AND    i.odometer_reading IS NOT NULL
           AND    i.status <> c_insp_archived
           AND    (p_as_of_date IS NULL OR i.test_date <= p_as_of_date)
           ORDER  BY i.test_date DESC, i.inspection_id DESC)
    WHERE ROWNUM = 1;
    RETURN v_row;
  EXCEPTION
    WHEN NO_DATA_FOUND THEN RETURN v_empty;
  END last_valid_inspection;

  ---------------------------------------------------------------------------------------------------------------
  -- PRIVATE: score -> LOW / MEDIUM / HIGH using the thresholds in TKM_CONFIG
  ---------------------------------------------------------------------------------------------------------------
  FUNCTION risk_level_for (p_score IN NUMBER) RETURN VARCHAR2 IS
  BEGIN
    IF p_score >= get_config_num('RISK_HIGH_MIN') THEN RETURN c_risk_high;
    ELSIF p_score >= get_config_num('RISK_MEDIUM_MIN') THEN RETURN c_risk_medium;
    END IF;
    RETURN c_risk_low;
  END risk_level_for;

  ---------------------------------------------------------------------------------------------------------------
  -- PUBLIC FUNCTION get_last_reading (lookup)
  ---------------------------------------------------------------------------------------------------------------
  FUNCTION get_last_reading (
    p_vehicle_id IN vehicle.vehicle_id%TYPE,
    p_as_of_date IN inspection.test_date%TYPE DEFAULT NULL
  ) RETURN inspection.odometer_reading%TYPE IS
    v_vehicle_id vehicle.vehicle_id%TYPE;
    v_last       inspection%ROWTYPE;
    v_msg        VARCHAR2(200);
  BEGIN
    BEGIN
      SELECT vehicle_id INTO v_vehicle_id FROM vehicle WHERE vehicle_id = p_vehicle_id;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        v_msg := 'Vehicle ' || p_vehicle_id || ' does not exist';
        RAISE e_unknown_vehicle;
    END;
    v_last := last_valid_inspection(p_vehicle_id, p_as_of_date);
    RETURN v_last.odometer_reading;
  EXCEPTION
    WHEN e_unknown_vehicle THEN
      RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'get_last_reading: ' || v_msg);
    WHEN NO_DATA_FOUND THEN
      RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'get_last_reading: no data found');
    WHEN VALUE_ERROR THEN
      RAISE_APPLICATION_ERROR(c_err_value, 'get_last_reading: bad value for vehicle id or date');
    WHEN OTHERS THEN
      IF SQLCODE BETWEEN -20999 AND -20000 THEN RAISE; END IF;
      RAISE_APPLICATION_ERROR(c_err_unexpected, 'get_last_reading failed: ' || SQLERRM);
  END get_last_reading;

  ---------------------------------------------------------------------------------------------------------------
  -- PUBLIC FUNCTION rollback_risk_score (calculation)
  ---------------------------------------------------------------------------------------------------------------
  FUNCTION rollback_risk_score (
    p_vehicle_id IN vehicle.vehicle_id%TYPE
  ) RETURN NUMBER IS
    v_vehicle_id vehicle.vehicle_id%TYPE;
    v_pts_fraud  NUMBER;
    v_pts_open   NUMBER;
    v_pts_typo   NUMBER;
    v_cap        NUMBER;
    v_points     NUMBER;
    v_msg        VARCHAR2(200);
  BEGIN
    BEGIN
      SELECT vehicle_id INTO v_vehicle_id FROM vehicle WHERE vehicle_id = p_vehicle_id;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        v_msg := 'Vehicle ' || p_vehicle_id || ' does not exist';
        RAISE e_unknown_vehicle;
    END;
    v_pts_fraud := get_config_num('PTS_CONFIRMED_FRAUD');
    v_pts_open  := get_config_num('PTS_OPEN_ALERT');
    v_pts_typo  := get_config_num('PTS_CLOSED_TYPO');
    v_cap       := get_config_num('RISK_SCORE_CAP');

    SELECT NVL(SUM(CASE a.status WHEN c_confirmed_fraud THEN v_pts_fraud
                                 WHEN c_alert_open      THEN v_pts_open
                                 WHEN c_closed_typo     THEN v_pts_typo END), 0)
    INTO   v_points
    FROM   odometer_alert a
    JOIN   inspection i ON i.inspection_id = a.flagged_inspection_id
    WHERE  i.vehicle_id = p_vehicle_id;
    RETURN LEAST(v_points, v_cap);
  EXCEPTION
    WHEN e_unknown_vehicle THEN
      RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'rollback_risk_score: ' || v_msg);
    WHEN NO_DATA_FOUND THEN
      RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'rollback_risk_score: no data found');
    WHEN VALUE_ERROR THEN
      RAISE_APPLICATION_ERROR(c_err_value, 'rollback_risk_score: bad value for vehicle id');
    WHEN OTHERS THEN
      IF SQLCODE BETWEEN -20999 AND -20000 THEN RAISE; END IF;
      RAISE_APPLICATION_ERROR(c_err_unexpected, 'rollback_risk_score failed: ' || SQLERRM);
  END rollback_risk_score;

  ---------------------------------------------------------------------------------------------------------------
  -- PUBLIC PROCEDURE record_inspection
  ---------------------------------------------------------------------------------------------------------------
  PROCEDURE record_inspection (
    p_vehicle_id          IN  inspection.vehicle_id%TYPE,
    p_test_type_code      IN  inspection.test_type_code%TYPE,
    p_test_outcome_code   IN  inspection.test_outcome_code%TYPE,
    p_test_date           IN  inspection.test_date%TYPE,
    p_test_class_id       IN  inspection.test_class_id%TYPE,
    p_odometer_reading    IN  inspection.odometer_reading%TYPE,
    p_postcode_area       IN  inspection.postcode_area%TYPE,
    p_recorded_by_user_id IN  inspection.recorded_by_user_id%TYPE,
    p_inspection_id       OUT inspection.inspection_id%TYPE,
    p_status              OUT inspection.status%TYPE
  ) IS
    v_vehicle_id vehicle.vehicle_id%TYPE;
    v_test_date  inspection.test_date%TYPE;
    v_prev       inspection%ROWTYPE;
    v_msg        VARCHAR2(300);
  BEGIN
    SAVEPOINT sp_record_inspection;
    p_inspection_id := NULL;
    p_status        := NULL;

    -- 1. validate the input
    IF p_vehicle_id IS NULL OR p_test_type_code IS NULL OR p_test_outcome_code IS NULL OR p_test_date IS NULL
       OR p_test_class_id IS NULL OR p_postcode_area IS NULL THEN
      v_msg := 'vehicle, test type, outcome, date, class and postcode area are all required';
      RAISE e_invalid_input;
    END IF;
    v_test_date := TRUNC(p_test_date);
    IF v_test_date > TRUNC(SYSDATE) THEN
      v_msg := 'test date ' || TO_CHAR(v_test_date, 'YYYY-MM-DD') || ' is in the future';
      RAISE e_invalid_input;
    END IF;
    IF is_valid_reading(p_odometer_reading) = 'N' THEN
      v_msg := 'odometer reading ' || NVL(TO_CHAR(p_odometer_reading), 'NULL') || ' is not a whole number from '
               || get_config_num('MIN_READING') || ' to ' || get_config_num('MAX_READING');
      RAISE e_invalid_reading;
    END IF;
    SELECT vehicle_id INTO v_vehicle_id FROM vehicle WHERE vehicle_id = p_vehicle_id;   -- NO_DATA_FOUND = unknown vehicle

    -- 2. last valid reading, then 3. insert as VERIFIED, or FLAGGED + OPEN alert when lower (equal is fine)
    v_prev := last_valid_inspection(p_vehicle_id, v_test_date);
    IF v_prev.inspection_id IS NOT NULL AND p_odometer_reading < v_prev.odometer_reading THEN
      p_status := c_insp_flagged;
    ELSE
      p_status := c_insp_verified;
    END IF;

    INSERT INTO inspection (vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id,
                            odometer_reading, postcode_area, status, recorded_by_user_id)
    VALUES (p_vehicle_id, p_test_type_code, p_test_outcome_code, v_test_date, p_test_class_id,
            p_odometer_reading, p_postcode_area, p_status, p_recorded_by_user_id)
    RETURNING inspection_id INTO p_inspection_id;

    IF p_status = c_insp_flagged THEN
      INSERT INTO odometer_alert (flagged_inspection_id, previous_inspection_id, status)
      VALUES (p_inspection_id, v_prev.inspection_id, c_alert_open);
    END IF;
    -- no COMMIT: the caller decides (design answer 5)
  EXCEPTION
    WHEN e_invalid_input THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_invalid_input, 'record_inspection: ' || v_msg);
    WHEN e_invalid_reading THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_invalid_reading, 'record_inspection: ' || v_msg);
    WHEN NO_DATA_FOUND THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'record_inspection: vehicle ' || p_vehicle_id || ' does not exist');
    WHEN DUP_VAL_ON_INDEX THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_duplicate, 'record_inspection: this inspection or its alert already exists');
    WHEN VALUE_ERROR THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_value, 'record_inspection: a value has the wrong type or is too long');
    WHEN e_too_large THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_value, 'record_inspection: a value is too long for its column (postcode area is 1-2 letters)');
    WHEN e_parent_missing THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_parent_missing,
        'record_inspection: test type ' || p_test_type_code || ', outcome ' || p_test_outcome_code
        || ' or recording user ' || NVL(TO_CHAR(p_recorded_by_user_id), 'NULL') || ' does not exist');
    WHEN e_rule_violated THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_rule_violated,
        'record_inspection: a value breaks a table rule (test class must be 1-7, postcode area 1-2 capital letters, date after 1960)');
    WHEN OTHERS THEN
      ROLLBACK TO SAVEPOINT sp_record_inspection;  p_inspection_id := NULL;  p_status := NULL;
      IF SQLCODE BETWEEN -20999 AND -20000 THEN RAISE; END IF;   -- already one of our clear messages
      RAISE_APPLICATION_ERROR(c_err_unexpected, 'record_inspection failed: ' || SQLERRM);
  END record_inspection;

  ---------------------------------------------------------------------------------------------------------------
  -- PUBLIC PROCEDURE review_alert
  ---------------------------------------------------------------------------------------------------------------
  PROCEDURE review_alert (
    p_alert_id                IN  odometer_alert.alert_id%TYPE,
    p_decision                IN  odometer_alert.status%TYPE,
    p_reviewer_user_id        IN  odometer_alert.reviewed_by_user_id%TYPE,
    p_corrected_inspection_id IN  odometer_alert.corrected_inspection_id%TYPE DEFAULT NULL,
    p_alert_status            OUT odometer_alert.status%TYPE
  ) IS
    v_alert       odometer_alert%ROWTYPE;
    v_role        app_user.role%TYPE;
    v_active      app_user.is_active%TYPE;
    v_flagged_veh inspection.vehicle_id%TYPE;
    v_corr_veh    inspection.vehicle_id%TYPE;
    v_msg         VARCHAR2(300);
  BEGIN
    SAVEPOINT sp_review_alert;
    p_alert_status := NULL;

    IF p_alert_id IS NULL OR p_reviewer_user_id IS NULL THEN
      v_msg := 'alert id and reviewer are required';
      RAISE e_invalid_input;
    END IF;
    IF p_decision IS NULL OR p_decision NOT IN (c_closed_typo, c_confirmed_fraud) THEN
      v_msg := 'decision ' || NVL(p_decision, 'NULL') || ' is not allowed; use ' || c_closed_typo || ' or ' || c_confirmed_fraud;
      RAISE e_invalid_input;
    END IF;
    IF p_corrected_inspection_id IS NOT NULL AND p_decision <> c_closed_typo THEN
      v_msg := 'a corrected inspection only goes with ' || c_closed_typo;
      RAISE e_invalid_input;
    END IF;

    -- reviewer must be an active compliance officer
    BEGIN
      SELECT role, is_active INTO v_role, v_active FROM app_user WHERE user_id = p_reviewer_user_id;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        v_msg := 'user ' || p_reviewer_user_id || ' does not exist';
        RAISE e_bad_reviewer;
    END;
    IF v_role <> c_role_officer OR v_active <> 'Y' THEN
      v_msg := 'user ' || p_reviewer_user_id || ' is not an active ' || c_role_officer;
      RAISE e_bad_reviewer;
    END IF;

    -- lock the alert so two officers cannot decide it at once
    BEGIN
      SELECT * INTO v_alert FROM odometer_alert WHERE alert_id = p_alert_id FOR UPDATE;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        v_msg := 'alert ' || p_alert_id || ' does not exist';
        RAISE e_alert_not_found;
    END;
    IF v_alert.status <> c_alert_open THEN
      v_msg := 'alert ' || p_alert_id || ' was already decided (' || v_alert.status || ')';
      RAISE e_alert_reviewed;
    END IF;

    IF p_corrected_inspection_id IS NOT NULL THEN       -- the correction must belong to the same vehicle
      SELECT vehicle_id INTO v_flagged_veh FROM inspection WHERE inspection_id = v_alert.flagged_inspection_id;
      BEGIN
        SELECT vehicle_id INTO v_corr_veh FROM inspection WHERE inspection_id = p_corrected_inspection_id;
      EXCEPTION
        WHEN NO_DATA_FOUND THEN
          v_msg := 'corrected inspection ' || p_corrected_inspection_id || ' does not exist';
          RAISE e_invalid_input;
      END;
      IF v_corr_veh <> v_flagged_veh THEN
        v_msg := 'corrected inspection ' || p_corrected_inspection_id || ' belongs to another vehicle';
        RAISE e_invalid_input;
      END IF;
    END IF;

    -- decision: one transaction, two statements that succeed or fail together
    UPDATE odometer_alert
    SET    status = p_decision, reviewed_by_user_id = p_reviewer_user_id, reviewed_at = SYSDATE,
           corrected_inspection_id = p_corrected_inspection_id
    WHERE  alert_id = p_alert_id;

    IF p_decision = c_closed_typo THEN                    -- archive, never delete
      UPDATE inspection SET status = c_insp_archived WHERE inspection_id = v_alert.flagged_inspection_id;
    END IF;
    p_alert_status := p_decision;
    -- no COMMIT: the caller decides
  EXCEPTION
    WHEN e_invalid_input THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_invalid_input, 'review_alert: ' || v_msg);
    WHEN e_bad_reviewer THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_bad_reviewer, 'review_alert: ' || v_msg);
    WHEN e_alert_not_found THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_alert_not_found, 'review_alert: ' || v_msg);
    WHEN e_alert_reviewed THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_alert_reviewed, 'review_alert: ' || v_msg);
    WHEN NO_DATA_FOUND THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_alert_not_found, 'review_alert: a record needed for alert ' || p_alert_id || ' was not found');
    WHEN DUP_VAL_ON_INDEX THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_duplicate, 'review_alert: duplicate value while saving the decision');
    WHEN VALUE_ERROR THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_value, 'review_alert: a value has the wrong type or is too long');
    WHEN e_parent_missing THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_parent_missing, 'review_alert: reviewer or corrected inspection does not exist');
    WHEN e_rule_violated THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      RAISE_APPLICATION_ERROR(c_err_rule_violated,
        'review_alert: the decision breaks a table rule (a corrected inspection must differ from the flagged and previous ones)');
    WHEN OTHERS THEN
      ROLLBACK TO SAVEPOINT sp_review_alert;  p_alert_status := NULL;
      IF SQLCODE BETWEEN -20999 AND -20000 THEN RAISE; END IF;
      RAISE_APPLICATION_ERROR(c_err_unexpected, 'review_alert failed: ' || SQLERRM);
  END review_alert;

  ---------------------------------------------------------------------------------------------------------------
  -- PUBLIC PROCEDURE vehicle_history_report
  ---------------------------------------------------------------------------------------------------------------
  PROCEDURE vehicle_history_report (
    p_vehicle_id IN  vehicle.vehicle_id%TYPE,
    p_report     OUT SYS_REFCURSOR,
    p_risk_score OUT NUMBER,
    p_risk_level OUT VARCHAR2
  ) IS
    v_vehicle_id vehicle.vehicle_id%TYPE;
    v_msg        VARCHAR2(200);
  BEGIN
    BEGIN
      SELECT vehicle_id INTO v_vehicle_id FROM vehicle WHERE vehicle_id = p_vehicle_id;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        v_msg := 'vehicle ' || p_vehicle_id || ' does not exist';
        RAISE e_unknown_vehicle;
    END;
    p_risk_score := rollback_risk_score(p_vehicle_id);
    p_risk_level := risk_level_for(p_risk_score);

    OPEN p_report FOR
      SELECT i.inspection_id, i.test_date, tt.test_type_name, o.outcome_name, i.odometer_reading,
             LAG(i.odometer_reading) OVER (ORDER BY i.test_date, i.inspection_id) AS previous_reading,
             i.status AS inspection_status, a.alert_id, a.status AS alert_status,
             p_risk_score AS risk_score, p_risk_level AS risk_level
      FROM   inspection i
      JOIN   test_type tt    ON tt.test_type_code = i.test_type_code
      JOIN   test_outcome o  ON o.test_outcome_code = i.test_outcome_code
      LEFT JOIN odometer_alert a ON a.flagged_inspection_id = i.inspection_id
      WHERE  i.vehicle_id = p_vehicle_id
      ORDER  BY i.test_date, i.inspection_id;
  EXCEPTION
    WHEN e_unknown_vehicle THEN
      RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'vehicle_history_report: ' || v_msg);
    WHEN NO_DATA_FOUND THEN
      RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'vehicle_history_report: no data found');
    WHEN VALUE_ERROR THEN
      RAISE_APPLICATION_ERROR(c_err_value, 'vehicle_history_report: bad value for vehicle id');
    WHEN OTHERS THEN
      IF SQLCODE BETWEEN -20999 AND -20000 THEN RAISE; END IF;
      RAISE_APPLICATION_ERROR(c_err_unexpected, 'vehicle_history_report failed: ' || SQLERRM);
  END vehicle_history_report;

END truekm_pkg;
/
SHOW ERRORS
