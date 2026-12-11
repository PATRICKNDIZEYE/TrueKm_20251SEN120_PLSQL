-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Tests of the 3 standalone functions (is_valid_reading, count_open_alerts, avg_miles_per_year).
-- Every case is written to TKM_TEST_LOG (expected vs actual, survives rollbacks). Test rows are rolled back.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after plsql/run_all.sql.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 220 SQLBLANKLINES ON
-- a fresh log for this full test run (01 runs first)
DELETE FROM tkm_test_log;
COMMIT;

DECLARE
  v_act    VARCHAR2(300);
  v_note   VARCHAR2(300);
  v_n      NUMBER;
  v_exp    NUMBER;
  v_max    NUMBER;
  v_veh    vehicle.vehicle_id%TYPE;
  v_new    vehicle.vehicle_id%TYPE;
  v_type   inspection.test_type_code%TYPE;
  v_out    inspection.test_outcome_code%TYPE;
  v_pc     inspection.postcode_area%TYPE;
  v_ins    inspection.inspection_id%TYPE;
  v_st     inspection.status%TYPE;
  v_d      DATE;
  v_tpl    vehicle%ROWTYPE;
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
BEGIN
  SELECT TO_NUMBER(param_value) INTO v_max FROM tkm_config WHERE param_name = 'MAX_READING';

  ------------------------------------------------------------------ is_valid_reading
  chk('NORMAL', 'is_valid_reading', 'typical reading 52000', 'Y', is_valid_reading(52000));
  chk('EDGE', 'is_valid_reading', 'lowest allowed reading 0', 'Y', is_valid_reading(0));
  chk('EDGE', 'is_valid_reading', 'highest allowed reading = MAX_READING', 'Y', is_valid_reading(v_max));
  chk('EDGE', 'is_valid_reading', 'MAX_READING + 1', 'N', is_valid_reading(v_max + 1));
  chk('EDGE', 'is_valid_reading', 'reading 1 (just above the minimum)', 'Y', is_valid_reading(1));
  chk('INVALID', 'is_valid_reading', 'negative reading -1', 'N', is_valid_reading(-1));
  chk('INVALID', 'is_valid_reading', 'NULL reading', 'N', is_valid_reading(NULL));
  chk('INVALID', 'is_valid_reading', 'fractional reading 100.5', 'N', is_valid_reading(100.5));
  -- broken settings: changed inside the transaction and rolled back
  DELETE FROM tkm_config WHERE param_name = 'MAX_READING';
  BEGIN v_act := is_valid_reading(100); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'is_valid_reading', 'MAX_READING missing from TKM_CONFIG', '-20010', v_act, v_note);
  ROLLBACK;
  UPDATE tkm_config SET param_value = 'abc' WHERE param_name = 'MIN_READING';
  BEGIN v_act := is_valid_reading(100); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'is_valid_reading', 'MIN_READING not numeric', '-20009', v_act, v_note);
  ROLLBACK;

  ------------------------------------------------------------------ count_open_alerts
  SELECT COUNT(*) INTO v_exp FROM odometer_alert WHERE status = 'OPEN';
  chk('NORMAL', 'count_open_alerts', 'all vehicles (NULL) = OPEN alerts counted directly', TO_CHAR(v_exp), TO_CHAR(count_open_alerts));
  SELECT i.vehicle_id INTO v_veh FROM odometer_alert a JOIN inspection i ON i.inspection_id = a.flagged_inspection_id
   WHERE a.status = 'OPEN' ORDER BY a.alert_id FETCH FIRST 1 ROW ONLY;
  SELECT COUNT(*) INTO v_exp FROM odometer_alert a JOIN inspection i ON i.inspection_id = a.flagged_inspection_id
   WHERE a.status = 'OPEN' AND i.vehicle_id = v_veh;
  chk('NORMAL', 'count_open_alerts', 'vehicle ' || v_veh || ' that has an alert', TO_CHAR(v_exp), TO_CHAR(count_open_alerts(v_veh)));
  SELECT vehicle_id INTO v_veh FROM vehicle v WHERE NOT EXISTS (SELECT 1 FROM inspection i JOIN odometer_alert a ON a.flagged_inspection_id = i.inspection_id WHERE i.vehicle_id = v.vehicle_id)
   ORDER BY vehicle_id FETCH FIRST 1 ROW ONLY;
  chk('EDGE', 'count_open_alerts', 'vehicle ' || v_veh || ' without any alert = 0', '0', TO_CHAR(count_open_alerts(v_veh)));
  BEGIN v_n := count_open_alerts(99999999); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'count_open_alerts', 'unknown vehicle 99999999', '-20001', v_act, v_note);

  ------------------------------------------------------------------ avg_miles_per_year
  -- vehicle with >= 2 readings on different days; expected value computed with FIRST_VALUE/LAST_VALUE (a different method)
  SELECT vehicle_id INTO v_veh FROM (SELECT vehicle_id FROM inspection WHERE odometer_reading IS NOT NULL AND status <> 'ARCHIVED'
                                     GROUP BY vehicle_id HAVING COUNT(*) >= 3 AND MIN(test_date) < MAX(test_date) ORDER BY vehicle_id) WHERE ROWNUM = 1;
  SELECT ROUND((l - f) / ((md - mn) / 365.25)) INTO v_exp
  FROM  (SELECT DISTINCT
                LAST_VALUE(odometer_reading)  OVER (ORDER BY test_date, inspection_id ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS l,
                FIRST_VALUE(odometer_reading) OVER (ORDER BY test_date, inspection_id ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS f,
                MAX(test_date) OVER () AS md, MIN(test_date) OVER () AS mn
         FROM   inspection WHERE vehicle_id = v_veh AND odometer_reading IS NOT NULL AND status <> 'ARCHIVED');
  chk('NORMAL', 'avg_miles_per_year', 'vehicle ' || v_veh || ' (3+ readings)', TO_CHAR(v_exp), TO_CHAR(avg_miles_per_year(v_veh)));

  -- a new vehicle (rolled back at the end) for the boundary cases
  SELECT test_type_code, test_outcome_code, postcode_area INTO v_type, v_out, v_pc FROM inspection WHERE ROWNUM = 1;
  SELECT * INTO v_tpl FROM vehicle WHERE ROWNUM = 1;
  INSERT INTO vehicle (model_id, fuel_type_code, colour, cylinder_capacity, first_use_date)
  VALUES (v_tpl.model_id, v_tpl.fuel_type_code, v_tpl.colour, v_tpl.cylinder_capacity, v_tpl.first_use_date)
  RETURNING vehicle_id INTO v_new;
  chk('EDGE', 'avg_miles_per_year', 'vehicle with no inspection -> NULL', NULL, TO_CHAR(avg_miles_per_year(v_new)));
  INSERT INTO inspection (vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, odometer_reading, postcode_area)
  VALUES (v_new, v_type, v_out, DATE '2023-01-10', 4, 10000, v_pc);
  chk('EDGE', 'avg_miles_per_year', 'only one reading -> NULL', NULL, TO_CHAR(avg_miles_per_year(v_new)));
  INSERT INTO inspection (vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, odometer_reading, postcode_area)
  VALUES (v_new, v_type, v_out, DATE '2023-01-10', 4, 10100, v_pc);
  chk('EDGE', 'avg_miles_per_year', 'two readings on the same day -> NULL (no period)', NULL, TO_CHAR(avg_miles_per_year(v_new)));
  INSERT INTO inspection (vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, odometer_reading, postcode_area)
  VALUES (v_new, v_type, v_out, DATE '2024-01-10', 4, 20100, v_pc);   -- 365 days after the first, +10100 miles
  chk('EDGE', 'avg_miles_per_year', 'exactly 365 days and +10100 miles (10100 / (365/365.25))', TO_CHAR(ROUND(10100 / (365 / 365.25))), TO_CHAR(avg_miles_per_year(v_new)));
  ROLLBACK;
  BEGIN v_n := avg_miles_per_year(99999999); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'avg_miles_per_year', 'unknown vehicle 99999999', '-20001', v_act, v_note);
  BEGIN v_n := avg_miles_per_year(NULL); v_act := 'no error'; v_note := NULL;
  EXCEPTION WHEN OTHERS THEN v_act := TO_CHAR(SQLCODE); v_note := SUBSTR(SQLERRM, 1, 200); END;
  chk('INVALID', 'avg_miles_per_year', 'NULL vehicle id', '-20001', v_act, v_note);

  SELECT COUNT(*) INTO v_n FROM vehicle;
  chk('EDGE', 'avg_miles_per_year', 'test vehicle rolled back: VEHICLE count back to 2162', '2162', TO_CHAR(v_n));
END;
/
