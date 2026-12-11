-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: LOOKUP/aggregate function. Number of OPEN odometer alerts waiting for a compliance officer,
-- for one vehicle, or for all vehicles when p_vehicle_id is NULL.
-- Called from: the compliance dashboard of the Streamlit app and truekm_pkg tests.
-- Errors: -20001 unknown vehicle, -20009 value error, -20099 anything else.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET ECHO ON
SET SQLBLANKLINES ON

CREATE OR REPLACE FUNCTION count_open_alerts (
  p_vehicle_id IN vehicle.vehicle_id%TYPE DEFAULT NULL
) RETURN NUMBER IS
  c_err_unknown_vehicle CONSTANT PLS_INTEGER := -20001;
  c_err_value           CONSTANT PLS_INTEGER := -20009;
  c_err_unexpected      CONSTANT PLS_INTEGER := -20099;
  c_open                CONSTANT odometer_alert.status%TYPE := 'OPEN';
  e_unknown_vehicle     EXCEPTION;
  v_vehicle_id          vehicle.vehicle_id%TYPE;
  v_count               NUMBER;
BEGIN
  IF p_vehicle_id IS NOT NULL THEN
    BEGIN
      SELECT vehicle_id INTO v_vehicle_id FROM vehicle WHERE vehicle_id = p_vehicle_id;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN RAISE e_unknown_vehicle;
    END;
  END IF;

  SELECT COUNT(*) INTO v_count
  FROM   odometer_alert a
  JOIN   inspection i ON i.inspection_id = a.flagged_inspection_id
  WHERE  a.status = c_open
  AND    (p_vehicle_id IS NULL OR i.vehicle_id = p_vehicle_id);
  RETURN v_count;
EXCEPTION
  WHEN e_unknown_vehicle THEN
    RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'count_open_alerts: vehicle ' || p_vehicle_id || ' does not exist');
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'count_open_alerts: no data found');
  WHEN VALUE_ERROR THEN
    RAISE_APPLICATION_ERROR(c_err_value, 'count_open_alerts: bad value for vehicle id');
  WHEN OTHERS THEN
    RAISE_APPLICATION_ERROR(c_err_unexpected, 'count_open_alerts failed: ' || SQLERRM);
END count_open_alerts;
/
SHOW ERRORS
