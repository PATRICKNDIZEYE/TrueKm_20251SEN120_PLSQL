-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Test queries using subqueries (scalar, IN, correlated, EXISTS, inline view, analytic). Run as patrick_admin after the data load.
SET ECHO ON
SET LINESIZE 220 PAGESIZE 60
COLUMN make_name FORMAT A18
COLUMN model_name FORMAT A18

PROMPT === Q11. Scalar subquery: inspections whose reading is above the overall average (first 10) ===
SELECT * FROM (SELECT inspection_id, vehicle_id, odometer_reading FROM inspection
  WHERE odometer_reading > (SELECT AVG(odometer_reading) FROM inspection) ORDER BY odometer_reading DESC) WHERE ROWNUM <= 10;

PROMPT === Q12. IN subquery: vehicles that have at least one FLAGGED inspection ===
SELECT v.vehicle_id, v.dft_vehicle_id, v.colour FROM vehicle v
WHERE v.vehicle_id IN (SELECT vehicle_id FROM inspection WHERE status = 'FLAGGED') ORDER BY v.vehicle_id;

PROMPT === Q13. NOT EXISTS: tests that failed but have no recorded failure item ===
SELECT COUNT(*) AS failed_tests_without_items FROM inspection i
WHERE i.test_outcome_code = 'F' AND NOT EXISTS (SELECT 1 FROM failure_item f WHERE f.inspection_id = i.inspection_id);

PROMPT === Q14. Correlated subquery: each vehicle's most recent reading (first 10 vehicles) ===
SELECT * FROM (SELECT i.vehicle_id, i.test_date, i.odometer_reading FROM inspection i
  WHERE i.test_date = (SELECT MAX(i2.test_date) FROM inspection i2 WHERE i2.vehicle_id = i.vehicle_id) AND i.odometer_reading IS NOT NULL ORDER BY i.vehicle_id) WHERE ROWNUM <= 10;

PROMPT === Q15. Inline view: makes whose average reading is above the average of all makes ===
SELECT m.make_name, m.avg_reading FROM (
  SELECT mk.make_name, ROUND(AVG(i.odometer_reading)) AS avg_reading FROM inspection i JOIN vehicle v ON v.vehicle_id = i.vehicle_id
  JOIN model md ON md.model_id = v.model_id JOIN make mk ON mk.make_id = md.make_id GROUP BY mk.make_name) m
WHERE m.avg_reading > (SELECT AVG(odometer_reading) FROM inspection) ORDER BY m.avg_reading DESC;

PROMPT === Q16. Analytic function: readings that went down compared with the previous reading of the same vehicle ===
SELECT vehicle_id, test_date, previous_reading, odometer_reading FROM (
  SELECT vehicle_id, test_date, odometer_reading, LAG(odometer_reading) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) AS previous_reading FROM inspection)
WHERE odometer_reading < previous_reading ORDER BY vehicle_id, test_date;
