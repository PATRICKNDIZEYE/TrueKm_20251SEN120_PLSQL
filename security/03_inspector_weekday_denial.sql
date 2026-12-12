-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 6 / Q5 + Q7: show that the weekday and holiday rule also DENIES the restricted account TKM_INSPECTOR, and that the
--   attempt is logged with that user name in AUDIT_LOG (autonomous transaction).
-- HOW THE DATE IS SIMULATED. The package test clock (truekm_security_pkg.set_test_clock) is a SESSION variable of the package and is granted to
--   nobody, so TKM_INSPECTOR can neither call it nor inherit one from another session (shown in 02_access_tests.sql, B3). The package is NOT
--   changed. The mechanism that exists for a different user's session is the Oracle initialisation parameter FIXED_DATE, which freezes SYSDATE for
--   the whole PDB; only SYS can set it. This script sets it to Monday 14-Dec-2026 10:00 (and then to Saturday 26-Dec-2026 = Boxing Day, a holiday),
--   runs the inspector's call, and ALWAYS sets FIXED_DATE back to NONE (also at the end of the run and by security/run_security.sh).
--   Side effect to know: the AUDIT_LOG rows made during those seconds carry the frozen date (14-Dec-2026 / 26-Dec-2026) in ACTION_DATE.
-- Needs insp_pwd (defined by security/run_security.sh from the environment; never stored). Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- Data must end at INSPECTION 4,815 / ODOMETER_ALERT 11 (the denied statements change nothing).
SET ECHO OFF VERIFY OFF DEFINE ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
COLUMN veh NEW_VALUE veh NOPRINT
SELECT MIN(vehicle_id) AS veh FROM (SELECT vehicle_id FROM patrick_admin.inspection WHERE status <> 'ARCHIVED' GROUP BY vehicle_id HAVING MIN(odometer_reading) > 1000 ORDER BY vehicle_id) WHERE ROWNUM = 1;
SPOOL /tmp/phase6_security_03_inspector_weekday_denial.txt
COLUMN pdb FORMAT A30
COLUMN session_user FORMAT A16
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows, (SELECT MAX(audit_id) FROM audit_log) AS last_audit_id FROM dual;
COLUMN last_audit_id NEW_VALUE last_audit_id NOPRINT
SELECT MAX(audit_id) AS last_audit_id FROM audit_log;
WHENEVER SQLERROR CONTINUE

PROMPT
PROMPT ################ SYS freezes SYSDATE of the PDB at Monday 14-Dec-2026 10:00 (weekday)
SET ECHO OFF
CONNECT / AS SYSDBA
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
SET ECHO ON
ALTER SYSTEM SET fixed_date = '2026-12-14-10:00:00';
SELECT TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;

PROMPT ################ TKM_INSPECTOR on a WEEKDAY: DENIED (ORA-20101)
SET ECHO OFF
CONNECT tkm_inspector/"&insp_pwd"@//localhost:1521/c_20251sen120_patrick_tkm_db
SET SERVEROUTPUT ON SIZE UNLIMITED
SET ECHO ON
SELECT SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
DECLARE v_id NUMBER; v_st VARCHAR2(20);
BEGIN
  patrick_admin.truekm_pkg.record_inspection(&veh, 'NT', 'P', TRUNC(SYSDATE), 4, 1, 'AB', NULL, v_id, v_st);
  DBMS_OUTPUT.PUT_LINE('UNEXPECTED: allowed, inspection ' || v_id);
END;
/
ROLLBACK;

PROMPT ################ SYS moves the frozen date to Saturday 26-Dec-2026 (Boxing Day, in HOLIDAYS)
SET ECHO OFF
CONNECT / AS SYSDBA
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
SET ECHO ON
ALTER SYSTEM SET fixed_date = '2026-12-26-10:00:00';
SELECT TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;

PROMPT ################ TKM_INSPECTOR on a HOLIDAY: DENIED (ORA-20102)
SET ECHO OFF
CONNECT tkm_inspector/"&insp_pwd"@//localhost:1521/c_20251sen120_patrick_tkm_db
SET SERVEROUTPUT ON SIZE UNLIMITED
SET ECHO ON
SELECT SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
DECLARE v_id NUMBER; v_st VARCHAR2(20);
BEGIN
  patrick_admin.truekm_pkg.record_inspection(&veh, 'NT', 'P', TRUNC(SYSDATE), 4, 1, 'AB', NULL, v_id, v_st);
  DBMS_OUTPUT.PUT_LINE('UNEXPECTED: allowed, inspection ' || v_id);
END;
/
ROLLBACK;

PROMPT ################ SYS puts FIXED_DATE back to NONE (real clock)
SET ECHO OFF
CONNECT / AS SYSDBA
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
SET ECHO ON
ALTER SYSTEM SET fixed_date = NONE;
SELECT TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now_real, NVL((SELECT value FROM v$parameter WHERE name = 'fixed_date'), '(not set)') AS fixed_date_parameter FROM dual;

PROMPT ################ Audit rows of the two denied attempts (user name TKM_INSPECTOR) and final data
COLUMN db_user FORMAT A14
COLUMN reason FORMAT A8
COLUMN detail FORMAT A50
SELECT audit_id, TO_CHAR(action_date,'YYYY-MM-DD HH24:MI:SS DY') AS action_date, db_user, table_name, operation, result, reason, detail
  FROM patrick_admin.audit_log WHERE audit_id > &last_audit_id ORDER BY audit_id;
SELECT (SELECT COUNT(*) FROM patrick_admin.inspection) AS inspection_rows, (SELECT COUNT(*) FROM patrick_admin.odometer_alert) AS alert_rows FROM dual;
SPOOL OFF
