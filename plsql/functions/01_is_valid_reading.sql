-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: VALIDATION function. 'Y' if an odometer reading is a whole number inside the configured range
-- (TKM_CONFIG MIN_READING..MAX_READING), else 'N'. NULL, negative, fractional and too-large readings are 'N'.
-- Called from: truekm_pkg.record_inspection, the Streamlit form (live check) and the Phase VI trigger.
-- Errors: -20010 setting missing, -20009 setting not numeric, -20099 anything else.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db (after 00_support_objects.sql).
SET ECHO ON
SET SQLBLANKLINES ON

CREATE OR REPLACE FUNCTION is_valid_reading (
  p_reading IN inspection.odometer_reading%TYPE
) RETURN VARCHAR2 IS
  c_err_config     CONSTANT PLS_INTEGER := -20010;
  c_err_value      CONSTANT PLS_INTEGER := -20009;
  c_err_unexpected CONSTANT PLS_INTEGER := -20099;
  v_min            NUMBER;
  v_max            NUMBER;
  v_text           tkm_config.param_value%TYPE;
BEGIN
  SELECT param_value INTO v_text FROM tkm_config WHERE param_name = 'MIN_READING';
  v_min := TO_NUMBER(v_text);
  SELECT param_value INTO v_text FROM tkm_config WHERE param_name = 'MAX_READING';
  v_max := TO_NUMBER(v_text);

  IF p_reading IS NULL OR p_reading <> TRUNC(p_reading)
     OR p_reading < v_min OR p_reading > v_max THEN
    RETURN 'N';
  END IF;
  RETURN 'Y';
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(c_err_config, 'is_valid_reading: MIN_READING or MAX_READING is missing from TKM_CONFIG');
  WHEN VALUE_ERROR THEN
    RAISE_APPLICATION_ERROR(c_err_value, 'is_valid_reading: a reading limit in TKM_CONFIG is not a number');
  WHEN OTHERS THEN
    RAISE_APPLICATION_ERROR(c_err_unexpected, 'is_valid_reading failed: ' || SQLERRM);
END is_valid_reading;
/
SHOW ERRORS
