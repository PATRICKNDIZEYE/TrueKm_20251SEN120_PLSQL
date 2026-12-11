-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Window functions RANK and DENSE_RANK. Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- BUSINESS QUESTION: Which makes have the highest share of flagged (lower-than-previous) readings, compared with their
-- test failure rate? Only makes with at least 50 inspections are ranked, so a single alert on a rare make does not dominate.
SET ECHO ON LINESIZE 220 PAGESIZE 100
COLUMN make_name FORMAT A20

SELECT make_name, inspections, flagged, ROUND(100 * flagged / inspections, 2) AS flagged_pct, failed, ROUND(100 * failed / inspections, 1) AS failed_pct,
       RANK() OVER (ORDER BY flagged / inspections DESC) AS alert_rank,
       DENSE_RANK() OVER (ORDER BY failed / inspections DESC) AS failure_rank
FROM  (SELECT mk.make_name, COUNT(*) AS inspections,
              SUM(CASE WHEN i.status = 'FLAGGED' THEN 1 ELSE 0 END) AS flagged,
              SUM(CASE WHEN i.test_outcome_code = 'F' THEN 1 ELSE 0 END) AS failed
       FROM   inspection i
       JOIN   vehicle v ON v.vehicle_id = i.vehicle_id
       JOIN   model md ON md.model_id = v.model_id
       JOIN   make mk ON mk.make_id = md.make_id
       GROUP  BY mk.make_name
       HAVING COUNT(*) >= 50)
ORDER  BY alert_rank, failure_rank
FETCH FIRST 12 ROWS ONLY;
-- RESULT EXPLAINED: RANK gives the same position to equal rates and leaves a gap afterwards (five makes share rank 8 with 0 alerts); DENSE_RANK
-- on the failure rate leaves no gaps. SKODA (0.95%), MINI (0.93%) and NISSAN (0.79%) have the highest share of flagged readings. The two
-- rankings disagree: VOLVO has the worst failure rate (20.6%, failure rank 1) but no alert, so failing tests and odometer fraud are different problems.
-- Caution: each make has only 0-3 alerts, so one extra alert would reorder the top of the list.
-- DECISION: do not blacklist a make. Use the list to decide where to sample first when auditing inspection centres (SKODA, MINI, NISSAN),
-- and re-run it as more data arrives; keep failure-rate follow-up (VOLVO, FIAT, CITROEN) as a separate road-safety action.
