-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Clean the STG_ data into typed CLN_ tables. Every step is written to CLEAN_LOG (step, table, rows before,
-- rows after, rows changed). Rules follow the field mapping in docs/design/normalization.md section 5.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after 05_staging_load.sql. Re-runnable.
SET ECHO ON
SET SQLBLANKLINES ON
SET SERVEROUTPUT ON
SET LINESIZE 220 PAGESIZE 100
COLUMN step_desc FORMAT A112
COLUMN table_name FORMAT A18
COLUMN phase FORMAT A6

BEGIN
  FOR t IN (SELECT table_name FROM user_tables WHERE table_name LIKE 'CLN\_%' ESCAPE '\' OR table_name = 'CLEAN_LOG') LOOP
    EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' PURGE';
  END LOOP;
END;
/

CREATE TABLE clean_log (
  step_no       NUMBER GENERATED ALWAYS AS IDENTITY,
  phase         VARCHAR2(6),
  step_desc     VARCHAR2(200),
  table_name    VARCHAR2(30),
  rows_before   NUMBER,
  rows_after    NUMBER,
  rows_changed  NUMBER,
  logged_at     DATE DEFAULT SYSDATE
) TABLESPACE TKM_DATA;

-- One call = one logged step (kept as a procedure so every step logs the same way)
CREATE OR REPLACE PROCEDURE log_step(p_phase VARCHAR2, p_desc VARCHAR2, p_table VARCHAR2,
                                     p_before NUMBER, p_after NUMBER, p_changed NUMBER) IS
BEGIN
  INSERT INTO clean_log (phase, step_desc, table_name, rows_before, rows_after, rows_changed)
  VALUES (p_phase, p_desc, p_table, p_before, p_after, p_changed);
END;
/

-- Typed target tables
CREATE TABLE cln_test_result (
  file_line_no NUMBER(8), test_id NUMBER(12), vehicle_id NUMBER(12), test_date DATE, test_class_id NUMBER(2), test_type VARCHAR2(2),
  test_result VARCHAR2(5), test_mileage NUMBER(8), postcode_area VARCHAR2(2), make VARCHAR2(60), model VARCHAR2(100),
  colour VARCHAR2(30), fuel_type VARCHAR2(2), cylinder_capacity NUMBER(5), first_use_date DATE
) TABLESPACE TKM_DATA;
CREATE TABLE cln_test_item (
  test_id NUMBER(12), rfr_id NUMBER(10), rfr_type_code VARCHAR2(1), location_id NUMBER(5), is_dangerous CHAR(1)
) TABLESPACE TKM_DATA;
CREATE TABLE cln_item_detail (
  rfr_id NUMBER(10), test_item_id NUMBER(10), is_minor_item CHAR(1), deficiency_category VARCHAR2(20),
  rfr_desc VARCHAR2(300), has_location_marker CHAR(1), inspection_manual_desc VARCHAR2(600), advisory_text VARCHAR2(300)
) TABLESPACE TKM_DATA;
CREATE TABLE cln_item_group (
  test_item_id NUMBER(10), parent_test_item_id NUMBER(10), section_id NUMBER(10), item_name VARCHAR2(100)
) TABLESPACE TKM_DATA;
CREATE TABLE cln_fuel_type    (fuel_type_code VARCHAR2(2), fuel_type_name VARCHAR2(60)) TABLESPACE TKM_DATA;
CREATE TABLE cln_test_type    (test_type_code VARCHAR2(2), test_type_name VARCHAR2(60)) TABLESPACE TKM_DATA;
CREATE TABLE cln_test_outcome (test_outcome_code VARCHAR2(5), outcome_name VARCHAR2(60)) TABLESPACE TKM_DATA;
CREATE TABLE cln_rfr_location (location_id NUMBER(5), lateral VARCHAR2(30), longitudinal VARCHAR2(30), vertical VARCHAR2(30)) TABLESPACE TKM_DATA;

-- ===== A. Test results =====
DECLARE
  n_stg NUMBER; n NUMBER;
BEGIN
  SELECT COUNT(*) INTO n_stg FROM stg_test_result;
  log_step('CLEAN', 'A0 staging rows read from STG_TEST_RESULT', 'STG_TEST_RESULT', n_stg, n_stg, 0);
  -- A1: trim, convert text to NUMBER/DATE, blank -> NULL, upper-case make and model, merge HARLEY DAVIDSON
  INSERT INTO cln_test_result
  SELECT TO_NUMBER(file_line_no), TO_NUMBER(TRIM(test_id)), TO_NUMBER(TRIM(vehicle_id)), TO_DATE(TRIM(test_date), 'YYYY-MM-DD'),
         TO_NUMBER(TRIM(test_class_id)), TRIM(test_type), TRIM(test_result),
         TO_NUMBER(TRIM(test_mileage)),                      -- blank -> NULL (Oracle treats '' as NULL)
         UPPER(TRIM(postcode_area)),
         CASE WHEN UPPER(TRIM(make)) = 'HARLEY DAVIDSON' THEN 'HARLEY-DAVIDSON' ELSE UPPER(TRIM(make)) END,
         UPPER(TRIM(model)), UPPER(TRIM(colour)), UPPER(TRIM(fuel_type)),
         TO_NUMBER(TRIM(cylinder_capacity)),                 -- blank -> NULL
         TO_DATE(TRIM(first_use_date), 'YYYY-MM-DD')
  FROM stg_test_result;
  n := SQL%ROWCOUNT;
  log_step('CLEAN', 'A1 trim + convert types (NUMBER/DATE) + upper-case + blanks to NULL: STG_TEST_RESULT -> CLN_TEST_RESULT', 'CLN_TEST_RESULT', n_stg, n, n);
  SELECT COUNT(*) INTO n FROM stg_test_result WHERE TRIM(test_mileage) IS NULL;
  log_step('CLEAN', 'A2 blank test_mileage mapped to NULL (no reading, not 0)', 'CLN_TEST_RESULT', n_stg, n_stg, n);
  SELECT COUNT(*) INTO n FROM stg_test_result WHERE TRIM(cylinder_capacity) IS NULL;
  log_step('CLEAN', 'A3 blank cylinder_capacity mapped to NULL (all electric)', 'CLN_TEST_RESULT', n_stg, n_stg, n);
  SELECT COUNT(*) INTO n FROM stg_test_result WHERE UPPER(TRIM(make)) = 'HARLEY DAVIDSON';
  log_step('CLEAN', 'A4 make spelling merged: HARLEY DAVIDSON -> HARLEY-DAVIDSON', 'CLN_TEST_RESULT', n_stg, n_stg, n);
  SELECT COUNT(*) INTO n FROM stg_test_result WHERE model <> UPPER(model);
  log_step('CLEAN', 'A5 model names normalised to upper case (e.g. S-Class -> S-CLASS)', 'CLN_TEST_RESULT', n_stg, n_stg, n);
  SELECT COUNT(*) INTO n FROM stg_test_result
   WHERE test_id||vehicle_id||test_date||test_class_id||test_type||test_result||test_mileage||postcode_area||make||model||colour||fuel_type||cylinder_capacity||first_use_date
         <> TRIM(test_id)||TRIM(vehicle_id)||TRIM(test_date)||TRIM(test_class_id)||TRIM(test_type)||TRIM(test_result)||TRIM(test_mileage)||TRIM(postcode_area)||TRIM(make)||TRIM(model)||TRIM(colour)||TRIM(fuel_type)||TRIM(cylinder_capacity)||TRIM(first_use_date);
  log_step('CLEAN', 'A6 rows that had leading/trailing spaces in at least one field (trimmed)', 'CLN_TEST_RESULT', n_stg, n_stg, n);
  SELECT COUNT(*) INTO n FROM (SELECT test_id FROM cln_test_result GROUP BY test_id HAVING COUNT(*) > 1);
  log_step('CLEAN', 'A7 duplicate test_id values after cleaning (expected 0)', 'CLN_TEST_RESULT', n_stg, n_stg, n);
  COMMIT;
END;
/

-- ===== B. Failure items =====
DECLARE
  n_stg NUMBER; n NUMBER; n_typed NUMBER;
BEGIN
  SELECT COUNT(*) INTO n_stg FROM stg_test_item;
  log_step('CLEAN', 'B0 staging rows read from STG_TEST_ITEM', 'STG_TEST_ITEM', n_stg, n_stg, 0);
  -- B1: trim and convert; dangerous mark D -> Y, blank -> N (all rows kept, duplicates still present)
  INSERT INTO cln_test_item
  SELECT TO_NUMBER(TRIM(test_id)), TO_NUMBER(TRIM(rfr_id)), UPPER(TRIM(rfr_type_code)), TO_NUMBER(TRIM(location_id)),
         CASE WHEN UPPER(TRIM(dangerous_mark)) = 'D' THEN 'Y' ELSE 'N' END
  FROM stg_test_item;
  n_typed := SQL%ROWCOUNT;
  log_step('CLEAN', 'B1 trim + convert types, dangerous_mark D->Y / blank->N: STG_TEST_ITEM -> CLN_TEST_ITEM', 'CLN_TEST_ITEM', n_stg, n_typed, n_typed);
  SELECT COUNT(*) INTO n FROM stg_test_item WHERE TRIM(dangerous_mark) IS NULL;
  log_step('CLEAN', 'B2 blank dangerous_mark mapped to N', 'CLN_TEST_ITEM', n_typed, n_typed, n);
  -- B3: remove the fully identical duplicate rows, keeping one of each. The 3 pairs that differ only in type or
  -- dangerous mark are NOT identical, so they stay (they are valid rows).
  DELETE FROM cln_test_item
   WHERE ROWID IN (SELECT rid FROM (SELECT ROWID AS rid,
                          ROW_NUMBER() OVER (PARTITION BY test_id, rfr_id, rfr_type_code, location_id, is_dangerous ORDER BY ROWID) AS rn
                   FROM cln_test_item) WHERE rn > 1);
  n := SQL%ROWCOUNT;
  SELECT COUNT(*) INTO n_stg FROM cln_test_item;
  log_step('CLEAN', 'B3 removed fully identical duplicate item rows (keep one of each)', 'CLN_TEST_ITEM', n_typed, n_stg, n);
  SELECT COUNT(*) INTO n FROM (SELECT test_id, rfr_id, location_id FROM cln_test_item GROUP BY test_id, rfr_id, location_id HAVING COUNT(*) > 1);
  log_step('CLEAN', 'B4 same (test, rfr, location) with different type/mark kept as valid (expected 3)', 'CLN_TEST_ITEM', n_stg, n_stg, n);
  COMMIT;
END;
/

-- ===== C. Lookups =====
DECLARE
  n_stg NUMBER; n NUMBER;
BEGIN
  -- C1: item_detail has one row per (rfr_id, test_class_id) with identical text: keep one row per rfr_id
  SELECT COUNT(*) INTO n_stg FROM stg_item_detail;
  INSERT INTO cln_item_detail
  SELECT DISTINCT TO_NUMBER(TRIM(rfr_id)), TO_NUMBER(TRIM(test_item_id)), UPPER(TRIM(minor_item)), TRIM(rfr_deficiency_category),
         TRIM(rfr_desc), UPPER(TRIM(rfr_loc_marker)), TRIM(rfr_insp_manual_desc), TRIM(rfr_advisory_text)
  FROM stg_item_detail;
  n := SQL%ROWCOUNT;
  log_step('CLEAN', 'C1 item_detail: trim, blank->NULL, test_class_id dropped, one row per rfr_id (DISTINCT)', 'CLN_ITEM_DETAIL', n_stg, n, n_stg - n);
  -- C2: item_group likewise, one row per test_item_id; the root item 0 gets a NULL parent so the self-FK holds
  SELECT COUNT(*) INTO n_stg FROM stg_item_group;
  INSERT INTO cln_item_group
  SELECT DISTINCT TO_NUMBER(TRIM(test_item_id)),
         CASE WHEN TO_NUMBER(TRIM(test_item_id)) = 0 THEN NULL ELSE TO_NUMBER(TRIM(parent_id)) END,
         TO_NUMBER(TRIM(test_item_set_section_id)), TRIM(item_name)
  FROM stg_item_group;
  n := SQL%ROWCOUNT;
  log_step('CLEAN', 'C2 item_group: trim, one row per test_item_id, root item 0 parent -> NULL', 'CLN_ITEM_GROUP', n_stg, n, n_stg - n);
  SELECT COUNT(*) INTO n_stg FROM stg_fuel_type;
  INSERT INTO cln_fuel_type SELECT UPPER(TRIM(type_code)), TRIM(fuel_type) FROM stg_fuel_type;
  n := SQL%ROWCOUNT;
  log_step('CLEAN', 'C3 fuel types: trim', 'CLN_FUEL_TYPE', n_stg, n, 0);
  SELECT COUNT(*) INTO n_stg FROM stg_test_type;
  INSERT INTO cln_test_type SELECT UPPER(TRIM(type_code)), TRIM(test_type) FROM stg_test_type;
  n := SQL%ROWCOUNT;
  log_step('CLEAN', 'C4 test types: trim', 'CLN_TEST_TYPE', n_stg, n, 0);
  SELECT COUNT(*) INTO n_stg FROM stg_test_outcome;
  INSERT INTO cln_test_outcome SELECT UPPER(TRIM(result_code)), TRIM(result) FROM stg_test_outcome;
  n := SQL%ROWCOUNT;
  log_step('CLEAN', 'C5 test outcomes: trim', 'CLN_TEST_OUTCOME', n_stg, n, 0);
  SELECT COUNT(*) INTO n_stg FROM stg_rfr_location;
  INSERT INTO cln_rfr_location SELECT TO_NUMBER(TRIM(id)), TRIM(lateral), TRIM(longitudinal), TRIM(vertical) FROM stg_rfr_location;
  n := SQL%ROWCOUNT;
  log_step('CLEAN', 'C6 rfr locations: trim, blank->NULL', 'CLN_RFR_LOCATION', n_stg, n, 0);
  COMMIT;
END;
/

-- Cleaning log so far
SELECT step_no, phase, step_desc, table_name, rows_before, rows_after, rows_changed FROM clean_log ORDER BY step_no;
