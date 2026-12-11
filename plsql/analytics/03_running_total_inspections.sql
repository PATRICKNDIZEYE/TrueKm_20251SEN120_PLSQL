-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Window functions SUM() OVER (running total) and AVG() OVER (moving average). Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- BUSINESS QUESTION: How many inspections does TrueKm record each month, how fast is the history growing (running total),
-- and is the monthly volume above or below its 3-month moving average?
SET ECHO ON LINESIZE 220 PAGESIZE 100

SELECT TO_CHAR(month_start, 'YYYY-MM') AS month, inspections, flagged,
       SUM(inspections) OVER (ORDER BY month_start) AS running_total,
       ROUND(100 * SUM(inspections) OVER (ORDER BY month_start) / SUM(inspections) OVER (), 1) AS running_pct,
       ROUND(AVG(inspections) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS moving_avg_3m
FROM  (SELECT TRUNC(test_date, 'MM') AS month_start, COUNT(*) AS inspections,
              SUM(CASE WHEN status = 'FLAGGED' THEN 1 ELSE 0 END) AS flagged
       FROM   inspection GROUP BY TRUNC(test_date, 'MM'))
ORDER  BY month_start;
-- RESULT EXPLAINED: the sample holds 4,815 inspections over 24 months (about 200 a month). The running total passes 50% in January 2023 and reaches
-- 100% in December 2023. Volume peaks in autumn 2023 (278 in September, 3-month average 255 in November) and in March. 9 of the 11 flagged readings
-- fall in 2023 (2022 has 2): later tests have more history to compare against, so more drops are found.
-- DECISION: staff the compliance review for the autumn peak (September-November: 766 tests and 4 of the alerts) and size the OPEN-alert queue
-- from the monthly volume; the running total also tells management how long it takes for a vehicle history to become useful to buyers.
