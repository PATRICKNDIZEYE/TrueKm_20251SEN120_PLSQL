-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 6 (report Q6): SQL injection tests against SEARCH_VEHICLES (04_search_vehicles.sql), plus a side-by-side demonstration
--   of what a CONCATENATED query would have returned for the same attack strings. The concatenated version exists only as text in an anonymous
--   block (executed once, never stored), so no vulnerable object is left in the schema.
--   Attacks: (1) ' OR '1'='1 (tautology), (2) x' UNION SELECT ... FROM app_user -- (data theft via UNION), (3) a wildcard %, (4) identifier injection
--   through the sort column, (5) a long input. Expected: the safe function returns 0 extra rows or an error; the concatenated text leaks rows.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db. Read only (nothing to roll back); data stays INSPECTION 4,815 / ODOMETER_ALERT 11.
SET ECHO ON SERVEROUTPUT ON SIZE UNLIMITED LINESIZE 200 PAGESIZE 100 SQLBLANKLINES ON DEFINE OFF
SPOOL /tmp/phase6_injection_01_tests.txt
SELECT SYS_CONTEXT('USERENV','CON_NAME') AS pdb, SYS_CONTEXT('USERENV','SESSION_USER') AS session_user, TO_CHAR(SYSDATE,'YYYY-MM-DD HH24:MI:SS DY') AS sysdate_now FROM dual;
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows, (SELECT COUNT(*) FROM vehicle) AS vehicles FROM dual;

COLUMN text FORMAT A110
COLUMN line FORMAT 999
PROMPT ==== 1. The stored object: it binds the value and asserts the identifier (read its source)
SELECT line, text FROM user_source WHERE name = 'SEARCH_VEHICLES' AND type = 'FUNCTION' AND (UPPER(text) LIKE '%DBMS_ASSERT%' OR UPPER(text) LIKE '%USING%' OR UPPER(text) LIKE '%:PAT%') ORDER BY line;
PROMPT ==== 2. Every stored object that runs dynamic SQL: search_vehicles (binds + DBMS_ASSERT) and the STATIC OPEN FOR in truekm_pkg (PL/SQL variables are bound automatically)
COLUMN name FORMAT A22
COLUMN type FORMAT A14
COLUMN text FORMAT A100
SELECT name, type, line, TRIM(text) AS text FROM user_source WHERE REGEXP_LIKE(UPPER(text), 'EXECUTE +IMMEDIATE|DBMS_SQL|OPEN +[A-Z_]+ +FOR') AND TRIM(text) NOT LIKE '--%' ORDER BY name, line;

DECLARE
  PROCEDURE run_safe (p_label VARCHAR2, p_make VARCHAR2, p_sort VARCHAR2 DEFAULT 'MODEL_NAME') IS
    v_cur SYS_REFCURSOR; v_id NUMBER; v_mk VARCHAR2(200); v_md VARCHAR2(200); v_dt DATE; v_n PLS_INTEGER := 0;
  BEGIN
    v_cur := search_vehicles(p_make, p_sort, 500);
    LOOP FETCH v_cur INTO v_id, v_mk, v_md, v_dt; EXIT WHEN v_cur%NOTFOUND; v_n := v_n + 1;
      IF v_n = 1 THEN DBMS_OUTPUT.PUT_LINE('    first row: ' || v_id || ' / ' || v_mk || ' / ' || v_md); END IF;
    END LOOP; CLOSE v_cur;
    DBMS_OUTPUT.PUT_LINE(RPAD(p_label, 38) || '-> ' || v_n || ' row(s)');
  EXCEPTION WHEN OTHERS THEN
    DBMS_OUTPUT.PUT_LINE(RPAD(p_label, 38) || '-> ERROR ' || SUBSTR(SQLERRM, 1, 150));
  END;
BEGIN
  DBMS_OUTPUT.PUT_LINE('==== 3. SAFE function search_vehicles (bind + DBMS_ASSERT)');
  run_safe('normal: FORD',                     'FORD');
  run_safe('normal: lower case ford',          'ford');
  run_safe('attack 1: '' OR ''1''=''1',        q'[' OR '1'='1]');
  run_safe('attack 2: UNION app_user',         q'[x' UNION SELECT 1, username, role, SYSDATE FROM app_user --]');
  run_safe('attack 1b: '' OR ''1''=''1'' --',   q'[' OR '1'='1' --]');
  run_safe('attack 2b: UNION all_users',       q'[x' UNION SELECT 1,username,'L',SYSDATE FROM all_users --]');
  run_safe('attack 3: wildcard %',             '%');
  run_safe('attack 3b: backslash + underscore', 'F\_RD');
  run_safe('attack 3c: backslash only',        '\');
  run_safe('attack 4: sort=model_name; DROP',  'FORD', 'model_name; DROP TABLE vehicle');
  run_safe('attack 4b: sort subquery',         'FORD', '(SELECT 1 FROM dual)');
  run_safe('attack 4c: sort=password',         'FORD', 'PASSWORD_HASH');
  run_safe('attack 5: 61 characters',          RPAD('A', 61, 'A'));
  run_safe('valid sort column FIRST_USE_DATE', 'FORD', 'first_use_date');
END;
/

PROMPT ==== 4. WHAT A CONCATENATED QUERY WOULD HAVE RETURNED (anonymous block, text only, NOT a stored object)
DECLARE
  v_cur SYS_REFCURSOR; v_a VARCHAR2(200); v_b VARCHAR2(200); v_c VARCHAR2(200);
  PROCEDURE run_unsafe (p_label VARCHAR2, p_make VARCHAR2) IS
    v_sql VARCHAR2(1000); v_n PLS_INTEGER := 0;
  BEGIN
    v_sql := 'SELECT TO_CHAR(v.vehicle_id), mk.make_name, md.model_name FROM vehicle v JOIN model md ON md.model_id = v.model_id '
          || 'JOIN make mk ON mk.make_id = md.make_id WHERE UPPER(mk.make_name) LIKE ''' || UPPER(p_make) || '%''';   -- the mistake: value concatenated
    OPEN v_cur FOR v_sql;
    LOOP FETCH v_cur INTO v_a, v_b, v_c; EXIT WHEN v_cur%NOTFOUND; v_n := v_n + 1;
      IF v_n <= 2 THEN DBMS_OUTPUT.PUT_LINE('    sample row: ' || v_a || ' | ' || v_b || ' | ' || v_c); END IF;
    END LOOP; CLOSE v_cur;
    DBMS_OUTPUT.PUT_LINE(RPAD(p_label, 38) || '-> ' || v_n || ' row(s)');
  EXCEPTION WHEN OTHERS THEN DBMS_OUTPUT.PUT_LINE(RPAD(p_label, 38) || '-> ERROR ' || SUBSTR(SQLERRM, 1, 150));
  END;
BEGIN
  run_unsafe('normal: FORD (concatenated)',    'FORD');
  run_unsafe('attack 1 concatenated (no comment)', q'[' OR '1'='1]');
  run_unsafe('attack 1b concatenated (with --)',   q'[' OR '1'='1' --]');
  run_unsafe('attack 2 concatenated (UNION)',  q'[x' UNION SELECT TO_CHAR(user_id), username, role FROM app_user --]');
END;
/
PROMPT ==== 5. Row counts of the whole vehicle table for comparison (the tautology with a trailing comment returned all of them when concatenated)
SELECT (SELECT COUNT(*) FROM vehicle) AS vehicles, (SELECT COUNT(*) FROM app_user) AS app_users FROM dual;
PROMPT ==== 6. Data unchanged (must be 4815 / 11)
SELECT (SELECT COUNT(*) FROM inspection) AS inspection_rows, (SELECT COUNT(*) FROM odometer_alert) AS alert_rows, (SELECT COUNT(*) FROM vehicle) AS vehicles FROM dual;
SPOOL OFF
