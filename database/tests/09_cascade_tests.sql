-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Show the three delete rules: CASCADE (failure_item), SET NULL (inspection.recorded_by_user_id) and NO ACTION
-- (vehicle, flagged inspection). Everything runs in one transaction and ends with ROLLBACK, so row counts are unchanged.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after 07_load_tables.sql. Safe to re-run.
SET ECHO ON
SET SQLBLANKLINES ON
SET LINESIZE 220 PAGESIZE 100
SET AUTOCOMMIT OFF
WHENEVER SQLERROR CONTINUE
COLUMN delete_rule FORMAT A12
COLUMN constraint_name FORMAT A40
COLUMN table_name FORMAT A16
COLUMN username FORMAT A20

PROMPT === Row counts before ===
SELECT (SELECT COUNT(*) FROM vehicle) vehicles, (SELECT COUNT(*) FROM inspection) inspections, (SELECT COUNT(*) FROM failure_item) failure_items,
       (SELECT COUNT(*) FROM odometer_alert) alerts, (SELECT COUNT(*) FROM app_user) app_users FROM dual;
SELECT table_name, constraint_name, delete_rule FROM user_constraints WHERE constraint_type = 'R' AND delete_rule <> 'NO ACTION' ORDER BY delete_rule, table_name;

PROMPT === 1. ON DELETE CASCADE: delete an inspection, its failure items go with it ===
-- pick an inspection with failure items that is not referenced by an alert
COLUMN pick_id NEW_VALUE pick_id NOPRINT
SELECT MIN(f.inspection_id) AS pick_id FROM failure_item f
 WHERE NOT EXISTS (SELECT 1 FROM odometer_alert a WHERE f.inspection_id IN (a.flagged_inspection_id, a.previous_inspection_id, NVL(a.corrected_inspection_id, -1)));
PROMPT BEFORE: inspection and its failure items
SELECT inspection_id, dft_test_id, test_date, status, (SELECT COUNT(*) FROM failure_item f WHERE f.inspection_id = i.inspection_id) AS failure_items
FROM inspection i WHERE inspection_id = &pick_id;
DELETE FROM inspection WHERE inspection_id = &pick_id;
PROMPT AFTER: inspection gone, failure items gone (CASCADE)
SELECT (SELECT COUNT(*) FROM inspection WHERE inspection_id = &pick_id) AS inspection_rows,
       (SELECT COUNT(*) FROM failure_item WHERE inspection_id = &pick_id) AS failure_item_rows FROM dual;

PROMPT === 2. ON DELETE SET NULL: delete a user who recorded an inspection; the inspection stays, recorded_by becomes NULL ===
INSERT INTO app_user (username, role) VALUES ('demo_temp_inspector', 'INSPECTOR');
UPDATE inspection SET recorded_by_user_id = (SELECT user_id FROM app_user WHERE username = 'demo_temp_inspector')
 WHERE inspection_id = (SELECT MIN(inspection_id) FROM inspection);
PROMPT BEFORE: the inspection points at the user
SELECT i.inspection_id, i.recorded_by_user_id, u.username FROM inspection i JOIN app_user u ON u.user_id = i.recorded_by_user_id;
DELETE FROM app_user WHERE username = 'demo_temp_inspector';
PROMPT AFTER: user deleted, inspection still there with recorded_by_user_id NULL
SELECT inspection_id, recorded_by_user_id, status FROM inspection WHERE inspection_id = (SELECT MIN(inspection_id) FROM inspection);
SELECT COUNT(*) AS temp_user_rows FROM app_user WHERE username = 'demo_temp_inspector';

PROMPT === 3. NO ACTION (restrict): deleting a parent that still has children is refused ===
PROMPT 3a. vehicle with inspections (expect ORA-02292 on FK_INSPECTION_VEHICLE)
COLUMN veh_id NEW_VALUE veh_id NOPRINT
SELECT MIN(vehicle_id) AS veh_id FROM inspection;
SELECT vehicle_id, (SELECT COUNT(*) FROM inspection i WHERE i.vehicle_id = v.vehicle_id) AS inspections FROM vehicle v WHERE vehicle_id = &veh_id;
DELETE FROM vehicle WHERE vehicle_id = &veh_id;
SELECT vehicle_id, (SELECT COUNT(*) FROM inspection i WHERE i.vehicle_id = v.vehicle_id) AS inspections_after FROM vehicle v WHERE vehicle_id = &veh_id;
PROMPT 3b. flagged inspection that has an alert (expect ORA-02292 on FK_ODOMETER_ALERT_INSPECTION_FLAGGED)
COLUMN flag_id NEW_VALUE flag_id NOPRINT
SELECT MIN(flagged_inspection_id) AS flag_id FROM odometer_alert;
SELECT inspection_id, status, (SELECT COUNT(*) FROM odometer_alert a WHERE a.flagged_inspection_id = i.inspection_id) AS alerts FROM inspection i WHERE inspection_id = &flag_id;
DELETE FROM inspection WHERE inspection_id = &flag_id;
SELECT inspection_id, status, (SELECT COUNT(*) FROM odometer_alert a WHERE a.flagged_inspection_id = i.inspection_id) AS alerts_after FROM inspection i WHERE inspection_id = &flag_id;

PROMPT === Undo everything ===
ROLLBACK;
PROMPT === Row counts after ROLLBACK (must equal the counts before) ===
SELECT (SELECT COUNT(*) FROM vehicle) vehicles, (SELECT COUNT(*) FROM inspection) inspections, (SELECT COUNT(*) FROM failure_item) failure_items,
       (SELECT COUNT(*) FROM odometer_alert) alerts, (SELECT COUNT(*) FROM app_user) app_users FROM dual;
SELECT inspection_id, recorded_by_user_id FROM inspection WHERE inspection_id = &pick_id;
