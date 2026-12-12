#!/bin/bash
# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
# Purpose: run one script of trace/ or security/ as a database user inside the oracle-xe container (docker context colima-oracle).
# Usage:   TKM_PWD=<password> trace/run_trace.sh <db_user> <script.sql> [extra env var name holding another password ...]
# The password is read from the environment and piped on stdin (never on a command line, never in a file or spool).
# The script spools to /tmp inside the container; copy the spool out with: docker cp oracle-xe:/tmp/<file> screenshots/
# TKM_PWD = password of <db_user>. Optional second/third variables (TKM_INSPECTOR_PWD, TKM_BUYER_PWD) are passed through to the container.
set -e
USER_NAME="$1"; SCRIPT="$2"
PDB=c_20251sen120_patrick_tkm_db
{
  echo "SET ECHO OFF"
  echo "CONNECT ${USER_NAME}/\"${TKM_PWD}\"@//localhost:1521/${PDB}"
  echo "SET ECHO ON"
  cat "$SCRIPT"
  echo "EXIT"
} | docker exec -i oracle-xe sqlplus -s /nolog
