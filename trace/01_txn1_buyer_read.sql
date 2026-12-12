-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 5, TRANSACTION 1 (read path): the buyer history report for 20 vehicles through truekm_pkg.vehicle_history_report,
-- then the same report as a bind-variable query on vw_vehicle_history. Traced with DBMS_SESSION.SESSION_TRACE_ENABLE(waits, binds),
-- trace file identifier TKM_TXN1. Read only: nothing to roll back. Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- The runner (trace/run_trace.sh) connects first; the password comes from the TKM_PWD environment variable and is never written down.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
SPOOL /tmp/phase6_trace_01_txn1.txt
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS sysdate_now FROM dual;
ALTER SESSION SET tracefile_identifier = 'TKM_TXN1';
EXEC DBMS_SESSION.SESSION_TRACE_ENABLE(waits => TRUE, binds => TRUE);
DECLARE
  v_cur   SYS_REFCURSOR;  v_score NUMBER;  v_level VARCHAR2(20);
  v_rows  PLS_INTEGER := 0;  v_veh PLS_INTEGER := 0;
  v_insp  PLS_INTEGER;  v_vid vehicle.vehicle_id%TYPE;  v_dummy VARCHAR2(4000);
  TYPE t_ids IS TABLE OF vehicle.vehicle_id%TYPE;  v_ids t_ids;
  rec_cols DBMS_SQL.DESC_TAB;  v_n INTEGER;  v_c INTEGER;
BEGIN
  -- 20 vehicles with the most inspections (the realistic "buyer checks a car with a long history" case)
  SELECT vehicle_id BULK COLLECT INTO v_ids FROM (SELECT vehicle_id FROM inspection GROUP BY vehicle_id ORDER BY COUNT(*) DESC, vehicle_id) WHERE ROWNUM <= 20;
  FOR k IN 1 .. v_ids.COUNT LOOP
    truekm_pkg.vehicle_history_report(v_ids(k), v_cur, v_score, v_level);
    v_c := DBMS_SQL.TO_CURSOR_NUMBER(v_cur);
    DBMS_SQL.DESCRIBE_COLUMNS(v_c, v_n, rec_cols);
    FOR j IN 1 .. v_n LOOP DBMS_SQL.DEFINE_COLUMN(v_c, j, v_dummy, 4000); END LOOP;
    WHILE DBMS_SQL.FETCH_ROWS(v_c) > 0 LOOP v_rows := v_rows + 1; END LOOP;
    DBMS_SQL.CLOSE_CURSOR(v_c);
    v_veh := v_veh + 1;
  END LOOP;
  DBMS_OUTPUT.PUT_LINE('Part A: vehicle_history_report called for ' || v_veh || ' vehicles, ' || v_rows || ' report rows fetched');
  -- Part B: the same read through the buyer view with a BIND variable (one parse, many executes)
  v_rows := 0;
  FOR k IN 1 .. v_ids.COUNT LOOP
    FOR r IN (SELECT inspection_id, test_date, odometer_reading, previous_reading, status FROM vw_vehicle_history WHERE vehicle_id = v_ids(k) ORDER BY test_date, inspection_id) LOOP
      v_rows := v_rows + 1;
    END LOOP;
  END LOOP;
  DBMS_OUTPUT.PUT_LINE('Part B: vw_vehicle_history with a bind variable for ' || v_ids.COUNT || ' vehicles, ' || v_rows || ' rows fetched');
END;
/
EXEC DBMS_SESSION.SESSION_TRACE_DISABLE;
PROMPT ==== Trace file of this session
SELECT value AS trace_file FROM v$diag_info WHERE name = 'Default Trace File';
PROMPT ==== Data check (read only transaction)
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows FROM dual;
SPOOL OFF
