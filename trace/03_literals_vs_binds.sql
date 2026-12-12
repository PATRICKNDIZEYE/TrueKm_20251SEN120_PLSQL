-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 5 (optional contrast): 50 queries with a concatenated LITERAL vs 50 with a BIND variable on the same table.
-- Shows the parse counts in TKPROF (literals: 50 hard parses; bind: 1 parse, 50 executes). Trace file identifier TKM_PARSE. Read only.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db (password via TKM_PWD in the runner).
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
SPOOL /tmp/phase6_trace_03_literals_vs_binds.txt
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS sysdate_now FROM dual;
ALTER SESSION SET tracefile_identifier = 'TKM_PARSE';
EXEC DBMS_SESSION.SESSION_TRACE_ENABLE(waits => TRUE, binds => TRUE);
DECLARE
  TYPE t_ids IS TABLE OF vehicle.vehicle_id%TYPE;  v_ids t_ids;  v_n NUMBER;  v_tot NUMBER := 0;
BEGIN
  SELECT vehicle_id BULK COLLECT INTO v_ids FROM (SELECT vehicle_id FROM vehicle ORDER BY vehicle_id) WHERE ROWNUM <= 50;
  FOR k IN 1 .. v_ids.COUNT LOOP   -- 50 different literals, 50 different SQL texts (anonymous block, not a stored object)
    EXECUTE IMMEDIATE 'SELECT /* LITERAL_TKM */ COUNT(*) FROM inspection WHERE vehicle_id = ' || v_ids(k) INTO v_n;
    v_tot := v_tot + v_n;
  END LOOP;
  DBMS_OUTPUT.PUT_LINE('Literal version: 50 queries, ' || v_tot || ' rows counted');
  v_tot := 0;
  FOR k IN 1 .. v_ids.COUNT LOOP   -- one SQL text, 50 executions
    EXECUTE IMMEDIATE 'SELECT /* BIND_TKM */ COUNT(*) FROM inspection WHERE vehicle_id = :v' INTO v_n USING v_ids(k);
    v_tot := v_tot + v_n;
  END LOOP;
  DBMS_OUTPUT.PUT_LINE('Bind version:    50 queries, ' || v_tot || ' rows counted');
END;
/
EXEC DBMS_SESSION.SESSION_TRACE_DISABLE;
SELECT value AS trace_file FROM v$diag_info WHERE name = 'Default Trace File';
SPOOL OFF
