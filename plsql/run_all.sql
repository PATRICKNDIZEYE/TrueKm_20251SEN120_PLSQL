-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Build every Phase V object in the order it must be run (paths are relative to the repository root).
-- Run from the repository root as patrick_admin inside c_20251sen120_patrick_tkm_db:  @plsql/run_all.sql
-- Order: 00 support tables -> functions 01-03 -> package spec 04 -> package body 05 -> procedure 06 (uses the package) -> 07 compile proof.
SET ECHO ON LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
@plsql/setup/00_support_objects.sql
@plsql/functions/01_is_valid_reading.sql
@plsql/functions/02_count_open_alerts.sql
@plsql/functions/03_avg_miles_per_year.sql
@plsql/packages/04_truekm_pkg_spec.sql
@plsql/packages/05_truekm_pkg_body.sql
@plsql/procedures/06_rescan_history.sql
@plsql/setup/07_compile_proof.sql
