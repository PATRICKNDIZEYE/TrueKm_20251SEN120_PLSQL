-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Runs the five window-function analyses in order. Run from the repository root as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET ECHO ON LINESIZE 220 PAGESIZE 100
@plsql/analytics/01_lag_mileage_drops.sql
@plsql/analytics/02_rank_makes_alert_rate.sql
@plsql/analytics/03_running_total_inspections.sql
@plsql/analytics/04_ntile_annual_mileage.sql
@plsql/analytics/05_lead_next_test_gap.sql
