-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Prove each constraint type works: one statement per type that MUST fail (the ORA error is the expected result),
-- plus the DEFAULT demo. Each failing statement is on its own so SQL*Plus shows the error and carries on.
-- Nothing is committed: the DEFAULT demo is rolled back, failed statements change nothing.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after 07_load_tables.sql.
SET ECHO ON
SET SQLBLANKLINES ON
SET LINESIZE 220 PAGESIZE 100
SET AUTOCOMMIT OFF
WHENEVER SQLERROR CONTINUE
COLUMN constraint_name FORMAT A46
COLUMN table_name FORMAT A18
COLUMN username FORMAT A22
COLUMN is_active FORMAT A9
COLUMN column_name FORMAT A20
COLUMN data_default FORMAT A20
COLUMN view_name FORMAT A22

PROMPT === 1. PRIMARY KEY: duplicate key in FUEL_TYPE (expect ORA-00001 on PK_FUEL_TYPE) ===
INSERT INTO fuel_type (fuel_type_code, fuel_type_name) VALUES ('DI', 'Diesel again');

PROMPT === 2. UNIQUE: a second fuel type with an existing NAME (expect ORA-00001 on UQ_FUEL_TYPE_FUEL_TYPE_NAME) ===
INSERT INTO fuel_type (fuel_type_code, fuel_type_name) SELECT 'ZZ', fuel_type_name FROM fuel_type WHERE fuel_type_code = 'DI';

PROMPT === 3. FOREIGN KEY: inspection for a vehicle that does not exist (expect ORA-02291 on FK_INSPECTION_VEHICLE) ===
INSERT INTO inspection (dft_test_id, vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, postcode_area)
VALUES (999000001, 999999999, 'NT', 'P', DATE '2023-01-01', 4, 'AB');

PROMPT === 4. CHECK: app_user with a role outside the allowed list (expect ORA-02290 on CK_APP_USER_ROLE) ===
INSERT INTO app_user (username, role) VALUES ('test_bad_role', 'HACKER');

PROMPT === 5. NOT NULL: app_user without a username (expect ORA-01400 on NN_APP_USER_USERNAME) ===
INSERT INTO app_user (username, role) VALUES (NULL, 'BUYER');

PROMPT === 6. DEFAULT applied: is_active, created_at and status are not given, the defaults fill them ===
SELECT column_name, data_default FROM user_tab_columns
 WHERE (table_name = 'APP_USER' AND column_name = 'IS_ACTIVE') OR (table_name = 'INSPECTION' AND column_name IN ('STATUS','CREATED_AT'))
    OR (table_name = 'FAILURE_ITEM' AND column_name = 'IS_DANGEROUS') OR (table_name = 'ODOMETER_ALERT' AND column_name IN ('STATUS','CREATED_AT'))
 ORDER BY table_name, column_name;
INSERT INTO app_user (username, role) VALUES ('demo_default_check', 'BUYER');
SELECT username, role, is_active AS is_active_default_Y FROM app_user WHERE username = 'demo_default_check';
INSERT INTO inspection (dft_test_id, vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, postcode_area)
SELECT 999000002, MIN(vehicle_id), 'NT', 'P', DATE '2023-01-01', 4, 'AB' FROM vehicle;
SELECT dft_test_id, status AS status_default_VERIFIED, TO_CHAR(created_at,'YYYY-MM-DD HH24:MI') AS created_at_default_SYSDATE FROM inspection WHERE dft_test_id = 999000002;
ROLLBACK;
SELECT COUNT(*) AS demo_rows_left_after_rollback FROM app_user WHERE username = 'demo_default_check';
SELECT COUNT(*) AS inspection_rows FROM inspection;

PROMPT === Constraint status listing (all should be ENABLED / VALIDATED; the view's read-only constraint is NOT VALIDATED by design) ===
SELECT constraint_name, constraint_type, table_name, status, validated FROM user_constraints
 WHERE table_name IN (SELECT table_name FROM user_tables) ORDER BY constraint_type, table_name, constraint_name;
SELECT constraint_type, COUNT(*) AS n, SUM(CASE WHEN status = 'ENABLED' AND validated = 'VALIDATED' THEN 1 ELSE 0 END) AS enabled_validated
FROM user_constraints WHERE table_name IN (SELECT table_name FROM user_tables) GROUP BY constraint_type ORDER BY 1;
SELECT constraint_name, constraint_type, table_name AS view_name, status, validated FROM user_constraints WHERE constraint_type IN ('O','V');
