-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: SYS-ONLY setup step for the staging load. Creates the DIRECTORY object that points at the raw files
-- copied into the container (/opt/oracle/tkm_raw) and lets patrick_admin read it. Nothing else here needs SYS.
-- Run as SYSDBA:  sqlplus / as sysdba @/tmp/tkm_sql/06_staging_directory_sys.sql   (database/run_phase4_part2.sh does it)
SET ECHO ON
COLUMN pdb_name FORMAT A30
COLUMN directory_name FORMAT A14
COLUMN directory_path FORMAT A30
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb_name, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS run_date FROM dual;
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb_name FROM dual;
CREATE OR REPLACE DIRECTORY tkm_raw_dir AS '/opt/oracle/tkm_raw';
GRANT READ ON DIRECTORY tkm_raw_dir TO patrick_admin;
SELECT directory_name, directory_path FROM dba_directories WHERE directory_name = 'TKM_RAW_DIR';
