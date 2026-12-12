#!/bin/sh
# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
# Runs Phase IV part 2 in order and spools every run to screenshots/phase4_<nn>_output.txt.
# The password is read at run time (hidden) or taken from the environment variable TKM_PWD; it is never stored in a file.
# Connection details are the container/PDB used in Phase III. Run from the repo root: sh database/run_phase4_part2.sh
set -e
D="docker --context colima-oracle"
CTR=oracle-xe
PDB=c_20251sen120_patrick_tkm_db
if [ -z "$TKM_PWD" ]; then printf 'Password for patrick_admin: '; stty -echo; read TKM_PWD; stty echo; echo; fi

# 1. raw files and scripts into the container (the DIRECTORY reads /opt/oracle/tkm_raw)
$D exec -u root $CTR sh -c 'rm -rf /opt/oracle/tkm_raw /tmp/tkm_sql && mkdir -p /opt/oracle/tkm_raw /tmp/tkm_sql'
$D cp data/raw/mot_test_result_sample.txt $CTR:/opt/oracle/tkm_raw/
$D cp data/raw/mot_test_item_sample.txt   $CTR:/opt/oracle/tkm_raw/
for f in data/raw/lookup/*.csv; do $D cp "$f" $CTR:/opt/oracle/tkm_raw/; done
for f in database/setup/06_staging_directory_sys.sql database/dml/*.sql database/tests/*.sql queries/*.sql; do $D cp "$f" $CTR:/tmp/tkm_sql/; done
$D exec -u root $CTR sh -c 'chmod -R a+rX /opt/oracle/tkm_raw /tmp/tkm_sql; chmod a+w /tmp'

# 2. SYS-only step: DIRECTORY object
$D exec -i $CTR sqlplus / as sysdba <<SQL
SET ECHO ON LINESIZE 200 PAGESIZE 100 TRIMSPOOL ON
SPOOL /tmp/phase4_05a_sys_output.txt
@/tmp/tkm_sql/06_staging_directory_sys.sql
SPOOL OFF
EXIT
SQL
$D cp $CTR:/tmp/phase4_05a_sys_output.txt screenshots/phase4_05a_sys_output.txt

# 3. everything else as patrick_admin. $1 = output number, $2 = script. Password goes in on stdin, not on the command line.
run() {
  { echo "CONNECT patrick_admin/${TKM_PWD}@//localhost:1521/${PDB}"
    echo "SET ECHO ON LINESIZE 220 PAGESIZE 200 TRIMSPOOL ON SERVEROUTPUT ON VERIFY OFF FEEDBACK ON TIMING OFF"
    echo "SPOOL /tmp/phase4_$1_output.txt"
    echo "COLUMN pdb_name FORMAT A30"
    echo "COLUMN db_user FORMAT A15"
    echo "SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb_name, USER AS db_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS run_date FROM dual;"
    echo "@/tmp/tkm_sql/$2"
    echo "SPOOL OFF"
    echo "EXIT"; } | $D exec -i $CTR sqlplus /nolog > /tmp/phase4_run_$1.console 2>&1 || { cat /tmp/phase4_run_$1.console; exit 1; }
  $D cp $CTR:/tmp/phase4_$1_output.txt screenshots/phase4_$1_output.txt
  echo "done $1 $2"
}
run 05 05_staging_load.sql
# independent file line counts (expected: data rows = lines - 1 header), appended to the 05 spool
{ echo; echo "-- wc -l of the raw files inside the container (lines include 1 header line each) --"
  $D exec $CTR sh -c 'cd /opt/oracle/tkm_raw && wc -l *'; } >> screenshots/phase4_05_output.txt
run 06 06_clean.sql
run 07 07_load_tables.sql
run 08 08_constraint_tests.sql
run 09 09_cascade_tests.sql
run 10 10_validation.sql
# queries: one session
cat queries/*.sql > /tmp/phase4_queries_all.sql
$D cp /tmp/phase4_queries_all.sql $CTR:/tmp/tkm_sql/queries_all.sql
run 11 queries_all.sql
rm -f /tmp/phase4_run_*.console /tmp/phase4_queries_all.sql
