-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Window functions NTILE and PERCENT_RANK. Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- BUSINESS QUESTION: How many miles per year does each vehicle drive, which quartile does it fall in, and what are the
-- quartile boundaries? (the same measure as avg_miles_per_year, computed set-based for all vehicles at once)
SET ECHO ON LINESIZE 220 PAGESIZE 100

WITH per_vehicle AS (
  SELECT vehicle_id,
         ROUND((MAX(odometer_reading) KEEP (DENSE_RANK LAST ORDER BY test_date, inspection_id)
              - MAX(odometer_reading) KEEP (DENSE_RANK FIRST ORDER BY test_date, inspection_id))
              / ((MAX(test_date) - MIN(test_date)) / 365.25)) AS miles_per_year
  FROM   inspection
  WHERE  odometer_reading IS NOT NULL AND status <> 'ARCHIVED'
  GROUP  BY vehicle_id
  HAVING COUNT(*) >= 2 AND MAX(test_date) > MIN(test_date)),
ranked AS (
  SELECT vehicle_id, miles_per_year,
         NTILE(4) OVER (ORDER BY miles_per_year) AS quartile,
         PERCENT_RANK() OVER (ORDER BY miles_per_year) AS pct_rank
  FROM   per_vehicle)
SELECT quartile, COUNT(*) AS vehicles, MIN(miles_per_year) AS min_miles_year, ROUND(AVG(miles_per_year)) AS avg_miles_year,
       MAX(miles_per_year) AS max_miles_year, ROUND(MIN(pct_rank), 2) AS pct_rank_from, ROUND(MAX(pct_rank), 2) AS pct_rank_to
FROM   ranked GROUP BY quartile ORDER BY quartile;
-- RESULT EXPLAINED: NTILE(4) cuts the vehicles into four equal groups by miles per year. Quartile cut-offs: about 3,690, 6,375 and 9,905 miles
-- a year; the middle half of the vehicles drives 3,690 to 9,898. Quartile 1 contains every vehicle with a NEGATIVE annual mileage (a net drop between
-- first and last reading, i.e. a rollback or typo suspect); the extreme -18,018,513 is an artefact of a big drop between two tests only days apart.
-- Quartile 4 reaches 55,440 miles a year (a delivery-type vehicle). PERCENT_RANK shows the same cut-offs as 0.25 / 0.50 / 0.75.
-- DECISION: use the quartile cut-offs as the plausibility band for the risk score: a negative value is an automatic review, and a vehicle in
-- quartile 4 deserves the closest look because a high-mileage seller has the biggest reason to roll the odometer back.
