-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Create the PDB admin user patrick_admin and grant it the DBA role (inside the PDB).
-- Run as SYSDBA in the CDB root:  sqlplus / as sysdba @database/setup/02_create_user.sql
-- The lab convention (Phase III brief) is that the password is the student's first name.
-- It is NOT written here: it is prompted at run time (hidden) and never stored in the repo.
-- Default/temporary tablespaces do not exist yet; 03_tablespaces.sql sets them with ALTER USER.
-- Re-runnable: if the user exists, only the password is reset and DBA re-granted.

SET ECHO ON
SET VERIFY OFF
SET SERVEROUTPUT ON
SET LINESIZE 200
SET TRIMSPOOL ON
COLUMN name FORMAT A32
COLUMN con_name FORMAT A32
COLUMN username FORMAT A15
COLUMN grantee FORMAT A15
COLUMN granted_role FORMAT A12
COLUMN account_status FORMAT A10
COLUMN default_tablespace FORMAT A18
COLUMN temporary_tablespace FORMAT A20
SPOOL screenshots/phase3_02_output.txt

SELECT TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS run_date FROM dual;
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS con_name FROM dual;
SET SERVEROUTPUT ON

ACCEPT admin_pwd CHAR PROMPT 'Password for patrick_admin (lab convention: your first name): ' HIDE

DECLARE
  v_cnt NUMBER;
BEGIN
  SELECT COUNT(*) INTO v_cnt FROM dba_users WHERE username = 'PATRICK_ADMIN';
  IF v_cnt = 0 THEN
    EXECUTE IMMEDIATE 'CREATE USER patrick_admin IDENTIFIED BY "&&admin_pwd"';
  ELSE
    EXECUTE IMMEDIATE 'ALTER USER patrick_admin IDENTIFIED BY "&&admin_pwd"';
  END IF;
END;
/
GRANT DBA TO patrick_admin;
GRANT CREATE SESSION TO patrick_admin;

SELECT username, account_status, default_tablespace, temporary_tablespace FROM dba_users WHERE username = 'PATRICK_ADMIN';
SELECT grantee, granted_role FROM dba_role_privs WHERE grantee = 'PATRICK_ADMIN';

SPOOL OFF
