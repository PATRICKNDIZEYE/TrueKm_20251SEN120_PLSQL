#!/bin/bash
# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
# Purpose: run a security/ script inside the oracle-xe container (docker context colima-oracle) as patrick_admin.
# Usage:   TKM_PWD=<patrick_admin pwd> TKM_INSPECTOR_PWD=<pwd> TKM_BUYER_PWD=<pwd> security/run_security.sh <script.sql>
# All passwords come from the environment and travel on stdin only: the script reads them from the DEFINEd substitution variables insp_pwd / buyer_pwd (the interactive equivalent is ACCEPT ... HIDE). Nothing is written to a file.
set -e
SCRIPT="$1"; PDB=c_20251sen120_patrick_tkm_db
docker cp "$SCRIPT" oracle-xe:/tmp/tkm_sec_script.sql >/dev/null
{
  echo "SET ECHO OFF"
  echo "CONNECT patrick_admin/\"${TKM_PWD}\"@//localhost:1521/${PDB}"
  echo "DEFINE insp_pwd = \"${TKM_INSPECTOR_PWD}\""
  echo "DEFINE buyer_pwd = \"${TKM_BUYER_PWD}\""
  echo "@/tmp/tkm_sec_script.sql"
  echo "EXIT"
} | docker exec -i oracle-xe sqlplus -s /nolog
docker exec oracle-xe rm -f /tmp/tkm_sec_script.sql 2>/dev/null || true
# Safety net: whatever happened above, FIXED_DATE must be NONE again (03_inspector_weekday_denial.sql freezes SYSDATE for a few seconds).
docker exec -i oracle-xe sqlplus -s / as sysdba <<'SQL' | grep -i "fixed_date" || true
ALTER SESSION SET CONTAINER = c_20251sen120_patrick_tkm_db;
ALTER SYSTEM SET fixed_date = NONE;
SQL
