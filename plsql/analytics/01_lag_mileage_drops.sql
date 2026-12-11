-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Window function LAG. Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- BUSINESS QUESTION: Which vehicles show a reading LOWER than their previous reading, how big is each drop, and what is
-- the state of its alert? (the core fraud signal of TrueKm)
SET ECHO ON LINESIZE 220 PAGESIZE 100
COLUMN make_name FORMAT A16
COLUMN model_name FORMAT A26
COLUMN alert_status FORMAT A12

SELECT *
FROM  (SELECT i.vehicle_id, mk.make_name, md.model_name, i.inspection_id, i.test_date, i.odometer_reading,
              LAG(i.odometer_reading) OVER (PARTITION BY i.vehicle_id ORDER BY i.test_date, i.inspection_id) AS previous_reading,
              i.odometer_reading - LAG(i.odometer_reading) OVER (PARTITION BY i.vehicle_id ORDER BY i.test_date, i.inspection_id) AS change_miles,
              a.status AS alert_status
       FROM   inspection i
       JOIN   vehicle v ON v.vehicle_id = i.vehicle_id
       JOIN   model md ON md.model_id = v.model_id
       JOIN   make mk ON mk.make_id = md.make_id
       LEFT JOIN odometer_alert a ON a.flagged_inspection_id = i.inspection_id
       WHERE  i.odometer_reading IS NOT NULL AND i.status <> 'ARCHIVED')
WHERE  change_miles < 0
ORDER  BY change_miles;
-- RESULT EXPLAINED: 11 rows = exactly the 11 alerts already in ODOMETER_ALERT, all still OPEN (nothing reviewed yet). The drops are of two kinds:
--   * three huge drops of 93,849 to 110,799 miles (FORD TRANSIT 123,123 -> 12,324; VOLKSWAGEN TRANSPORTER 287,384 -> 178,578; SKODA OCTAVIA
--     120,012 -> 26,163). A typing slip cannot explain a hundred thousand miles, so these look like genuine rollbacks;
--   * tiny drops (FORD TOURNEO CONNECT -1, FORD FIESTA -450, KIA SPORTAGE -3,000) that look like a digit typed wrongly.
-- DECISION: the compliance officer works the OPEN queue from the largest drop down: confirm the top three as CONFIRMED_FRAUD after checking
-- the history, and close the tiny ones as CLOSED_TYPO after asking the inspector for the corrected reading (a new inspection).
