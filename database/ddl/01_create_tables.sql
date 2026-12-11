-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Create the 14 TrueKm tables in TKM_DATA, parents before children.
-- Only column definitions, DEFAULTs and named NOT NULLs (nn_<table>_<column>) are here;
-- PK, UNIQUE, CHECK and FK constraints are added by name in 02_constraints.sql.
-- Surrogate keys are identity columns; source (DfT) ids are kept as UNIQUE natural keys.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.

SET ECHO ON

-- 1. Vehicle make (surrogate key: make names are text and get respelled)
CREATE TABLE make (
  make_id     NUMBER(10) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_make_make_id NOT NULL,
  make_name   VARCHAR2(60) CONSTRAINT nn_make_make_name NOT NULL
) TABLESPACE TKM_DATA;

-- 2. Model of one make
CREATE TABLE model (
  model_id    NUMBER(10) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_model_model_id NOT NULL,
  make_id     NUMBER(10) CONSTRAINT nn_model_make_id NOT NULL,
  model_name  VARCHAR2(100) CONSTRAINT nn_model_model_name NOT NULL
) TABLESPACE TKM_DATA;

-- 3. Lookups with stable official codes (natural keys)
CREATE TABLE fuel_type (
  fuel_type_code  VARCHAR2(2) CONSTRAINT nn_fuel_type_fuel_type_code NOT NULL,
  fuel_type_name  VARCHAR2(60) CONSTRAINT nn_fuel_type_fuel_type_name NOT NULL
) TABLESPACE TKM_DATA;

CREATE TABLE test_type (
  test_type_code  VARCHAR2(2) CONSTRAINT nn_test_type_test_type_code NOT NULL,
  test_type_name  VARCHAR2(60) CONSTRAINT nn_test_type_test_type_name NOT NULL
) TABLESPACE TKM_DATA;

CREATE TABLE test_outcome (
  test_outcome_code  VARCHAR2(5) CONSTRAINT nn_test_outcome_test_outcome_code NOT NULL,
  outcome_name       VARCHAR2(60) CONSTRAINT nn_test_outcome_outcome_name NOT NULL
) TABLESPACE TKM_DATA;

CREATE TABLE rfr_location (
  location_id   NUMBER(5) CONSTRAINT nn_rfr_location_location_id NOT NULL,
  lateral       VARCHAR2(30),
  longitudinal  VARCHAR2(30),
  vertical      VARCHAR2(30)
) TABLESPACE TKM_DATA;

-- 4. Defect catalogue (DfT ids kept as natural keys)
CREATE TABLE test_item (
  test_item_id         NUMBER(10) CONSTRAINT nn_test_item_test_item_id NOT NULL,
  parent_test_item_id  NUMBER(10),
  item_name            VARCHAR2(100) CONSTRAINT nn_test_item_item_name NOT NULL,
  section_id           NUMBER(10) CONSTRAINT nn_test_item_section_id NOT NULL
) TABLESPACE TKM_DATA;

CREATE TABLE rejection_reason (
  rfr_id                  NUMBER(10) CONSTRAINT nn_rejection_reason_rfr_id NOT NULL,
  test_item_id            NUMBER(10) CONSTRAINT nn_rejection_reason_test_item_id NOT NULL,
  deficiency_category     VARCHAR2(20) CONSTRAINT nn_rejection_reason_deficiency_category NOT NULL,
  rfr_desc                VARCHAR2(300) CONSTRAINT nn_rejection_reason_rfr_desc NOT NULL,
  inspection_manual_desc  VARCHAR2(600),
  advisory_text           VARCHAR2(300),
  is_minor_item           CHAR(1) CONSTRAINT nn_rejection_reason_is_minor_item NOT NULL,
  has_location_marker     CHAR(1) CONSTRAINT nn_rejection_reason_has_location_marker NOT NULL
) TABLESPACE TKM_DATA;

-- 5. Vehicle (surrogate key; the DfT vehicle_id is kept as dft_vehicle_id, UNIQUE)
CREATE TABLE vehicle (
  vehicle_id         NUMBER(10) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_vehicle_vehicle_id NOT NULL,
  dft_vehicle_id     NUMBER(12),
  model_id           NUMBER(10) CONSTRAINT nn_vehicle_model_id NOT NULL,
  fuel_type_code     VARCHAR2(2) CONSTRAINT nn_vehicle_fuel_type_code NOT NULL,
  colour             VARCHAR2(30) CONSTRAINT nn_vehicle_colour NOT NULL,
  cylinder_capacity  NUMBER(5),
  first_use_date     DATE CONSTRAINT nn_vehicle_first_use_date NOT NULL
) TABLESPACE TKM_DATA;

-- 6. Application users
CREATE TABLE app_user (
  user_id    NUMBER(10) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_app_user_user_id NOT NULL,
  username   VARCHAR2(50) CONSTRAINT nn_app_user_username NOT NULL,
  role       VARCHAR2(20) CONSTRAINT nn_app_user_role NOT NULL,
  is_active  CHAR(1) DEFAULT 'Y' CONSTRAINT nn_app_user_is_active NOT NULL
) TABLESPACE TKM_DATA;

-- 7. Inspection (surrogate key; the DfT test_id is kept as dft_test_id, UNIQUE)
CREATE TABLE inspection (
  inspection_id        NUMBER(12) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_inspection_inspection_id NOT NULL,
  dft_test_id          NUMBER(12),
  vehicle_id           NUMBER(10) CONSTRAINT nn_inspection_vehicle_id NOT NULL,
  test_type_code       VARCHAR2(2) CONSTRAINT nn_inspection_test_type_code NOT NULL,
  test_outcome_code    VARCHAR2(5) CONSTRAINT nn_inspection_test_outcome_code NOT NULL,
  test_date            DATE CONSTRAINT nn_inspection_test_date NOT NULL,
  test_class_id        NUMBER(2) CONSTRAINT nn_inspection_test_class_id NOT NULL,
  odometer_reading     NUMBER(8),
  postcode_area        VARCHAR2(2) CONSTRAINT nn_inspection_postcode_area NOT NULL,
  status               VARCHAR2(10) DEFAULT 'VERIFIED' CONSTRAINT nn_inspection_status NOT NULL,
  recorded_by_user_id  NUMBER(10),
  created_at           DATE DEFAULT SYSDATE CONSTRAINT nn_inspection_created_at NOT NULL
) TABLESPACE TKM_DATA;

-- 8. Junction INSPECTION - REJECTION_REASON (with location)
CREATE TABLE failure_item (
  failure_item_id  NUMBER(12) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_failure_item_failure_item_id NOT NULL,
  inspection_id    NUMBER(12) CONSTRAINT nn_failure_item_inspection_id NOT NULL,
  rfr_id           NUMBER(10) CONSTRAINT nn_failure_item_rfr_id NOT NULL,
  location_id      NUMBER(5) CONSTRAINT nn_failure_item_location_id NOT NULL,
  rfr_type_code    VARCHAR2(1) CONSTRAINT nn_failure_item_rfr_type_code NOT NULL,
  is_dangerous     CHAR(1) DEFAULT 'N' CONSTRAINT nn_failure_item_is_dangerous NOT NULL
) TABLESPACE TKM_DATA;

-- 9. Odometer alert (flagged inspection + previous inspection)
CREATE TABLE odometer_alert (
  alert_id                 NUMBER(10) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_odometer_alert_alert_id NOT NULL,
  flagged_inspection_id    NUMBER(12) CONSTRAINT nn_odometer_alert_flagged_inspection_id NOT NULL,
  previous_inspection_id   NUMBER(12) CONSTRAINT nn_odometer_alert_previous_inspection_id NOT NULL,
  status                   VARCHAR2(15) DEFAULT 'OPEN' CONSTRAINT nn_odometer_alert_status NOT NULL,
  reviewed_by_user_id      NUMBER(10),
  reviewed_at              DATE,
  corrected_inspection_id  NUMBER(12),
  created_at               DATE DEFAULT SYSDATE CONSTRAINT nn_odometer_alert_created_at NOT NULL
) TABLESPACE TKM_DATA;

-- 10. Audit log (append-only)
CREATE TABLE audit_log (
  audit_id     NUMBER(12) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_audit_log_audit_id NOT NULL,
  user_id      NUMBER(10) CONSTRAINT nn_audit_log_user_id NOT NULL,
  action_date  DATE DEFAULT SYSDATE CONSTRAINT nn_audit_log_action_date NOT NULL,
  table_name   VARCHAR2(30) CONSTRAINT nn_audit_log_table_name NOT NULL,
  operation    VARCHAR2(10) CONSTRAINT nn_audit_log_operation NOT NULL,
  result       VARCHAR2(10) CONSTRAINT nn_audit_log_result NOT NULL,
  record_key   VARCHAR2(60),
  detail       VARCHAR2(200)
) TABLESPACE TKM_DATA;
