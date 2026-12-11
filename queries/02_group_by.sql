-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Test queries using GROUP BY, HAVING and aggregates. Run as patrick_admin in the PDB after the data load.
SET ECHO ON
SET LINESIZE 220 PAGESIZE 60
COLUMN make_name FORMAT A18
COLUMN rfr_desc FORMAT A60
COLUMN fuel_type_name FORMAT A24

PROMPT === Q6. Inspections, average and maximum odometer reading per make (top 10 by number of inspections) ===
SELECT * FROM (
  SELECT mk.make_name, COUNT(*) AS inspections, ROUND(AVG(i.odometer_reading)) AS avg_reading, MAX(i.odometer_reading) AS max_reading
  FROM inspection i JOIN vehicle v ON v.vehicle_id = i.vehicle_id JOIN model md ON md.model_id = v.model_id JOIN make mk ON mk.make_id = md.make_id
  GROUP BY mk.make_name ORDER BY inspections DESC) WHERE ROWNUM <= 10;

PROMPT === Q7. Pass/fail by test year and test type (GROUP BY two columns) ===
SELECT EXTRACT(YEAR FROM test_date) AS test_year, test_type_code, COUNT(*) AS tests,
       SUM(CASE WHEN test_outcome_code IN ('P','PRS') THEN 1 ELSE 0 END) AS passed, SUM(CASE WHEN test_outcome_code = 'F' THEN 1 ELSE 0 END) AS failed
FROM inspection GROUP BY EXTRACT(YEAR FROM test_date), test_type_code ORDER BY 1, 2;

PROMPT === Q8. HAVING: vehicles tested 5 or more times ===
SELECT vehicle_id, COUNT(*) AS tests, MIN(test_date) AS first_test, MAX(test_date) AS last_test FROM inspection
GROUP BY vehicle_id HAVING COUNT(*) >= 5 ORDER BY tests DESC, vehicle_id;

PROMPT === Q9. Most common failure reasons (top 10) ===
SELECT * FROM (
  SELECT r.rfr_id, r.deficiency_category, r.rfr_desc, COUNT(*) AS times_recorded
  FROM failure_item f JOIN rejection_reason r ON r.rfr_id = f.rfr_id GROUP BY r.rfr_id, r.deficiency_category, r.rfr_desc ORDER BY times_recorded DESC) WHERE ROWNUM <= 10;

PROMPT === Q10. Vehicles per fuel type ===
SELECT ft.fuel_type_name, COUNT(*) AS vehicles FROM vehicle v JOIN fuel_type ft ON ft.fuel_type_code = v.fuel_type_code GROUP BY ft.fuel_type_name ORDER BY vehicles DESC;
