-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 6 (report Q5): prove the roles. Three sessions in one spool, each starts with PDB, user and SYSDATE.
--   TKM_BUYER     : may read vw_vehicle_history; is BLOCKED from INSERT/UPDATE/DELETE on patrick_admin.inspection (ORA-00942, the table is
--                   invisible to it), from DML through the read-only view (ORA-01031 / ORA-42399), from executing truekm_pkg (PLS-00201 inside
--                   ORA-06550) and from the TEST CLOCK (truekm_security_pkg, ORA-06550).
--   TKM_INSPECTOR : may call truekm_pkg.record_inspection (real date is Saturday -> allowed; then ROLLBACK), is BLOCKED from direct DML on
--                   tables and from the test clock.
--   SYS (reviewer view): roles, users and effective privileges, plus the AUDIT_LOG rows written for TKM_INSPECTOR.
-- Needs the substitution variables insp_pwd and buyer_pwd (security/run_security.sh defines them from the environment; never stored).
-- Run after 01_roles_users_grants.sql as patrick_admin inside c_20251sen120_patrick_tkm_db. Data must end at INSPECTION 4,815 / ODOMETER_ALERT 11.
SET ECHO OFF VERIFY OFF DEFINE ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
COLUMN veh NEW_VALUE veh NOPRINT
SELECT MIN(vehicle_id) AS veh FROM (SELECT vehicle_id FROM patrick_admin.inspection WHERE status <> 'ARCHIVED' GROUP BY vehicle_id HAVING MIN(odometer_reading) > 1000 ORDER BY vehicle_id) WHERE ROWNUM = 1;
SPOOL /tmp/phase6_security_02_access_tests.txt
COLUMN pdb FORMAT A30
COLUMN session_user FORMAT A16
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows FROM dual;
WHENEVER SQLERROR CONTINUE

PROMPT
PROMPT ################ A. TKM_BUYER (role TRUEKM_BUYER_ROLE: SELECT on vw_vehicle_history only)
CONNECT tkm_buyer/"&buyer_pwd"@//localhost:1521/c_20251sen120_patrick_tkm_db
SET ECHO ON
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
PROMPT -- A1. The buyer CAN read the history view (allowed)
SELECT COUNT(*) AS rows_visible_through_view FROM patrick_admin.vw_vehicle_history;
SELECT inspection_id, test_date, odometer_reading, previous_reading, status FROM patrick_admin.vw_vehicle_history WHERE vehicle_id = &veh ORDER BY test_date, inspection_id FETCH FIRST 5 ROWS ONLY;
PROMPT -- A2. INSERT / UPDATE / DELETE on patrick_admin.inspection: BLOCKED
INSERT INTO patrick_admin.inspection (vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, odometer_reading, postcode_area, status) VALUES (&veh, 'NT', 'P', TRUNC(SYSDATE), 4, 5, 'AB', 'VERIFIED');
UPDATE patrick_admin.inspection SET odometer_reading = 1 WHERE vehicle_id = &veh;
DELETE FROM patrick_admin.inspection WHERE vehicle_id = &veh;
PROMPT -- A3. DML through the read-only view: BLOCKED
DELETE FROM patrick_admin.vw_vehicle_history WHERE vehicle_id = &veh;
PROMPT -- A4. Audit data and the other tables are invisible
SELECT COUNT(*) FROM patrick_admin.audit_log;
SELECT COUNT(*) FROM patrick_admin.app_user;
PROMPT -- A5. EXECUTE on the package: BLOCKED
DECLARE v_id NUMBER; v_st VARCHAR2(20); BEGIN patrick_admin.truekm_pkg.record_inspection(&veh, 'NT', 'P', TRUNC(SYSDATE), 4, 1, 'AB', NULL, v_id, v_st); END;
/
PROMPT -- A6. The TEST CLOCK is not available to a buyer: BLOCKED
BEGIN patrick_admin.truekm_security_pkg.set_test_clock(DATE '2026-12-19'); END;
/
ROLLBACK;

PROMPT
PROMPT ################ B. TKM_INSPECTOR (role TRUEKM_INSPECTOR_ROLE: EXECUTE on truekm_pkg only)
SET ECHO OFF
CONNECT tkm_inspector/"&insp_pwd"@//localhost:1521/c_20251sen120_patrick_tkm_db
SET SERVEROUTPUT ON SIZE UNLIMITED
SET ECHO ON
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
PROMPT -- B1. The inspector CAN record an inspection through the package (real date = Saturday, not a holiday: ALLOWED); rolled back after
DECLARE v_id NUMBER; v_st VARCHAR2(20);
BEGIN
  patrick_admin.truekm_pkg.record_inspection(&veh, 'NT', 'P', TRUNC(SYSDATE), 4, 1, 'AB', NULL, v_id, v_st);
  DBMS_OUTPUT.PUT_LINE('record_inspection as ' || SYS_CONTEXT('USERENV','SESSION_USER') || ' -> inspection ' || v_id || ' status ' || v_st || ' (not committed)');
END;
/
ROLLBACK;
PROMPT -- B2. Direct table access is BLOCKED (no table privileges at all)
INSERT INTO patrick_admin.inspection (vehicle_id, test_type_code, test_outcome_code, test_date, test_class_id, odometer_reading, postcode_area, status) VALUES (&veh, 'NT', 'P', TRUNC(SYSDATE), 4, 5, 'AB', 'VERIFIED');
UPDATE patrick_admin.odometer_alert SET status = 'CLOSED_TYPO';
SELECT COUNT(*) FROM patrick_admin.inspection;
PROMPT -- B3. The TEST CLOCK is not available to an inspector: BLOCKED
BEGIN patrick_admin.truekm_security_pkg.set_test_clock(DATE '2026-12-19'); END;
/
ROLLBACK;

PROMPT
PROMPT ################ C. SYS in the PDB (what the reviewer sees)
SET ECHO OFF
CONNECT / AS SYSDBA
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
SET ECHO ON
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
COLUMN role FORMAT A26
COLUMN username FORMAT A16
COLUMN grantee FORMAT A26
COLUMN privilege FORMAT A16
COLUMN owner FORMAT A14
COLUMN table_name FORMAT A22
SELECT role FROM dba_roles WHERE role LIKE 'TRUEKM%' ORDER BY role;
SELECT username, account_status FROM dba_users WHERE username LIKE 'TKM%' ORDER BY username;
PROMPT -- Effective object privileges of TKM_BUYER and TKM_INSPECTOR (direct + through roles) on patrick_admin objects
SELECT u.grantee AS account, p.grantee AS via, p.privilege, p.table_name
  FROM (SELECT username AS grantee, username AS holder FROM dba_users WHERE username IN ('TKM_BUYER','TKM_INSPECTOR')
        UNION ALL SELECT username, granted_role FROM dba_users JOIN dba_role_privs ON grantee = username WHERE username IN ('TKM_BUYER','TKM_INSPECTOR')) u
  JOIN dba_tab_privs p ON p.grantee = u.holder AND p.owner = 'PATRICK_ADMIN'
 ORDER BY u.grantee, p.table_name, p.privilege;
PROMPT -- Direct answer: does the buyer have INSERT on INSPECTION or EXECUTE on TRUEKM_PKG? (0 = no)
SELECT (SELECT COUNT(*) FROM dba_tab_privs WHERE owner='PATRICK_ADMIN' AND table_name='INSPECTION' AND privilege='INSERT' AND grantee IN ('TKM_BUYER','TRUEKM_BUYER_ROLE','PUBLIC')) AS buyer_insert_on_inspection,
       (SELECT COUNT(*) FROM dba_tab_privs WHERE owner='PATRICK_ADMIN' AND table_name='TRUEKM_PKG' AND privilege='EXECUTE' AND grantee IN ('TKM_BUYER','TRUEKM_BUYER_ROLE','PUBLIC')) AS buyer_execute_on_truekm_pkg
  FROM dual;
PROMPT -- Audit rows written for the inspector session (B1), user name = TKM_INSPECTOR
COLUMN db_user FORMAT A14
COLUMN reason FORMAT A8
COLUMN detail FORMAT A60
SELECT audit_id, TO_CHAR(action_date,'YYYY-MM-DD HH24:MI:SS') AS at, db_user, table_name, operation, result, reason, detail
  FROM (SELECT * FROM patrick_admin.audit_log WHERE db_user = 'TKM_INSPECTOR' ORDER BY audit_id DESC) WHERE ROWNUM <= 5 ORDER BY audit_id;
PROMPT -- Data after all tests (must be 4815 / 11)
SELECT (SELECT COUNT(*) FROM patrick_admin.inspection) AS inspection_rows, (SELECT COUNT(*) FROM patrick_admin.odometer_alert) AS alert_rows FROM dual;
SPOOL OFF
