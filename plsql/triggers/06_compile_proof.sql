-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Proof that every Phase VI object (and truekm_pkg) is VALID and that no compile error exists for the schema.
-- Run as patrick_admin (USER_ views) inside c_20251sen120_patrick_tkm_db.
SET ECHO ON LINESIZE 200 PAGESIZE 100
COLUMN object_name FORMAT A32
COLUMN trigger_name FORMAT A28
COLUMN table_name FORMAT A16
-- ALL_ views filtered to the current schema, so the same script works as patrick_admin or as SYS with CURRENT_SCHEMA=patrick_admin
SELECT object_name, object_type, status FROM all_objects
 WHERE owner = SYS_CONTEXT('USERENV','CURRENT_SCHEMA')
   AND (object_name IN ('TRUEKM_SECURITY_PKG','TRUEKM_PKG','HOLIDAYS','VW_UPCOMING_MONTH_HOLIDAYS') OR object_name LIKE 'TRG%')
 ORDER BY object_type, object_name;
SELECT trigger_name, table_name, trigger_type, triggering_event, status FROM all_triggers
 WHERE owner = SYS_CONTEXT('USERENV','CURRENT_SCHEMA') ORDER BY table_name;
SELECT COUNT(*) AS compile_errors FROM all_errors WHERE owner = SYS_CONTEXT('USERENV','CURRENT_SCHEMA');
