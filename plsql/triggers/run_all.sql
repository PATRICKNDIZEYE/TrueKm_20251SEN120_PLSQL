-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Build every Phase VI part 1 object in order (paths relative to the repository root): @plsql/triggers/run_all.sql
-- Order: 00 alter AUDIT_LOG -> 01 HOLIDAYS -> 02/03 security package -> 04 simple triggers -> 05 compound trigger -> 06 compile proof.
SET ECHO ON LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
@plsql/triggers/00_alter_audit_log.sql
@plsql/triggers/01_holidays.sql
@plsql/triggers/02_truekm_security_pkg_spec.sql
@plsql/triggers/03_truekm_security_pkg_body.sql
@plsql/triggers/04_trg_simple_restrict.sql
@plsql/triggers/05_trg_inspection_compound.sql
@plsql/triggers/06_compile_proof.sql
