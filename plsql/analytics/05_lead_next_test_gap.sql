-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Window function LEAD. Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- BUSINESS QUESTION: For each test, when is the NEXT test of the same vehicle, how long is the gap, and how many miles
-- were driven in it? Which are the longest gaps (where a rollback has the most room to hide)?
SET ECHO ON LINESIZE 220 PAGESIZE 100

SELECT vehicle_id, test_date, next_test_date, gap_days, odometer_reading, next_reading, next_reading - odometer_reading AS miles_in_gap,
       ROUND((next_reading - odometer_reading) / (gap_days / 365.25)) AS miles_per_year
FROM  (SELECT vehicle_id, test_date, odometer_reading,
              LEAD(test_date) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) AS next_test_date,
              LEAD(odometer_reading) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) AS next_reading,
              LEAD(test_date) OVER (PARTITION BY vehicle_id ORDER BY test_date, inspection_id) - test_date AS gap_days
       FROM   inspection WHERE odometer_reading IS NOT NULL AND status <> 'ARCHIVED')
WHERE  gap_days > 0 AND next_reading IS NOT NULL
ORDER  BY gap_days DESC, vehicle_id
FETCH FIRST 10 ROWS ONLY;
-- RESULT EXPLAINED: LEAD brings the next test of the same vehicle onto the current row. The ten longest gaps are 538 to 671 days (18-22 months),
-- although the dataset is built from yearly tests, so these vehicles missed a test. Vehicle 7671 drove only 752 miles a year over 671 days (unusually
-- low for a car at 51,852 miles), vehicle 6562 drove 21,383 miles a year (unusually high).
-- DECISION: a rollback can hide inside a long gap and is only visible at the next test, so send overdue-test reminders and put long-gap vehicles
-- with implausible miles per year (very low or very high) on the list for an extra check at their next inspection.
