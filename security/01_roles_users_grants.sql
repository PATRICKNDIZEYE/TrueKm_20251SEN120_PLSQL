-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 6 (access control, report Q5). Least privilege with three roles and two demo accounts:
--   truekm_inspector_role  : CREATE SESSION + EXECUTE on truekm_pkg only (record_inspection etc.). NO table privileges: all writes go
--                            through the package, which owns the checks, and through the weekday/holiday triggers.
--   truekm_buyer_role      : CREATE SESSION + SELECT on vw_vehicle_history only (the WITH READ ONLY buyer view; no user or audit data).
--   truekm_compliance_role : CREATE SESSION + EXECUTE on truekm_pkg + SELECT on vw_vehicle_history, vw_alerts_summary and audit_log.
--                            (Created and documented; no database account uses it yet, compliance officers are APP_USER rows.)
--   Users: tkm_inspector (inspector role), tkm_buyer (buyer role). Nobody but the owner has EXECUTE on truekm_security_pkg (the test clock).
-- Passwords are NEVER in this file. They arrive at run time in the SQL*Plus substitution variables insp_pwd and buyer_pwd:
--   interactive:  ACCEPT insp_pwd CHAR PROMPT 'TKM_INSPECTOR password: ' HIDE   (same for buyer_pwd), then @security/01_roles_users_grants.sql
--   scripted:     security/run_security.sh defines them from the environment variables TKM_INSPECTOR_PWD / TKM_BUYER_PWD (stdin only).
-- The statements that contain them run BEFORE the SPOOL starts and with ECHO/VERIFY off, so no spool file can show them.
-- Run as patrick_admin (DBA) inside c_20251sen120_patrick_tkm_db. Re-runnable.
SET ECHO OFF VERIFY OFF TERMOUT ON LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
-- Demo accounts (local users of the PDB). CREATE fails with ORA-01920 when the user exists; ALTER then only resets the password.
-- (No spool is open here.)
WHENEVER SQLERROR CONTINUE
CREATE USER tkm_inspector IDENTIFIED BY "&insp_pwd"  ACCOUNT UNLOCK;
CREATE USER tkm_buyer     IDENTIFIED BY "&buyer_pwd" ACCOUNT UNLOCK;
ALTER USER tkm_inspector IDENTIFIED BY "&insp_pwd"  ACCOUNT UNLOCK;
ALTER USER tkm_buyer     IDENTIFIED BY "&buyer_pwd" ACCOUNT UNLOCK;
UNDEFINE insp_pwd
UNDEFINE buyer_pwd
SET DEFINE OFF
SPOOL /tmp/phase6_security_01_setup.txt
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS sysdate_now FROM dual;
SELECT username, account_status, authentication_type FROM dba_users WHERE username IN ('TKM_INSPECTOR','TKM_BUYER') ORDER BY username;
SET ECHO ON

-- Roles (drop first so the script can be run again)
DECLARE
  PROCEDURE drop_role(p VARCHAR2) IS BEGIN EXECUTE IMMEDIATE 'DROP ROLE ' || DBMS_ASSERT.SIMPLE_SQL_NAME(p); EXCEPTION WHEN OTHERS THEN IF SQLCODE <> -1919 THEN RAISE; END IF; END;
BEGIN drop_role('TRUEKM_INSPECTOR_ROLE'); drop_role('TRUEKM_BUYER_ROLE'); drop_role('TRUEKM_COMPLIANCE_ROLE'); END;
/
CREATE ROLE truekm_inspector_role;
CREATE ROLE truekm_buyer_role;
CREATE ROLE truekm_compliance_role;

GRANT CREATE SESSION TO truekm_inspector_role;
GRANT EXECUTE ON patrick_admin.truekm_pkg TO truekm_inspector_role;

GRANT CREATE SESSION TO truekm_buyer_role;
GRANT SELECT ON patrick_admin.vw_vehicle_history TO truekm_buyer_role;

GRANT CREATE SESSION TO truekm_compliance_role;
GRANT EXECUTE ON patrick_admin.truekm_pkg TO truekm_compliance_role;
GRANT SELECT ON patrick_admin.vw_vehicle_history TO truekm_compliance_role;
GRANT SELECT ON patrick_admin.vw_alerts_summary  TO truekm_compliance_role;
GRANT SELECT ON patrick_admin.audit_log          TO truekm_compliance_role;

WHENEVER SQLERROR EXIT FAILURE
GRANT truekm_inspector_role TO tkm_inspector;
GRANT truekm_buyer_role     TO tkm_buyer;
ALTER USER tkm_inspector DEFAULT ROLE truekm_inspector_role;
ALTER USER tkm_buyer     DEFAULT ROLE truekm_buyer_role;
-- Creating a role grants it to its creator; the owner does not need the demo roles, so remove them to keep the picture clean.
REVOKE truekm_inspector_role, truekm_buyer_role, truekm_compliance_role FROM patrick_admin;

PROMPT ==== Roles and who has them
COLUMN grantee FORMAT A26
COLUMN granted_role FORMAT A26
SELECT grantee, granted_role FROM dba_role_privs WHERE granted_role LIKE 'TRUEKM%' OR grantee IN ('TKM_INSPECTOR','TKM_BUYER') ORDER BY grantee, granted_role;
PROMPT ==== Object privileges held by the three roles
COLUMN privilege FORMAT A16
COLUMN table_name FORMAT A22
COLUMN owner FORMAT A14
SELECT grantee, privilege, owner, table_name FROM dba_tab_privs WHERE grantee LIKE 'TRUEKM%ROLE' ORDER BY grantee, table_name, privilege;
SELECT grantee, privilege FROM dba_sys_privs WHERE grantee LIKE 'TRUEKM%ROLE' ORDER BY grantee;
PROMPT ==== EXECUTE on the test clock package (truekm_security_pkg): must list nobody except the owner
SELECT grantee, privilege FROM dba_tab_privs WHERE table_name = 'TRUEKM_SECURITY_PKG';
SPOOL OFF
