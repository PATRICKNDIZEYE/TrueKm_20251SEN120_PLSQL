-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: ONE COMPOUND trigger on INSPECTION (the main business table; also written by truekm_pkg.record_inspection).
-- WHY COMPOUND (report Q2): the rule must be checked ONCE per statement (BEFORE STATEMENT, before any row changes), the affected
-- inspection_ids are COLLECTED per row (AFTER EACH ROW) and ONE audit summary per statement is written in AFTER STATEMENT.
-- With only simple triggers: (a) a row trigger cannot share state with the statement trigger, so the rule would be re-evaluated and
-- re-logged for every row (a 4,815-row load = 4,815 autonomous commits); (b) a row trigger that queries INSPECTION (for the key
-- list, a count or the previous reading) hits ORA-04091 table is mutating; the compound trigger keeps the data in a PL/SQL
-- collection and only touches AUDIT_LOG after the statement, so INSPECTION is never queried while changing.
-- Roles: BEFORE STATEMENT = decide + log DENIED + raise; BEFORE EACH ROW = count rows; AFTER EACH ROW = collect keys;
-- AFTER STATEMENT = write the ALLOWED summary (count + first keys). The only trigger on INSPECTION, so nothing is logged twice.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db, after 03_truekm_security_pkg_body.sql.
SET ECHO ON SQLBLANKLINES ON
CREATE OR REPLACE TRIGGER trg_inspection_compound
FOR INSERT OR UPDATE OR DELETE ON inspection
COMPOUND TRIGGER
  TYPE t_keys IS TABLE OF inspection.inspection_id%TYPE INDEX BY PLS_INTEGER;
  g_keys   t_keys;
  g_rows   PLS_INTEGER;
  g_op     VARCHAR2(10);

  BEFORE STATEMENT IS
  BEGIN
    g_keys.DELETE;
    g_rows := 0;
    g_op := CASE WHEN INSERTING THEN 'INSERT' WHEN UPDATING THEN 'UPDATE' ELSE 'DELETE' END;
    -- denied here: DENIED row is logged autonomously, then ORA-20101/20102 cancels the statement before any row is touched
    IF truekm_security_pkg.restriction_reason IS NOT NULL THEN
      truekm_security_pkg.enforce('INSPECTION', g_op, NULL, 'statement on inspection');
    END IF;
  END BEFORE STATEMENT;

  BEFORE EACH ROW IS
  BEGIN
    g_rows := g_rows + 1;
  END BEFORE EACH ROW;

  AFTER EACH ROW IS
  BEGIN
    g_keys(g_keys.COUNT + 1) := CASE WHEN DELETING THEN :OLD.inspection_id ELSE :NEW.inspection_id END;
  END AFTER EACH ROW;

  AFTER STATEMENT IS
    v_list VARCHAR2(60);
  BEGIN
    FOR i IN 1 .. LEAST(g_keys.COUNT, 5) LOOP
      v_list := v_list || CASE WHEN i > 1 THEN ',' END || g_keys(i);
    END LOOP;
    truekm_security_pkg.log_attempt('INSPECTION', g_op, 'ALLOWED', v_list,
                                    g_rows || ' row(s)' || CASE WHEN g_keys.COUNT > 5 THEN '; first 5 keys shown' END);
    g_keys.DELETE;
  END AFTER STATEMENT;
END trg_inspection_compound;
/
SHOW ERRORS
