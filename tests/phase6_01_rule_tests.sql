-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI tests of the weekday/holiday rule, driven by the TEST CLOCK (truekm_security_pkg.set_test_clock) so every case
-- can be shown on any real day. Required tests: (1) INSERT/UPDATE/DELETE on a weekday denied with message, (2) INSERT on a weekend
-- allowed, (3) INSERT on a holiday denied, (4) every attempt in AUDIT_LOG with the user name, even after ROLLBACK, (5) clear messages,
-- (6) the rule also blocks truekm_pkg.record_inspection. A TEST-ONLY holiday row is inserted and rolled back (never seeded).
-- All data changes are rolled back; AUDIT_LOG rows are kept as evidence. The clock is cleared at the end.
-- Run inside c_20251sen120_patrick_tkm_db as patrick_admin (or SYS with CURRENT_SCHEMA=patrick_admin).
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 220 SQLBLANKLINES ON
COLUMN first_id NEW_VALUE first_audit_id NOPRINT
SELECT NVL(MAX(audit_id),0) AS first_id FROM audit_log;
PROMPT ==== Counts before the tests
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows FROM dual;

DECLARE
  c_ins CONSTANT VARCHAR2(400) := 'INSERT INTO inspection (vehicle_id,test_type_code,test_outcome_code,test_date,test_class_id,odometer_reading,postcode_area,status,recorded_by_user_id) '
    || 'SELECT vehicle_id,test_type_code,test_outcome_code,test_date,test_class_id,odometer_reading,postcode_area,status,recorded_by_user_id FROM inspection WHERE inspection_id = (SELECT MIN(inspection_id) FROM inspection)';
  c_upd CONSTANT VARCHAR2(200) := 'UPDATE inspection SET status = status WHERE inspection_id = (SELECT MIN(inspection_id) FROM inspection)';
  c_del CONSTANT VARCHAR2(200) := 'DELETE FROM inspection WHERE inspection_id = -1';
  c_veh_upd CONSTANT VARCHAR2(200) := 'UPDATE vehicle SET colour = colour WHERE vehicle_id = (SELECT MIN(vehicle_id) FROM vehicle)';
  c_alr_upd CONSTANT VARCHAR2(200) := 'UPDATE odometer_alert SET status = status WHERE alert_id = (SELECT MIN(alert_id) FROM odometer_alert)';
  c_alr_del CONSTANT VARCHAR2(200) := 'DELETE FROM odometer_alert WHERE alert_id = -1';
  c_fi_del  CONSTANT VARCHAR2(200) := 'DELETE FROM failure_item WHERE failure_item_id = -1';
  v_id inspection.inspection_id%TYPE; v_st inspection.status%TYPE; v_veh vehicle.vehicle_id%TYPE;
  PROCEDURE clock(p_date DATE) IS BEGIN truekm_security_pkg.set_test_clock(p_date); END;
  -- runs one statement, prints the outcome (ORA code + message), then rolls the data change back
  PROCEDURE attempt(p_label VARCHAR2, p_sql VARCHAR2) IS
    v_n NUMBER;
  BEGIN
    EXECUTE IMMEDIATE p_sql;
    v_n := SQL%ROWCOUNT;
    DBMS_OUTPUT.PUT_LINE('  ALLOWED  ' || RPAD(p_label, 34) || '-> ' || v_n || ' row(s) changed (rolled back next)');
    ROLLBACK;
  EXCEPTION WHEN OTHERS THEN
    DBMS_OUTPUT.PUT_LINE('  DENIED   ' || RPAD(p_label, 34) || '-> ' || SQLERRM);
    ROLLBACK;
  END;
  PROCEDURE head(p_txt VARCHAR2) IS
  BEGIN
    DBMS_OUTPUT.PUT_LINE(CHR(10) || '--- ' || p_txt || ' | effective date ' || TO_CHAR(truekm_security_pkg.effective_date,'DY YYYY-MM-DD','NLS_DATE_LANGUAGE=ENGLISH')
      || ' | upcoming month starts ' || TO_CHAR(truekm_security_pkg.upcoming_month_start,'YYYY-MM-DD')
      || ' | reason=' || NVL(truekm_security_pkg.restriction_reason,'NULL (allowed)'));
  END;
BEGIN
  DBMS_OUTPUT.PUT_LINE('Real SYSDATE = ' || TO_CHAR(SYSDATE,'DY YYYY-MM-DD HH24:MI','NLS_DATE_LANGUAGE=ENGLISH') || '; DB time zone ' || DBTIMEZONE || '; session time zone ' || SESSIONTIMEZONE);

  clock(DATE '2026-12-14'); head('T1 WEEKDAY (Monday)');
  attempt('INSERT inspection', c_ins);  attempt('UPDATE inspection', c_upd);  attempt('DELETE inspection', c_del);
  attempt('UPDATE vehicle', c_veh_upd);  attempt('UPDATE odometer_alert', c_alr_upd);
  attempt('DELETE odometer_alert', c_alr_del);  attempt('DELETE failure_item', c_fi_del);
  -- Phase V package: the rule must also hold when the application procedure inserts
  SELECT MIN(vehicle_id) INTO v_veh FROM vehicle;
  BEGIN
    truekm_pkg.record_inspection(v_veh, 'NT', 'P', TRUNC(SYSDATE), 4, 5, 'AB', NULL, v_id, v_st);
    DBMS_OUTPUT.PUT_LINE('  ALLOWED  record_inspection -> id ' || v_id);
  EXCEPTION WHEN OTHERS THEN DBMS_OUTPUT.PUT_LINE('  DENIED   ' || RPAD('truekm_pkg.record_inspection', 34) || '-> ' || SQLERRM);
  END;
  ROLLBACK;

  clock(DATE '2026-12-18'); head('T1b WEEKDAY (Friday, last weekday before the weekend)');
  attempt('INSERT inspection', c_ins);

  clock(DATE '2026-10-17'); head('T2 WEEKEND (Saturday, not a holiday)');
  attempt('INSERT inspection', c_ins);  attempt('UPDATE inspection', c_upd);  attempt('UPDATE odometer_alert', c_alr_upd);
  clock(DATE '2026-10-18'); head('T2b WEEKEND (Sunday)');
  attempt('INSERT inspection', c_ins);

  clock(DATE '2026-12-19'); head('T3a WEEKEND: Saturday 19 Dec is NOT a holiday, so allowed even though Jan-2027 has holidays (year boundary)');
  attempt('INSERT inspection', c_ins);  attempt('UPDATE vehicle', c_veh_upd);
  clock(DATE '2026-12-26'); head('T3b HOLIDAY: Saturday 26 Dec = Boxing Day itself (seeded)');
  attempt('INSERT inspection', c_ins);
  clock(DATE '2027-01-02'); head('T3c HOLIDAY: Saturday 2 Jan 2027 = seeded holiday itself');
  attempt('INSERT inspection', c_ins);

  clock(DATE '2027-03-06'); head('T4 Saturday 6 Mar 2027, not a holiday: allowed');
  attempt('INSERT inspection', c_ins);

  -- TEST-ONLY holiday on a Saturday (rolled back, never in the seed): proves the rule reads the HOLIDAYS table
  clock(DATE '2026-11-14'); head('T5 Sat 14 Nov 2026 BEFORE the test-only holiday exists: allowed');
  attempt('INSERT inspection', c_ins);
  INSERT INTO holidays (holiday_date, holiday_name, source) VALUES (DATE '2026-11-14', 'TEST ONLY holiday (rolled back)', 'test script');
  head('T5 with test-only holiday on Sat 14 Nov 2026 (effective date = the holiday date): must be denied');
  attempt('INSERT inspection', c_ins);    -- attempt() rolls back, which also removes the test holiday
  head('T5 after rollback of the test holiday: allowed again');
  attempt('INSERT inspection', c_ins);

  truekm_security_pkg.clear_test_clock;
  DBMS_OUTPUT.PUT_LINE(CHR(10) || 'Clock cleared: effective date = ' || TO_CHAR(truekm_security_pkg.effective_date,'DY YYYY-MM-DD HH24:MI','NLS_DATE_LANGUAGE=ENGLISH'));
END;
/
PROMPT ==== Year-boundary proof (report Q1): upcoming month for 2026-12-19 and 2026-12-31, and the view
SELECT d, TO_CHAR(ADD_MONTHS(TRUNC(d,'MM'),1),'YYYY-MM-DD') AS upcoming_month_start FROM (SELECT DATE '2026-12-19' d FROM dual UNION ALL SELECT DATE '2026-12-31' FROM dual UNION ALL SELECT DATE '2027-01-31' FROM dual);
EXEC truekm_security_pkg.set_test_clock(DATE '2026-12-19')
SET LINESIZE 220
COLUMN holiday_name FORMAT A40
SELECT holiday_date, holiday_name, as_of_date, upcoming_month_start FROM vw_upcoming_month_holidays ORDER BY holiday_date;
EXEC truekm_security_pkg.clear_test_clock

PROMPT ==== AUDIT_LOG rows written by this run (kept after the ROLLBACKs): user, table, operation, result, reason
COLUMN db_user FORMAT A14
COLUMN table_name FORMAT A16
COLUMN detail FORMAT A60
COLUMN record_key FORMAT A14
SELECT audit_id, TO_CHAR(action_date,'YYYY-MM-DD HH24:MI:SS') AS at, db_user, table_name, operation, result, reason, record_key, SUBSTR(detail,1,60) AS detail
  FROM audit_log WHERE audit_id > &first_audit_id ORDER BY audit_id;
SELECT result, reason, COUNT(*) AS attempts FROM audit_log WHERE audit_id > &first_audit_id GROUP BY result, reason ORDER BY result, reason;

PROMPT ==== Counts after the tests (must be 4815 inspections, 11 alerts) and truekm_pkg status
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows,
       (SELECT COUNT(*) FROM holidays WHERE holiday_name LIKE 'TEST%') AS test_holidays_left FROM dual;
SELECT object_name, object_type, status FROM all_objects WHERE owner = 'PATRICK_ADMIN' AND object_name IN ('TRUEKM_PKG','TRUEKM_SECURITY_PKG') ORDER BY 1,2;
