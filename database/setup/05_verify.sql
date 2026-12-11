-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Verify Phase III: PDB exists/open/saved state, admin user defaults, tablespaces, archive log mode, date and container.
-- Run from the repo root:  sqlplus /nolog @database/setup/05_verify.sql
-- It connects as patrick_admin to the PDB (proves the admin login works); the password is prompted at run time.
-- Note: v$pdbs and dba_pdb_saved_states are CDB-level views, so the PDB-existence/saved-state
-- queries are shown by a SYSDBA connection first, then the PDB-level checks run as patrick_admin.

SET ECHO ON
SET VERIFY OFF
SET LINESIZE 200
SET TRIMSPOOL ON
SET PAGESIZE 100
COLUMN name FORMAT A32
COLUMN con_name FORMAT A32
COLUMN file_name FORMAT A70
COLUMN tablespace_name FORMAT A12
COLUMN connected_user FORMAT A15
COLUMN sysdate_now FORMAT A19
COLUMN username FORMAT A15
COLUMN grantee FORMAT A15
COLUMN granted_role FORMAT A12
COLUMN default_tablespace FORMAT A18
COLUMN temporary_tablespace FORMAT A20
SPOOL screenshots/phase3_05_output.txt

ACCEPT admin_pwd CHAR PROMPT 'Password for patrick_admin: ' HIDE

PROMPT === 1. PDB exists and is open (as SYSDBA in CDB root) ===
CONNECT / AS SYSDBA
SELECT name, open_mode, restricted FROM v$pdbs ORDER BY con_id;
SELECT con_name, state FROM dba_pdb_saved_states;

PROMPT === 2-6. Checks as patrick_admin inside the PDB ===
CONNECT patrick_admin/"&&admin_pwd"@//localhost:1521/c_20251sen120_patrick_tkm_db
SELECT USER AS connected_user, SYS_CONTEXT('USERENV','CON_NAME') AS con_name, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS sysdate_now FROM dual;

PROMPT === Admin user default and temporary tablespaces ===
SELECT username, default_tablespace, temporary_tablespace FROM dba_users WHERE username = 'PATRICK_ADMIN';
SELECT grantee, granted_role FROM dba_role_privs WHERE grantee = 'PATRICK_ADMIN' AND granted_role = 'DBA';

PROMPT === Tablespaces: size, autoextend, max size, increment (MB) ===
SELECT tablespace_name, file_name, ROUND(bytes/1048576) AS size_mb, autoextensible,
       ROUND(maxbytes/1048576) AS max_mb, ROUND(increment_by*8192/1048576) AS next_mb
  FROM dba_data_files WHERE tablespace_name IN ('TKM_DATA','TKM_IDX')
UNION ALL
SELECT tablespace_name, file_name, ROUND(bytes/1048576), autoextensible,
       ROUND(maxbytes/1048576), ROUND(increment_by*8192/1048576)
  FROM dba_temp_files WHERE tablespace_name = 'TKM_TEMP'
 ORDER BY 1;

PROMPT === Archive log mode (CDB-wide) ===
SELECT log_mode FROM v$database;
-- ARCHIVE LOG LIST needs SYSDBA, so reconnect to the root for it.
CONNECT / AS SYSDBA
ARCHIVE LOG LIST

SPOOL OFF
