-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Reporting, summary and protected views for buyers and compliance officers.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.

SET ECHO ON

-- vw_vehicle_history: REPORTING join (vehicle + model + make + fuel + inspection + type + outcome) with the
-- previous reading per vehicle. Created WITH READ ONLY (named ro_vw_vehicle_history): it is the buyer-facing
-- report, so a buyer session must never be able to insert/update/delete inspections through it. (WITH CHECK
-- OPTION would still allow edits to rows that stay visible; READ ONLY blocks all DML.) It omits user and audit data.
CREATE OR REPLACE VIEW vw_vehicle_history AS
SELECT v.vehicle_id, v.dft_vehicle_id, mk.make_name, md.model_name, ft.fuel_type_name, v.first_use_date,
       i.inspection_id, i.test_date, tt.test_type_name, o.outcome_name,
       i.odometer_reading,
       LAG(i.odometer_reading) OVER (PARTITION BY i.vehicle_id ORDER BY i.test_date, i.inspection_id) AS previous_reading,
       i.status
FROM   vehicle v
JOIN   model md        ON md.model_id = v.model_id
JOIN   make mk         ON mk.make_id = md.make_id
JOIN   fuel_type ft    ON ft.fuel_type_code = v.fuel_type_code
JOIN   inspection i    ON i.vehicle_id = v.vehicle_id
JOIN   test_type tt    ON tt.test_type_code = i.test_type_code
JOIN   test_outcome o  ON o.test_outcome_code = i.test_outcome_code
WITH READ ONLY CONSTRAINT ro_vw_vehicle_history;

-- vw_inspections_per_month: SUMMARY (GROUP BY month) - volume, passes/fails, flagged and average reading.
CREATE OR REPLACE VIEW vw_inspections_per_month AS
SELECT TRUNC(i.test_date, 'MM') AS test_month,
       COUNT(*) AS inspections,
       SUM(CASE WHEN i.test_outcome_code IN ('P','PRS') THEN 1 ELSE 0 END) AS passed,
       SUM(CASE WHEN i.test_outcome_code = 'F' THEN 1 ELSE 0 END) AS failed,
       SUM(CASE WHEN i.status = 'FLAGGED' THEN 1 ELSE 0 END) AS flagged,
       ROUND(AVG(i.odometer_reading)) AS avg_odometer
FROM   inspection i
GROUP  BY TRUNC(i.test_date, 'MM');

-- vw_alerts_summary: SUMMARY (GROUP BY alert status) for the compliance dashboard.
CREATE OR REPLACE VIEW vw_alerts_summary AS
SELECT a.status, COUNT(*) AS alerts,
       MIN(a.created_at) AS oldest_alert, MAX(a.created_at) AS newest_alert,
       COUNT(a.reviewed_by_user_id) AS with_reviewer
FROM   odometer_alert a
GROUP  BY a.status;
