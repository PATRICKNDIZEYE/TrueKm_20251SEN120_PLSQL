-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Create the pluggable database c_20251sen120_patrick_tkm_db, open it,
--          save its state (auto-open after CDB restart) and set the EM Express HTTPS port (5520).
-- Run from the repo root as SYSDBA in the CDB root:  sqlplus / as sysdba @database/setup/01_create_pdb.sql
-- Secrets are prompted at run time (never stored in the repo).
-- Re-runnable: skips creation if the PDB already exists.
-- FILE_NAME_CONVERT is used because this CDB has no db_create_file_dest set.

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
SPOOL screenshots/phase3_01_output.txt

PROMPT Run date:
SELECT TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS run_date, SYS_CONTEXT('USERENV','CON_NAME') AS con_name FROM dual;

-- Password of the PDB's own local admin user (pdbadmin_tkm); not the project admin (see 02).
ACCEPT pdb_admin_pwd CHAR PROMPT 'Password for PDB local admin user pdbadmin_tkm: ' HIDE

DECLARE
  v_cnt NUMBER;
BEGIN
  SELECT COUNT(*) INTO v_cnt FROM v$pdbs WHERE name = 'C_20251SEN120_PATRICK_TKM_DB';
  IF v_cnt = 0 THEN
    EXECUTE IMMEDIATE 'CREATE PLUGGABLE DATABASE c_20251sen120_patrick_tkm_db '
      || 'ADMIN USER pdbadmin_tkm IDENTIFIED BY "&&pdb_admin_pwd" '
      || 'FILE_NAME_CONVERT = (''/opt/oracle/oradata/XE/pdbseed/'', ''/opt/oracle/oradata/XE/c_20251sen120_patrick_tkm_db/'')';
    DBMS_OUTPUT.PUT_LINE('PDB created.');
  ELSE
    DBMS_OUTPUT.PUT_LINE('PDB already exists - creation skipped.');
  END IF;
END;
/

-- Open the PDB (only if not already open) and save its state.
DECLARE
  v_mode VARCHAR2(20);
BEGIN
  SELECT open_mode INTO v_mode FROM v$pdbs WHERE name = 'C_20251SEN120_PATRICK_TKM_DB';
  IF v_mode = 'MOUNTED' THEN
    EXECUTE IMMEDIATE 'ALTER PLUGGABLE DATABASE c_20251sen120_patrick_tkm_db OPEN';
  END IF;
END;
/
ALTER PLUGGABLE DATABASE c_20251sen120_patrick_tkm_db SAVE STATE;

-- EM Express: HTTPS port 5520 for this PDB (55 + last two digits of the student ID 20251SEN120 -> 20).
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
EXEC DBMS_XDB_CONFIG.SETHTTPSPORT(5520);
SELECT DBMS_XDB_CONFIG.GETHTTPSPORT AS em_https_port FROM dual;
ALTER SESSION SET CONTAINER = CDB$ROOT;

SELECT name, open_mode FROM v$pdbs ORDER BY con_id;
SELECT con_name, state FROM dba_pdb_saved_states;

SPOOL OFF
