-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Create tkm_data, tkm_idx and tkm_temp in the PDB and make them patrick_admin's defaults/quotas.
-- Run as SYSDBA in the CDB root:  sqlplus / as sysdba @database/setup/03_tablespaces.sql
-- Datafiles are placed explicitly in the PDB folder because this CDB has no db_create_file_dest.
-- Re-runnable: each tablespace is created only if missing.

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
SPOOL screenshots/phase3_03_output.txt

SELECT TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS run_date FROM dual;
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS con_name FROM dual;
SET SERVEROUTPUT ON

DECLARE
  v_dir CONSTANT VARCHAR2(100) := '/opt/oracle/oradata/XE/c_20251sen120_patrick_tkm_db/';
  PROCEDURE ddl_if_missing(p_ts VARCHAR2, p_sql VARCHAR2) IS
    v_cnt NUMBER;
  BEGIN
    SELECT COUNT(*) INTO v_cnt FROM dba_tablespaces WHERE tablespace_name = UPPER(p_ts);
    IF v_cnt = 0 THEN EXECUTE IMMEDIATE p_sql; DBMS_OUTPUT.PUT_LINE(p_ts || ' created.');
    ELSE DBMS_OUTPUT.PUT_LINE(p_ts || ' already exists - skipped.'); END IF;
  END;
BEGIN
  ddl_if_missing('tkm_data', 'CREATE TABLESPACE tkm_data DATAFILE ''' || v_dir || 'tkm_data01.dbf'' SIZE 100M AUTOEXTEND ON NEXT 10M MAXSIZE 1G');
  ddl_if_missing('tkm_idx',  'CREATE TABLESPACE tkm_idx DATAFILE ''' || v_dir || 'tkm_idx01.dbf'' SIZE 50M AUTOEXTEND ON NEXT 10M MAXSIZE 500M');
  ddl_if_missing('tkm_temp', 'CREATE TEMPORARY TABLESPACE tkm_temp TEMPFILE ''' || v_dir || 'tkm_temp01.dbf'' SIZE 50M AUTOEXTEND ON NEXT 10M MAXSIZE 500M');
END;
/

ALTER USER patrick_admin DEFAULT TABLESPACE tkm_data TEMPORARY TABLESPACE tkm_temp
  QUOTA UNLIMITED ON tkm_data QUOTA UNLIMITED ON tkm_idx;

SELECT username, default_tablespace, temporary_tablespace FROM dba_users WHERE username = 'PATRICK_ADMIN';

SPOOL OFF
