-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: CALCULATION function. Average miles driven per year by a vehicle = (latest reading - earliest reading)
-- / years between those two tests, using non-ARCHIVED readings only. NULL when there are fewer than two readings
-- or both are on the same day (no period to divide by). Used in the buyer report and to judge a suspicious drop.
-- Errors: -20001 unknown vehicle, -20009 value error, -20099 anything else.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET ECHO ON
SET SQLBLANKLINES ON

CREATE OR REPLACE FUNCTION avg_miles_per_year (
  p_vehicle_id IN vehicle.vehicle_id%TYPE
) RETURN NUMBER IS
  c_err_unknown_vehicle CONSTANT PLS_INTEGER := -20001;
  c_err_value           CONSTANT PLS_INTEGER := -20009;
  c_err_unexpected      CONSTANT PLS_INTEGER := -20099;
  c_archived            CONSTANT inspection.status%TYPE := 'ARCHIVED';
  c_days_per_year       CONSTANT NUMBER := 365.25;      -- calendar constant, not a business rule
  e_unknown_vehicle     EXCEPTION;
  v_vehicle_id          vehicle.vehicle_id%TYPE;
  v_first_reading       inspection.odometer_reading%TYPE;
  v_last_reading        inspection.odometer_reading%TYPE;
  v_first_date          inspection.test_date%TYPE;
  v_last_date           inspection.test_date%TYPE;
  v_readings            NUMBER;
BEGIN
  BEGIN
    SELECT vehicle_id INTO v_vehicle_id FROM vehicle WHERE vehicle_id = p_vehicle_id;
  EXCEPTION
    WHEN NO_DATA_FOUND THEN RAISE e_unknown_vehicle;
  END;

  SELECT COUNT(*),
         MAX(odometer_reading) KEEP (DENSE_RANK FIRST ORDER BY test_date, inspection_id),
         MAX(odometer_reading) KEEP (DENSE_RANK LAST  ORDER BY test_date, inspection_id),
         MIN(test_date), MAX(test_date)
  INTO   v_readings, v_first_reading, v_last_reading, v_first_date, v_last_date
  FROM   inspection
  WHERE  vehicle_id = p_vehicle_id AND odometer_reading IS NOT NULL AND status <> c_archived;

  IF v_readings < 2 OR v_last_date = v_first_date THEN
    RETURN NULL;
  END IF;
  RETURN ROUND((v_last_reading - v_first_reading) / ((v_last_date - v_first_date) / c_days_per_year));
EXCEPTION
  WHEN e_unknown_vehicle THEN
    RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'avg_miles_per_year: vehicle ' || p_vehicle_id || ' does not exist');
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(c_err_unknown_vehicle, 'avg_miles_per_year: no data found');
  WHEN VALUE_ERROR THEN
    RAISE_APPLICATION_ERROR(c_err_value, 'avg_miles_per_year: bad value for vehicle id');
  WHEN OTHERS THEN
    RAISE_APPLICATION_ERROR(c_err_unexpected, 'avg_miles_per_year failed: ' || SQLERRM);
END avg_miles_per_year;
/
SHOW ERRORS
