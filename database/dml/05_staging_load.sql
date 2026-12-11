-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Load the raw files unchanged into STG_ tables (every column VARCHAR2) through external tables.
-- Needs the TKM_RAW_DIR directory from database/setup/06_staging_directory_sys.sql (the only SYS step).
-- Raw text is kept as it is (NOTRIM, quotes untouched); cleaning happens in 06_clean.sql.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db. Re-runnable.
SET ECHO ON
SET SQLBLANKLINES ON
SET LINESIZE 200 PAGESIZE 100
COLUMN source_file FORMAT A40
COLUMN stg_table FORMAT A20

-- Re-runnable: drop earlier external and staging tables
BEGIN
  FOR t IN (SELECT table_name FROM user_tables WHERE table_name LIKE 'XT\_%' ESCAPE '\' OR table_name LIKE 'STG\_%' ESCAPE '\') LOOP
    EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' PURGE';
  END LOOP;
END;
/

-- External tables (read the files in place; header line skipped)
CREATE TABLE xt_test_result (
  test_id VARCHAR2(4000), vehicle_id VARCHAR2(4000), test_date VARCHAR2(4000), test_class_id VARCHAR2(4000),
  test_type VARCHAR2(4000), test_result VARCHAR2(4000), test_mileage VARCHAR2(4000), postcode_area VARCHAR2(4000),
  make VARCHAR2(4000), model VARCHAR2(4000), colour VARCHAR2(4000), fuel_type VARCHAR2(4000),
  cylinder_capacity VARCHAR2(4000), first_use_date VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL
    (test_id CHAR(4000), vehicle_id CHAR(4000), test_date CHAR(4000), test_class_id CHAR(4000), test_type CHAR(4000),
     test_result CHAR(4000), test_mileage CHAR(4000), postcode_area CHAR(4000), make CHAR(4000), model CHAR(4000),
     colour CHAR(4000), fuel_type CHAR(4000), cylinder_capacity CHAR(4000), first_use_date CHAR(4000)))
  LOCATION ('mot_test_result_sample.txt')) REJECT LIMIT UNLIMITED;

CREATE TABLE xt_test_item (
  test_id VARCHAR2(4000), rfr_id VARCHAR2(4000), rfr_type_code VARCHAR2(4000), location_id VARCHAR2(4000), dangerous_mark VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL
    (test_id CHAR(4000), rfr_id CHAR(4000), rfr_type_code CHAR(4000), location_id CHAR(4000), dangerous_mark CHAR(4000)))
  LOCATION ('mot_test_item_sample.txt')) REJECT LIMIT UNLIMITED;

CREATE TABLE xt_item_detail (
  rfr_id VARCHAR2(4000), test_class_id VARCHAR2(4000), test_item_id VARCHAR2(4000), minor_item VARCHAR2(4000),
  rfr_deficiency_category VARCHAR2(4000), rfr_desc VARCHAR2(4000), rfr_loc_marker VARCHAR2(4000),
  rfr_insp_manual_desc VARCHAR2(4000), rfr_advisory_text VARCHAR2(4000), test_item_set_section_id VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL
    (rfr_id CHAR(4000), test_class_id CHAR(4000), test_item_id CHAR(4000), minor_item CHAR(4000),
     rfr_deficiency_category CHAR(4000), rfr_desc CHAR(4000), rfr_loc_marker CHAR(4000),
     rfr_insp_manual_desc CHAR(4000), rfr_advisory_text CHAR(4000), test_item_set_section_id CHAR(4000)))
  LOCATION ('item_detail.csv')) REJECT LIMIT UNLIMITED;

CREATE TABLE xt_item_group (
  test_item_id VARCHAR2(4000), test_class_id VARCHAR2(4000), parent_id VARCHAR2(4000), test_item_set_section_id VARCHAR2(4000), item_name VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL (test_item_id CHAR(4000), test_class_id CHAR(4000), parent_id CHAR(4000), test_item_set_section_id CHAR(4000), item_name CHAR(4000)))
  LOCATION ('item_group.csv')) REJECT LIMIT UNLIMITED;

CREATE TABLE xt_fuel_type (
  type_code VARCHAR2(4000), fuel_type VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL (type_code CHAR(4000), fuel_type CHAR(4000)))
  LOCATION ('mdr_fuel_types.csv')) REJECT LIMIT UNLIMITED;

CREATE TABLE xt_rfr_location (
  id VARCHAR2(4000), lateral VARCHAR2(4000), longitudinal VARCHAR2(4000), vertical VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL (id CHAR(4000), lateral CHAR(4000), longitudinal CHAR(4000), vertical CHAR(4000)))
  LOCATION ('mdr_rfr_location.csv')) REJECT LIMIT UNLIMITED;

CREATE TABLE xt_test_outcome (
  result_code VARCHAR2(4000), result VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL (result_code CHAR(4000), result CHAR(4000)))
  LOCATION ('mdr_test_outcome.csv')) REJECT LIMIT UNLIMITED;

CREATE TABLE xt_test_type (
  type_code VARCHAR2(4000), test_type VARCHAR2(4000)
) ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY tkm_raw_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 NOBADFILE NOLOGFILE NODISCARDFILE
    FIELDS TERMINATED BY '|' NOTRIM MISSING FIELD VALUES ARE NULL (type_code CHAR(4000), test_type CHAR(4000)))
  LOCATION ('mdr_test_type.csv')) REJECT LIMIT UNLIMITED;

-- Staging tables: plain copies, every column VARCHAR2 (no conversion, no trimming)
-- file_line_no = position of the row in the file (1 = first data row). Needed because same-date tests of one vehicle
-- are ordered by file order when readings are compared (see 07_load_tables.sql). Also VARCHAR2.
CREATE TABLE stg_test_result  TABLESPACE TKM_DATA AS SELECT TO_CHAR(ROWNUM) AS file_line_no, x.* FROM xt_test_result x;
CREATE TABLE stg_test_item    TABLESPACE TKM_DATA AS SELECT * FROM xt_test_item;
CREATE TABLE stg_item_detail  TABLESPACE TKM_DATA AS SELECT * FROM xt_item_detail;
CREATE TABLE stg_item_group   TABLESPACE TKM_DATA AS SELECT * FROM xt_item_group;
CREATE TABLE stg_fuel_type    TABLESPACE TKM_DATA AS SELECT * FROM xt_fuel_type;
CREATE TABLE stg_rfr_location TABLESPACE TKM_DATA AS SELECT * FROM xt_rfr_location;
CREATE TABLE stg_test_outcome TABLESPACE TKM_DATA AS SELECT * FROM xt_test_outcome;
CREATE TABLE stg_test_type    TABLESPACE TKM_DATA AS SELECT * FROM xt_test_type;

-- All staging columns must be VARCHAR2 (expect 0 other types)
SELECT COUNT(*) AS non_varchar2_columns FROM user_tab_columns WHERE table_name LIKE 'STG\_%' ESCAPE '\' AND data_type <> 'VARCHAR2';

-- Loaded rows vs data rows in the file (file line count minus the header line, from wc -l in the container).
-- The expected numbers are the wc -l results shown at the end of this spool (see run_phase4_part2.sh).
WITH exp AS (
  SELECT 'STG_TEST_RESULT' AS stg_table, 'mot_test_result_sample.txt' AS source_file, 4815 AS file_data_rows FROM dual UNION ALL
  SELECT 'STG_TEST_ITEM',    'mot_test_item_sample.txt', 6956 FROM dual UNION ALL
  SELECT 'STG_ITEM_DETAIL',  'lookup/item_detail.csv', 21069 FROM dual UNION ALL
  SELECT 'STG_ITEM_GROUP',   'lookup/item_group.csv', 4136 FROM dual UNION ALL
  SELECT 'STG_FUEL_TYPE',    'lookup/mdr_fuel_types.csv', 14 FROM dual UNION ALL
  SELECT 'STG_RFR_LOCATION', 'lookup/mdr_rfr_location.csv', 129 FROM dual UNION ALL
  SELECT 'STG_TEST_OUTCOME', 'lookup/mdr_test_outcome.csv', 7 FROM dual UNION ALL
  SELECT 'STG_TEST_TYPE',    'lookup/mdr_test_type.csv', 6 FROM dual),
cnt AS (
  SELECT 'STG_TEST_RESULT' AS t, COUNT(*) AS n FROM stg_test_result UNION ALL
  SELECT 'STG_TEST_ITEM',    COUNT(*) FROM stg_test_item UNION ALL
  SELECT 'STG_ITEM_DETAIL',  COUNT(*) FROM stg_item_detail UNION ALL
  SELECT 'STG_ITEM_GROUP',   COUNT(*) FROM stg_item_group UNION ALL
  SELECT 'STG_FUEL_TYPE',    COUNT(*) FROM stg_fuel_type UNION ALL
  SELECT 'STG_RFR_LOCATION', COUNT(*) FROM stg_rfr_location UNION ALL
  SELECT 'STG_TEST_OUTCOME', COUNT(*) FROM stg_test_outcome UNION ALL
  SELECT 'STG_TEST_TYPE',    COUNT(*) FROM stg_test_type)
SELECT e.stg_table, e.source_file, e.file_data_rows, c.n AS loaded_rows,
       CASE WHEN e.file_data_rows = c.n THEN 'EQUAL' ELSE 'MISMATCH' END AS check_result
FROM exp e JOIN cnt c ON c.t = e.stg_table ORDER BY e.stg_table;

-- Spot check: first raw rows exactly as loaded
COLUMN file_line_no FORMAT A12
COLUMN test_id FORMAT A12
COLUMN vehicle_id FORMAT A12
COLUMN test_mileage FORMAT A12
COLUMN make FORMAT A12
COLUMN model FORMAT A12
COLUMN rfr_id FORMAT A8
COLUMN rfr_type_code FORMAT A8
COLUMN location_id FORMAT A8
COLUMN dangerous_mark FORMAT A8
SELECT file_line_no, test_id, vehicle_id, test_date, test_mileage, make, model FROM stg_test_result WHERE ROWNUM <= 3;
SELECT * FROM stg_test_item WHERE ROWNUM <= 3;
