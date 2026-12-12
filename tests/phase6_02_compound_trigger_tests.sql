-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI tests of the COMPOUND trigger trg_inspection_compound and of access to the test clock:
-- (1) a statement that changes 3 rows writes ONE audit row listing the keys (not 3), (2) the same statement denied on a weekday writes
-- ONE DENIED row and changes nothing, (3) the compound trigger can run an AFTER STATEMENT audit without ORA-04091,
-- (4) the test-clock procedures are granted to nobody. Data is rolled back; AUDIT_LOG rows kept. Clock cleared at the end.
-- Run inside c_20251sen120_patrick_tkm_db as patrick_admin (or SYS with CURRENT_SCHEMA=patrick_admin).
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 220 SQLBLANKLINES ON
COLUMN first_id NEW_VALUE first_audit_id NOPRINT
SELECT NVL(MAX(audit_id),0) AS first_id FROM audit_log;
SELECT COUNT(*) AS inspection_rows_before FROM inspection;
EXEC truekm_security_pkg.set_test_clock(DATE '2026-10-17')
PROMPT ---- Saturday: UPDATE of 3 inspections -> ONE ALLOWED audit row with the keys
UPDATE inspection SET status = status WHERE inspection_id IN (SELECT inspection_id FROM inspection WHERE ROWNUM <= 3);
ROLLBACK;
PROMPT ---- Weekday: the same UPDATE and a bulk DELETE of 3 rows -> ONE DENIED row each, nothing changed
EXEC truekm_security_pkg.set_test_clock(DATE '2026-12-15')
UPDATE inspection SET status = status WHERE inspection_id IN (SELECT inspection_id FROM inspection WHERE ROWNUM <= 3);
DELETE FROM inspection WHERE inspection_id IN (SELECT inspection_id FROM inspection WHERE ROWNUM <= 3);
ROLLBACK;
EXEC truekm_security_pkg.clear_test_clock
COLUMN db_user FORMAT A10
COLUMN detail FORMAT A50
COLUMN record_key FORMAT A24
SELECT audit_id, db_user, table_name, operation, result, reason, record_key, detail FROM audit_log WHERE audit_id > &first_audit_id AND table_name = 'INSPECTION' ORDER BY audit_id;
SELECT COUNT(*) AS inspection_rows_after FROM inspection;

PROMPT ---- Triggers on INSPECTION (exactly one, COMPOUND) and the rest
COLUMN trigger_name FORMAT A28
COLUMN table_name FORMAT A16
SELECT trigger_name, table_name, trigger_type, triggering_event, status FROM all_triggers
 WHERE owner = SYS_CONTEXT('USERENV','CURRENT_SCHEMA') ORDER BY table_name;

PROMPT ---- Who may call the test-clock procedures? (no grants on the package to anyone but the owner)
COLUMN grantee FORMAT A20
COLUMN privilege FORMAT A12
SELECT COUNT(*) AS grants_on_security_pkg FROM all_tab_privs WHERE table_name = 'TRUEKM_SECURITY_PKG' AND grantor = 'PATRICK_ADMIN' AND grantee <> 'PATRICK_ADMIN';
