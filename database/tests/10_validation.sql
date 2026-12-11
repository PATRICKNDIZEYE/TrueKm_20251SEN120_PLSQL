-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Validate the load: staging vs final counts (differences explained), orphan checks (must be 0), constraint status,
-- table sizes, and EXPLAIN PLAN for a vehicle-history query before and after the composite index.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after 07_load_tables.sql. Re-runnable (the index is recreated).
SET ECHO ON
SET SQLBLANKLINES ON
SET LINESIZE 220 PAGESIZE 100
COLUMN table_name FORMAT A18
COLUMN stage_table FORMAT A20
COLUMN final_table FORMAT A30
COLUMN explanation FORMAT A100
COLUMN check_name FORMAT A60
COLUMN size_note FORMAT A70
COLUMN plan_table_output FORMAT A200

PROMPT === A. Staging vs final row counts, every difference explained ===
WITH x AS (
  SELECT 'STG_TEST_RESULT' AS stage_table, 'INSPECTION' AS final_table, (SELECT COUNT(*) FROM stg_test_result) AS stage_rows, (SELECT COUNT(*) FROM inspection) AS final_rows, 'one test = one inspection; no row dropped' AS explanation FROM dual UNION ALL
  SELECT 'STG_TEST_RESULT', 'VEHICLE (distinct vehicle_id)', (SELECT COUNT(*) FROM stg_test_result), (SELECT COUNT(*) FROM vehicle), 'tests repeat the vehicle: 4,815 tests belong to 2,162 vehicles (about 2.23 tests each)' FROM dual UNION ALL
  SELECT 'STG_TEST_RESULT', 'MAKE (distinct make)', (SELECT COUNT(DISTINCT make) FROM stg_test_result), (SELECT COUNT(*) FROM make), 'raw has 62 spellings; HARLEY DAVIDSON merged into HARLEY-DAVIDSON gives 61' FROM dual UNION ALL
  SELECT 'STG_TEST_RESULT', 'MODEL (distinct make+model)', (SELECT COUNT(*) FROM (SELECT DISTINCT make, model FROM stg_test_result)), (SELECT COUNT(*) FROM model), 'upper-casing 19 models and merging HARLEY DAVIDSON neither adds nor removes a (make, model) pair' FROM dual UNION ALL
  SELECT 'STG_TEST_ITEM', 'FAILURE_ITEM', (SELECT COUNT(*) FROM stg_test_item), (SELECT COUNT(*) FROM failure_item), '17 fully identical duplicate rows removed (6,956 - 17 = 6,939); the 3 pairs differing in type/mark are kept' FROM dual UNION ALL
  SELECT 'STG_ITEM_DETAIL', 'REJECTION_REASON', (SELECT COUNT(*) FROM stg_item_detail), (SELECT COUNT(*) FROM rejection_reason), 'file repeats each rfr_id once per test class with identical text: one row per rfr_id kept' FROM dual UNION ALL
  SELECT 'STG_ITEM_GROUP', 'TEST_ITEM', (SELECT COUNT(*) FROM stg_item_group), (SELECT COUNT(*) FROM test_item), 'file repeats each item once per test class with identical text: one row per test_item_id kept' FROM dual UNION ALL
  SELECT 'STG_FUEL_TYPE', 'FUEL_TYPE', (SELECT COUNT(*) FROM stg_fuel_type), (SELECT COUNT(*) FROM fuel_type), 'no difference' FROM dual UNION ALL
  SELECT 'STG_TEST_TYPE', 'TEST_TYPE', (SELECT COUNT(*) FROM stg_test_type), (SELECT COUNT(*) FROM test_type), 'no difference' FROM dual UNION ALL
  SELECT 'STG_TEST_OUTCOME', 'TEST_OUTCOME', (SELECT COUNT(*) FROM stg_test_outcome), (SELECT COUNT(*) FROM test_outcome), 'no difference' FROM dual UNION ALL
  SELECT 'STG_RFR_LOCATION', 'RFR_LOCATION', (SELECT COUNT(*) FROM stg_rfr_location), (SELECT COUNT(*) FROM rfr_location), 'no difference' FROM dual)
SELECT stage_table, final_table, stage_rows, final_rows, stage_rows - final_rows AS difference, explanation FROM x;

PROMPT === A2. Extra tables with no staging source ===
SELECT 'ODOMETER_ALERT' AS table_name, COUNT(*) AS n, 'generated: one OPEN alert per FLAGGED inspection' AS explanation FROM odometer_alert UNION ALL
SELECT 'APP_USER', COUNT(*), '3 DEMO users (one per role), not raw data' FROM app_user UNION ALL
SELECT 'AUDIT_LOG', COUNT(*), 'empty by design: filled by triggers in the PL/SQL phase' FROM audit_log;

PROMPT === A3. Alerts vs drops: 11 expected from the dataset card ===
SELECT (SELECT COUNT(*) FROM inspection WHERE status = 'FLAGGED') AS flagged_inspections, (SELECT COUNT(*) FROM odometer_alert) AS alerts,
       (SELECT COUNT(*) FROM odometer_alert WHERE status = 'OPEN') AS open_alerts, 11 AS dataset_card_drops FROM dual;

PROMPT === A4. Vehicle attributes never vary across a vehicle's tests (so one VEHICLE row loses nothing); expect 0 ===
SELECT COUNT(*) AS vehicles_with_varying_attributes FROM (
  SELECT vehicle_id FROM cln_test_result GROUP BY vehicle_id
  HAVING COUNT(DISTINCT make) > 1 OR COUNT(DISTINCT model) > 1 OR COUNT(DISTINCT colour) > 1 OR COUNT(DISTINCT fuel_type) > 1
      OR COUNT(DISTINCT NVL(TO_CHAR(cylinder_capacity),'-')) > 1 OR COUNT(DISTINCT first_use_date) > 1);

PROMPT === B. Orphan checks (every value must be 0) ===
SELECT 'model.make_id -> make' AS check_name, COUNT(*) AS orphans FROM model c WHERE NOT EXISTS (SELECT 1 FROM make p WHERE p.make_id = c.make_id) UNION ALL
SELECT 'vehicle.model_id -> model', COUNT(*) FROM vehicle c WHERE NOT EXISTS (SELECT 1 FROM model p WHERE p.model_id = c.model_id) UNION ALL
SELECT 'vehicle.fuel_type_code -> fuel_type', COUNT(*) FROM vehicle c WHERE NOT EXISTS (SELECT 1 FROM fuel_type p WHERE p.fuel_type_code = c.fuel_type_code) UNION ALL
SELECT 'inspection.vehicle_id -> vehicle', COUNT(*) FROM inspection c WHERE NOT EXISTS (SELECT 1 FROM vehicle p WHERE p.vehicle_id = c.vehicle_id) UNION ALL
SELECT 'inspection.test_type_code -> test_type', COUNT(*) FROM inspection c WHERE NOT EXISTS (SELECT 1 FROM test_type p WHERE p.test_type_code = c.test_type_code) UNION ALL
SELECT 'inspection.test_outcome_code -> test_outcome', COUNT(*) FROM inspection c WHERE NOT EXISTS (SELECT 1 FROM test_outcome p WHERE p.test_outcome_code = c.test_outcome_code) UNION ALL
SELECT 'inspection.recorded_by_user_id -> app_user (non-null only)', COUNT(*) FROM inspection c WHERE c.recorded_by_user_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM app_user p WHERE p.user_id = c.recorded_by_user_id) UNION ALL
SELECT 'test_item.parent_test_item_id -> test_item (non-null only)', COUNT(*) FROM test_item c WHERE c.parent_test_item_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM test_item p WHERE p.test_item_id = c.parent_test_item_id) UNION ALL
SELECT 'test_item.section_id -> test_item', COUNT(*) FROM test_item c WHERE NOT EXISTS (SELECT 1 FROM test_item p WHERE p.test_item_id = c.section_id) UNION ALL
SELECT 'rejection_reason.test_item_id -> test_item', COUNT(*) FROM rejection_reason c WHERE NOT EXISTS (SELECT 1 FROM test_item p WHERE p.test_item_id = c.test_item_id) UNION ALL
SELECT 'failure_item.inspection_id -> inspection', COUNT(*) FROM failure_item c WHERE NOT EXISTS (SELECT 1 FROM inspection p WHERE p.inspection_id = c.inspection_id) UNION ALL
SELECT 'failure_item.rfr_id -> rejection_reason', COUNT(*) FROM failure_item c WHERE NOT EXISTS (SELECT 1 FROM rejection_reason p WHERE p.rfr_id = c.rfr_id) UNION ALL
SELECT 'failure_item.location_id -> rfr_location', COUNT(*) FROM failure_item c WHERE NOT EXISTS (SELECT 1 FROM rfr_location p WHERE p.location_id = c.location_id) UNION ALL
SELECT 'odometer_alert.flagged_inspection_id -> inspection', COUNT(*) FROM odometer_alert c WHERE NOT EXISTS (SELECT 1 FROM inspection p WHERE p.inspection_id = c.flagged_inspection_id) UNION ALL
SELECT 'odometer_alert.previous_inspection_id -> inspection', COUNT(*) FROM odometer_alert c WHERE NOT EXISTS (SELECT 1 FROM inspection p WHERE p.inspection_id = c.previous_inspection_id) UNION ALL
SELECT 'odometer_alert.corrected_inspection_id -> inspection (non-null only)', COUNT(*) FROM odometer_alert c WHERE c.corrected_inspection_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM inspection p WHERE p.inspection_id = c.corrected_inspection_id) UNION ALL
SELECT 'odometer_alert.reviewed_by_user_id -> app_user (non-null only)', COUNT(*) FROM odometer_alert c WHERE c.reviewed_by_user_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM app_user p WHERE p.user_id = c.reviewed_by_user_id) UNION ALL
SELECT 'audit_log.user_id -> app_user', COUNT(*) FROM audit_log c WHERE NOT EXISTS (SELECT 1 FROM app_user p WHERE p.user_id = c.user_id);

PROMPT === B2. Alert logic: each alert flags an inspection with status FLAGGED and a reading lower than the previous one (expect 0 violations) ===
SELECT COUNT(*) AS violations FROM odometer_alert a JOIN inspection f ON f.inspection_id = a.flagged_inspection_id
  JOIN inspection p ON p.inspection_id = a.previous_inspection_id
 WHERE NOT (f.status = 'FLAGGED' AND f.odometer_reading < p.odometer_reading AND f.vehicle_id = p.vehicle_id);
SELECT COUNT(*) AS flagged_without_alert FROM inspection i WHERE i.status = 'FLAGGED' AND NOT EXISTS (SELECT 1 FROM odometer_alert a WHERE a.flagged_inspection_id = i.inspection_id);

PROMPT === C. Constraints: anything not ENABLED/VALIDATED on the tables? (expect 0 rows) ===
SELECT constraint_name, constraint_type, table_name, status, validated FROM user_constraints
 WHERE table_name IN (SELECT table_name FROM user_tables) AND (status <> 'ENABLED' OR validated <> 'VALIDATED');
SELECT COUNT(*) AS table_constraints, SUM(CASE WHEN status = 'ENABLED' AND validated = 'VALIDATED' THEN 1 ELSE 0 END) AS enabled_validated
FROM user_constraints WHERE table_name IN (SELECT table_name FROM user_tables);
SELECT constraint_name, constraint_type, table_name AS view_name, status, validated FROM user_constraints WHERE constraint_type IN ('O','V');

PROMPT === D. Table sizes (main tables should hold 100-500+ rows) ===
SELECT t.table_name, t.n AS row_count,
       CASE WHEN t.main = 'Y' AND t.n >= 100 THEN 'main table, >= 100 rows: OK'
            WHEN t.main = 'Y' THEN 'main table BELOW 100: CHECK'
            ELSE 'reference/small by nature' END AS size_note
FROM (SELECT 'VEHICLE' AS table_name, COUNT(*) AS n, 'Y' AS main FROM vehicle UNION ALL SELECT 'INSPECTION', COUNT(*), 'Y' FROM inspection UNION ALL
      SELECT 'FAILURE_ITEM', COUNT(*), 'Y' FROM failure_item UNION ALL SELECT 'REJECTION_REASON', COUNT(*), 'Y' FROM rejection_reason UNION ALL
      SELECT 'TEST_ITEM', COUNT(*), 'Y' FROM test_item UNION ALL SELECT 'MODEL', COUNT(*), 'Y' FROM model UNION ALL
      SELECT 'RFR_LOCATION', COUNT(*), 'Y' FROM rfr_location UNION ALL SELECT 'MAKE', COUNT(*), 'N' FROM make UNION ALL
      SELECT 'FUEL_TYPE', COUNT(*), 'N' FROM fuel_type UNION ALL SELECT 'TEST_TYPE', COUNT(*), 'N' FROM test_type UNION ALL
      SELECT 'TEST_OUTCOME', COUNT(*), 'N' FROM test_outcome UNION ALL SELECT 'ODOMETER_ALERT', COUNT(*), 'N' FROM odometer_alert UNION ALL
      SELECT 'APP_USER', COUNT(*), 'N' FROM app_user UNION ALL SELECT 'AUDIT_LOG', COUNT(*), 'N' FROM audit_log) t ORDER BY t.n DESC;

PROMPT === E. EXPLAIN PLAN: vehicle history by vehicle_id + test_date, before and after the composite index ===
-- fresh optimizer statistics so the plans reflect the loaded data
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'INSPECTION', cascade => TRUE);
-- pick a vehicle with several tests
COLUMN hv NEW_VALUE hv NOPRINT
SELECT vehicle_id AS hv FROM (SELECT vehicle_id FROM inspection GROUP BY vehicle_id ORDER BY COUNT(*) DESC, vehicle_id) WHERE ROWNUM = 1;
-- clear plans of earlier runs so DBMS_XPLAN shows only this run
DELETE FROM plan_table WHERE statement_id IN ('before_idx', 'after_idx');
COMMIT;
PROMPT --- E1. BEFORE: composite index dropped
DROP INDEX idx_inspection_vehicle_id_test_date;
EXPLAIN PLAN SET STATEMENT_ID = 'before_idx' FOR
SELECT inspection_id, test_date, odometer_reading, status FROM inspection
 WHERE vehicle_id = &hv AND test_date >= DATE '2022-01-01' ORDER BY test_date;
SELECT plan_table_output FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'before_idx', 'BASIC +COST +ROWS'));
PROMPT --- E2. recreate the composite index in TKM_IDX
CREATE INDEX idx_inspection_vehicle_id_test_date ON inspection (vehicle_id, test_date) TABLESPACE TKM_IDX;
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'INSPECTION', cascade => TRUE);
SELECT index_name, tablespace_name, status FROM user_indexes WHERE index_name = 'IDX_INSPECTION_VEHICLE_ID_TEST_DATE';
PROMPT --- E3. AFTER: composite index in place
EXPLAIN PLAN SET STATEMENT_ID = 'after_idx' FOR
SELECT inspection_id, test_date, odometer_reading, status FROM inspection
 WHERE vehicle_id = &hv AND test_date >= DATE '2022-01-01' ORDER BY test_date;
SELECT plan_table_output FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'after_idx', 'BASIC +COST +ROWS'));
