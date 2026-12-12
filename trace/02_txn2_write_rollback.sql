-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 5, TRANSACTION 2 (write path): record_inspection (FLAGGED, creates an OPEN alert) + review_alert (CONFIRMED_FRAUD) for
-- 5 vehicles in ONE transaction that is ROLLED BACK at the end. Runs through the compound trigger trg_inspection_compound and the
-- AUTONOMOUS audit logger. Trace file identifier TKM_TXN2. Allowed only on a weekend (real clock): today qualifies. The weekend/weekday
-- check is done first and the script stops if the real date is denied (so no accidental DENIED rows). Data must stay INSPECTION 4,815 / ODOMETER_ALERT 11.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db (password via TKM_PWD in the runner, never in a file).
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON
SPOOL /tmp/phase6_trace_02_txn2.txt
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS') AS sysdate_now FROM dual;
SELECT NVL(truekm_security_pkg.restriction_reason, 'ALLOWED (weekend, not a holiday)') AS rule_today FROM dual;
PROMPT ==== Counts before
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows FROM dual;
ALTER SESSION SET tracefile_identifier = 'TKM_TXN2';
EXEC DBMS_SESSION.SESSION_TRACE_ENABLE(waits => TRUE, binds => TRUE);
DECLARE
  v_id   inspection.inspection_id%TYPE;  v_st inspection.status%TYPE;  v_ast odometer_alert.status%TYPE;
  v_alert odometer_alert.alert_id%TYPE;  v_officer app_user.user_id%TYPE;
  v_in PLS_INTEGER;  v_al PLS_INTEGER;
  v_flagged PLS_INTEGER := 0;  v_done PLS_INTEGER := 0;
  TYPE t_ids IS TABLE OF vehicle.vehicle_id%TYPE;  v_ids t_ids;
BEGIN
  IF truekm_security_pkg.restriction_reason IS NOT NULL THEN
    RAISE_APPLICATION_ERROR(-20999, 'Real date is denied by the rule; run this transaction trace on a weekend.');
  END IF;
  SELECT MIN(user_id) INTO v_officer FROM app_user WHERE role = 'COMPLIANCE_OFFICER';
  -- 5 vehicles that already have a valid reading above 1000 so that reading = 1 is a rollback
  SELECT vehicle_id BULK COLLECT INTO v_ids FROM (SELECT vehicle_id FROM inspection WHERE status <> 'ARCHIVED' GROUP BY vehicle_id HAVING MIN(odometer_reading) > 1000 ORDER BY vehicle_id) WHERE ROWNUM <= 5;
  FOR k IN 1 .. v_ids.COUNT LOOP
    truekm_pkg.record_inspection(v_ids(k), 'NT', 'P', TRUNC(SYSDATE), 4, 1, 'AB', NULL, v_id, v_st);
    v_done := v_done + 1;
    IF v_st = 'FLAGGED' THEN
      v_flagged := v_flagged + 1;
      SELECT alert_id INTO v_alert FROM odometer_alert WHERE flagged_inspection_id = v_id;
      truekm_pkg.review_alert(v_alert, 'CONFIRMED_FRAUD', v_officer, NULL, v_ast);
    END IF;
  END LOOP;
  DBMS_OUTPUT.PUT_LINE('Transaction 2: ' || v_done || ' inspections recorded, ' || v_flagged || ' FLAGGED and reviewed (CONFIRMED_FRAUD), not committed');
  SELECT COUNT(*) INTO v_in FROM inspection;  SELECT COUNT(*) INTO v_al FROM odometer_alert;
  DBMS_OUTPUT.PUT_LINE('Inside the transaction (before ROLLBACK): INSPECTION=' || v_in || ' ODOMETER_ALERT=' || v_al);
END;
/
ROLLBACK;
EXEC DBMS_SESSION.SESSION_TRACE_DISABLE;
PROMPT ==== Trace file of this session
SELECT value AS trace_file FROM v$diag_info WHERE name = 'Default Trace File';
PROMPT ==== Counts after the ROLLBACK (must be 4815 / 11)
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows FROM dual;
SPOOL OFF
