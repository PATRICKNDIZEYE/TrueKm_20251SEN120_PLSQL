-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Query each view and show its result. Run as patrick_admin in the PDB after the data load.
SET ECHO ON
SET LINESIZE 220 PAGESIZE 60
COLUMN make_name FORMAT A18
COLUMN model_name FORMAT A18
COLUMN fuel_type_name FORMAT A20
COLUMN test_type_name FORMAT A24
COLUMN outcome_name FORMAT A20

PROMPT === V1. vw_vehicle_history (reporting join, WITH READ ONLY): history of the vehicle with most tests ===
SELECT dft_vehicle_id, make_name, model_name, test_date, test_type_name, outcome_name, odometer_reading, previous_reading, status
FROM vw_vehicle_history WHERE vehicle_id = (SELECT vehicle_id FROM (SELECT vehicle_id FROM inspection GROUP BY vehicle_id ORDER BY COUNT(*) DESC, vehicle_id) WHERE ROWNUM = 1)
ORDER BY test_date, inspection_id;
SELECT COUNT(*) AS rows_in_vw_vehicle_history FROM vw_vehicle_history;
PROMPT The view is read-only: DML through it must fail (expect ORA-01732)
DELETE FROM vw_vehicle_history WHERE ROWNUM = 1;

PROMPT === V2. vw_inspections_per_month (summary) ===
SELECT * FROM vw_inspections_per_month ORDER BY test_month;

PROMPT === V3. vw_alerts_summary (summary of alerts by status) ===
SELECT * FROM vw_alerts_summary;
