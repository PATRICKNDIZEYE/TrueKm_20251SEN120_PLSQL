#!/bin/sh
# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
# Runs 00-04 plus the verification queries in the PDB and spools the result to screenshots/phase4_ddl_output.txt.
# Password is read at run time (hidden) and never stored. Run from the repo root: sh database/ddl/run_all.sh
printf 'Password for patrick_admin: '; stty -echo; read TKM_PWD; stty echo; echo
{
cat <<'H'
SET ECHO ON LINESIZE 200 PAGESIZE 200 TRIMSPOOL ON SERVEROUTPUT ON VERIFY OFF
SPOOL /tmp/phase4_ddl_output.txt
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb_name, USER AS db_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS run_date FROM dual;
H
for f in 00_drop_all 01_create_tables 02_constraints 03_indexes 04_views 05_verify_ddl; do grep -v '^SET ECHO ON$' database/ddl/$f.sql; done
echo 'SPOOL OFF'
echo 'EXIT'
} | docker --context colima-oracle exec -i oracle-xe sqlplus -s -L "patrick_admin/${TKM_PWD}@//localhost:1521/c_20251sen120_patrick_tkm_db"
docker --context colima-oracle cp oracle-xe:/tmp/phase4_ddl_output.txt screenshots/phase4_ddl_output.txt
