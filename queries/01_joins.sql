-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Test queries using joins (inner and outer, multi-table). Run as patrick_admin in the PDB after the data load.
SET ECHO ON
SET LINESIZE 220 PAGESIZE 60
COLUMN make_name FORMAT A18
COLUMN model_name FORMAT A18
COLUMN fuel_type_name FORMAT A22
COLUMN outcome_name FORMAT A22
COLUMN rfr_desc FORMAT A60

PROMPT === Q1. Inner join (6 tables): last 10 inspections with vehicle, make, model, fuel and outcome ===
SELECT * FROM (
  SELECT i.inspection_id, i.test_date, mk.make_name, md.model_name, ft.fuel_type_name, o.outcome_name, i.odometer_reading
  FROM inspection i JOIN vehicle v ON v.vehicle_id = i.vehicle_id JOIN model md ON md.model_id = v.model_id
       JOIN make mk ON mk.make_id = md.make_id JOIN fuel_type ft ON ft.fuel_type_code = v.fuel_type_code
       JOIN test_outcome o ON o.test_outcome_code = i.test_outcome_code
  ORDER BY i.test_date DESC, i.inspection_id DESC) WHERE ROWNUM <= 10;

PROMPT === Q2. Failure items with the reason text and location (junction table, 4 tables) ===
SELECT * FROM (
  SELECT f.inspection_id, f.rfr_type_code, f.is_dangerous, r.deficiency_category, r.rfr_desc, l.lateral, l.longitudinal
  FROM failure_item f JOIN rejection_reason r ON r.rfr_id = f.rfr_id JOIN rfr_location l ON l.location_id = f.location_id
  ORDER BY f.failure_item_id) WHERE ROWNUM <= 10;

PROMPT === Q3. LEFT OUTER JOIN: inspections per outcome, including outcomes with zero inspections ===
SELECT o.test_outcome_code, o.outcome_name, COUNT(i.inspection_id) AS inspections
FROM test_outcome o LEFT JOIN inspection i ON i.test_outcome_code = o.test_outcome_code
GROUP BY o.test_outcome_code, o.outcome_name ORDER BY inspections DESC;

PROMPT === Q4. Odometer alerts: flagged inspection joined to the previous one and the vehicle ===
SELECT a.alert_id, v.dft_vehicle_id, mk.make_name, md.model_name, p.test_date AS previous_date, p.odometer_reading AS previous_reading,
       f.test_date AS flagged_date, f.odometer_reading AS flagged_reading, p.odometer_reading - f.odometer_reading AS drop_miles, a.status
FROM odometer_alert a JOIN inspection f ON f.inspection_id = a.flagged_inspection_id JOIN inspection p ON p.inspection_id = a.previous_inspection_id
     JOIN vehicle v ON v.vehicle_id = f.vehicle_id JOIN model md ON md.model_id = v.model_id JOIN make mk ON mk.make_id = md.make_id
ORDER BY drop_miles DESC;

PROMPT === Q5. Self join: section and item name in the defect catalogue (first 10 children of the root) ===
SELECT c.test_item_id, c.item_name AS item, p.item_name AS parent_item FROM test_item c JOIN test_item p ON p.test_item_id = c.parent_test_item_id
WHERE p.test_item_id = 0 AND ROWNUM <= 10 ORDER BY c.test_item_id;
