-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Show the archive log mode and enable ARCHIVELOG on the CDB (LOCAL installation only).
-- Run as SYSDBA:  sqlplus / as sysdba @database/setup/04_archive_log.sql
-- WARNING: restarts the whole CDB (all PDBs). Do NOT run on the shared lab server.
-- One-time script: if the CDB is already in ARCHIVELOG, the ALTER DATABASE ARCHIVELOG step just reports an error and can be ignored.
--
-- WHY ARCHIVELOG IS A CDB-WIDE SETTING, NOT PER-PDB:
--   All PDBs in a CDB share one set of redo logs and one control file, i.e. a single redo
--   stream, and archiving copies that redo stream. A single PDB therefore cannot be switched
--   on its own; the mode is changed at CDB level with SYSDBA while the instance is in MOUNT
--   state, which needs a restart of the whole CDB (every PDB goes down with it).
--
-- Prerequisite (outside SQL, once): mkdir /opt/oracle/oradata/fast_recovery_area (owned by oracle).

SET ECHO ON
SET VERIFY OFF
SET LINESIZE 200
SET TRIMSPOOL ON
COLUMN name FORMAT A32
COLUMN con_name FORMAT A32
SPOOL screenshots/phase3_04_output.txt

SELECT TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS run_date, SYS_CONTEXT('USERENV','CON_NAME') AS con_name FROM dual;
PROMPT PDB reference: c_20251sen120_patrick_tkm_db (archiving applies to the whole CDB)

PROMPT === Mode BEFORE ===
ARCHIVE LOG LIST
SELECT log_mode FROM v$database;
SELECT name, open_mode FROM v$pdbs ORDER BY con_id;

-- Recovery area: this CDB had none configured, so give it one on the data volume (10G; 13G free).
ALTER SYSTEM SET db_recovery_file_dest_size = 10G SCOPE=BOTH;
ALTER SYSTEM SET db_recovery_file_dest = '/opt/oracle/oradata/fast_recovery_area' SCOPE=BOTH;
SELECT name, space_limit/1024/1024 AS limit_mb, space_used/1024/1024 AS used_mb FROM v$recovery_file_dest;

SHUTDOWN IMMEDIATE
STARTUP MOUNT
ALTER DATABASE ARCHIVELOG;
ALTER DATABASE OPEN;

-- Make sure every PDB is open again (saved state normally does this); open any that are still MOUNTED.
BEGIN
  FOR r IN (SELECT name FROM v$pdbs WHERE open_mode = 'MOUNTED') LOOP
    EXECUTE IMMEDIATE 'ALTER PLUGGABLE DATABASE ' || r.name || ' OPEN';
  END LOOP;
END;
/

PROMPT === Mode AFTER ===
ARCHIVE LOG LIST
SELECT log_mode FROM v$database;
SELECT name, open_mode FROM v$pdbs ORDER BY con_id;
SELECT con_name, state FROM dba_pdb_saved_states;

SPOOL OFF
