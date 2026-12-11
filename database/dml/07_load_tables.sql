-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Load the final tables from the CLN_ tables, parents first, set-based (INSERT ... SELECT, no row loops).
-- Sets inspection status (VERIFIED/FLAGGED) and creates ODOMETER_ALERT rows from the reading history.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after 06_clean.sql. Re-runnable (it empties the tables first).
SET ECHO ON
SET SQLBLANKLINES ON
SET SERVEROUTPUT ON
SET LINESIZE 220 PAGESIZE 100
COLUMN step_desc FORMAT A112
COLUMN table_name FORMAT A18
COLUMN username FORMAT A22
COLUMN note FORMAT A60

-- Re-runnable: delete children before parents (identity counters keep counting; that is harmless)
DELETE FROM odometer_alert;
DELETE FROM failure_item;
DELETE FROM inspection;
DELETE FROM audit_log;
DELETE FROM app_user;
DELETE FROM vehicle;
DELETE FROM model;
DELETE FROM make;
DELETE FROM rejection_reason;
DELETE FROM test_item;
DELETE FROM rfr_location;
DELETE FROM test_outcome;
DELETE FROM test_type;
DELETE FROM fuel_type;
COMMIT;
DELETE FROM clean_log WHERE phase = 'LOAD';
COMMIT;

DECLARE
  n NUMBER; n_src NUMBER;
  PROCEDURE step(p_desc VARCHAR2, p_table VARCHAR2, p_src NUMBER, p_n NUMBER) IS
  BEGIN
    log_step('LOAD', p_desc, p_table, p_src, p_n, p_n);
  END;
BEGIN
  -- Level 0: lookups (no parents)
  INSERT INTO fuel_type SELECT fuel_type_code, fuel_type_name FROM cln_fuel_type;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_fuel_type;
  step('L1 FUEL_TYPE from CLN_FUEL_TYPE', 'FUEL_TYPE', n_src, n);
  INSERT INTO test_type SELECT test_type_code, test_type_name FROM cln_test_type;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_test_type;
  step('L2 TEST_TYPE from CLN_TEST_TYPE', 'TEST_TYPE', n_src, n);
  INSERT INTO test_outcome SELECT test_outcome_code, outcome_name FROM cln_test_outcome;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_test_outcome;
  step('L3 TEST_OUTCOME from CLN_TEST_OUTCOME', 'TEST_OUTCOME', n_src, n);
  INSERT INTO rfr_location SELECT location_id, lateral, longitudinal, vertical FROM cln_rfr_location;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_rfr_location;
  step('L4 RFR_LOCATION from CLN_RFR_LOCATION', 'RFR_LOCATION', n_src, n);
  -- Defect catalogue: TEST_ITEM refers to itself (parent, section); one statement, checked at its end
  INSERT INTO test_item (test_item_id, parent_test_item_id, item_name, section_id)
  SELECT test_item_id, parent_test_item_id, item_name, section_id FROM cln_item_group;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_item_group;
  step('L5 TEST_ITEM from CLN_ITEM_GROUP (self-referencing parent/section)', 'TEST_ITEM', n_src, n);
  INSERT INTO rejection_reason (rfr_id, test_item_id, deficiency_category, rfr_desc, inspection_manual_desc, advisory_text, is_minor_item, has_location_marker)
  SELECT rfr_id, test_item_id, deficiency_category, rfr_desc, inspection_manual_desc, advisory_text, is_minor_item, has_location_marker FROM cln_item_detail;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_item_detail;
  step('L6 REJECTION_REASON from CLN_ITEM_DETAIL', 'REJECTION_REASON', n_src, n);

  -- Level 1: make -> model -> vehicle
  INSERT INTO make (make_name) SELECT DISTINCT make FROM cln_test_result ORDER BY make;
  n := SQL%ROWCOUNT; SELECT COUNT(DISTINCT make) INTO n_src FROM cln_test_result;
  step('L7 MAKE: distinct cleaned make names', 'MAKE', n_src, n);
  INSERT INTO model (make_id, model_name)
  SELECT mk.make_id, d.model FROM (SELECT DISTINCT make, model FROM cln_test_result) d JOIN make mk ON mk.make_name = d.make
  ORDER BY mk.make_id, d.model;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM (SELECT DISTINCT make, model FROM cln_test_result);
  step('L8 MODEL: distinct (make, model) pairs', 'MODEL', n_src, n);
  -- Vehicle attributes never vary per vehicle (checked in step C1 of 10_validation.sql), so MAX() just picks the single value
  INSERT INTO vehicle (dft_vehicle_id, model_id, fuel_type_code, colour, cylinder_capacity, first_use_date)
  SELECT r.vehicle_id, MAX(md.model_id), MAX(r.fuel_type), MAX(r.colour), MAX(r.cylinder_capacity), MAX(r.first_use_date)
  FROM cln_test_result r
  JOIN make mk ON mk.make_name = r.make
  JOIN model md ON md.make_id = mk.make_id AND md.model_name = r.model
  GROUP BY r.vehicle_id ORDER BY r.vehicle_id;
  n := SQL%ROWCOUNT; SELECT COUNT(DISTINCT vehicle_id) INTO n_src FROM cln_test_result;
  step('L9 VEHICLE: one row per distinct DfT vehicle_id', 'VEHICLE', n_src, n);

  -- Demo users (one per role). Not from the raw data; usernames start with demo_
  INSERT INTO app_user (username, role) VALUES ('demo_inspector',  'INSPECTOR');
  INSERT INTO app_user (username, role) VALUES ('demo_compliance', 'COMPLIANCE_OFFICER');
  INSERT INTO app_user (username, role) VALUES ('demo_buyer',      'BUYER');
  SELECT COUNT(*) INTO n FROM app_user;
  step('L10 APP_USER: 3 DEMO users, one per role (not raw data)', 'APP_USER', 3, n);

  -- Level 2: inspections. Status is set from history: compare each valid reading with the previous valid
  -- reading of the same vehicle, ordered by test_date, and for tests on the same date by their order in the raw
  -- file (file_line_no; the dataset card's rule: test_ids are anonymised and are not chronological). A lower reading = FLAGGED, else VERIFIED.
  INSERT INTO inspection (dft_test_id, vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, odometer_reading, postcode_area, status)
  SELECT x.test_id, v.vehicle_id, x.test_type, x.test_result, x.test_date, x.test_class_id, x.test_mileage, x.postcode_area,
         CASE WHEN x.test_mileage IS NOT NULL AND x.prev_reading IS NOT NULL AND x.test_mileage < x.prev_reading THEN 'FLAGGED' ELSE 'VERIFIED' END
  FROM (SELECT r.*,
               LAST_VALUE(r.test_mileage IGNORE NULLS) OVER (PARTITION BY r.vehicle_id ORDER BY r.test_date, r.file_line_no
                          ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_reading
        FROM cln_test_result r) x
  JOIN vehicle v ON v.dft_vehicle_id = x.vehicle_id
  ORDER BY x.test_date, x.file_line_no;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_test_result;
  step('L11 INSPECTION: one row per test, status VERIFIED/FLAGGED from history', 'INSPECTION', n_src, n);
  SELECT COUNT(*) INTO n FROM inspection WHERE status = 'FLAGGED';
  step('L12 inspections set to FLAGGED (reading lower than previous valid reading)', 'INSPECTION', n, n);

  -- Level 3: alerts (flagged inspection + the previous inspection that had a valid reading) and failure items
  INSERT INTO odometer_alert (flagged_inspection_id, previous_inspection_id, status)
  SELECT inspection_id, prev_id, 'OPEN'
  FROM (SELECT i.inspection_id, i.status,
               LAST_VALUE(CASE WHEN i.odometer_reading IS NOT NULL THEN i.inspection_id END IGNORE NULLS)
                 OVER (PARTITION BY i.vehicle_id ORDER BY i.test_date, i.inspection_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_id
        FROM inspection i)
  WHERE status = 'FLAGGED';
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM inspection WHERE status = 'FLAGGED';
  step('L13 ODOMETER_ALERT: one OPEN alert per FLAGGED inspection', 'ODOMETER_ALERT', n_src, n);
  INSERT INTO failure_item (inspection_id, rfr_id, location_id, rfr_type_code, is_dangerous)
  SELECT i.inspection_id, t.rfr_id, t.location_id, t.rfr_type_code, t.is_dangerous
  FROM cln_test_item t JOIN inspection i ON i.dft_test_id = t.test_id
  ORDER BY i.inspection_id, t.rfr_id, t.location_id;
  n := SQL%ROWCOUNT; SELECT COUNT(*) INTO n_src FROM cln_test_item;
  step('L14 FAILURE_ITEM: CLN_TEST_ITEM rows joined to their inspection', 'FAILURE_ITEM', n_src, n);
  COMMIT;
END;
/

-- AUDIT_LOG gets no seed rows: it is append-only and will be filled by the triggers of the PL/SQL phase.
SELECT 'AUDIT_LOG rows (none seeded by design)' AS note, COUNT(*) AS n FROM audit_log;
SELECT user_id, username, role, is_active, 'DEMO DATA' AS note FROM app_user ORDER BY user_id;

-- Load log
SELECT step_no, phase, step_desc, table_name, rows_before, rows_after, rows_changed FROM clean_log WHERE phase = 'LOAD' ORDER BY step_no;

-- Alerts: each flagged inspection must be FLAGGED with a lower reading than the previous inspection
COLUMN vehicle FORMAT 9999999999
SELECT a.alert_id, v.dft_vehicle_id AS vehicle, f.inspection_id AS flagged_id, f.test_date AS flagged_date, f.odometer_reading AS flagged_reading,
       f.status AS flagged_status, p.inspection_id AS previous_id, p.test_date AS previous_date, p.odometer_reading AS previous_reading,
       p.odometer_reading - f.odometer_reading AS drop_miles, a.status AS alert_status
FROM odometer_alert a
JOIN inspection f ON f.inspection_id = a.flagged_inspection_id
JOIN inspection p ON p.inspection_id = a.previous_inspection_id
JOIN vehicle v ON v.vehicle_id = f.vehicle_id
ORDER BY a.alert_id;
SELECT COUNT(*) AS alerts, SUM(CASE WHEN f.status = 'FLAGGED' AND f.odometer_reading < p.odometer_reading THEN 1 ELSE 0 END) AS alerts_with_lower_reading
FROM odometer_alert a JOIN inspection f ON f.inspection_id = a.flagged_inspection_id JOIN inspection p ON p.inspection_id = a.previous_inspection_id;
SELECT status, COUNT(*) AS inspections FROM inspection GROUP BY status ORDER BY status;

-- Final row counts
SELECT 'FUEL_TYPE' AS table_name, COUNT(*) AS n FROM fuel_type UNION ALL SELECT 'TEST_TYPE', COUNT(*) FROM test_type UNION ALL
SELECT 'TEST_OUTCOME', COUNT(*) FROM test_outcome UNION ALL SELECT 'RFR_LOCATION', COUNT(*) FROM rfr_location UNION ALL
SELECT 'TEST_ITEM', COUNT(*) FROM test_item UNION ALL SELECT 'REJECTION_REASON', COUNT(*) FROM rejection_reason UNION ALL
SELECT 'MAKE', COUNT(*) FROM make UNION ALL SELECT 'MODEL', COUNT(*) FROM model UNION ALL SELECT 'VEHICLE', COUNT(*) FROM vehicle UNION ALL
SELECT 'APP_USER', COUNT(*) FROM app_user UNION ALL SELECT 'INSPECTION', COUNT(*) FROM inspection UNION ALL
SELECT 'FAILURE_ITEM', COUNT(*) FROM failure_item UNION ALL SELECT 'ODOMETER_ALERT', COUNT(*) FROM odometer_alert UNION ALL
SELECT 'AUDIT_LOG', COUNT(*) FROM audit_log;
