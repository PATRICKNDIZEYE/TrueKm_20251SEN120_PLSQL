-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI Task 6 (SQL injection, report Q6). SEARCH_VEHICLES(make, sort column, max rows): a vehicle search by make name written
--   with dynamic SQL done SAFELY, so the technique can be tested without leaving a vulnerable object in the schema:
--   * VALUES (the make text, the row limit) are BIND variables (:pat, :n) with OPEN ... FOR ... USING: user text is never part of the SQL text;
--   * the only thing that cannot be bound, the ORDER BY column, goes through DBMS_ASSERT.SIMPLE_SQL_NAME and a whitelist of 4 column names;
--   * LIKE wildcards typed by the user (% _ \) are escaped, so the search is a plain "make starts with" match;
--   * input length is limited.
--   The VULNERABLE (concatenated) variant is NOT created here: it only exists as text inside an anonymous block in 05_injection_tests.sql.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET ECHO ON SQLBLANKLINES ON
CREATE OR REPLACE FUNCTION search_vehicles (
  p_make     IN VARCHAR2,
  p_sort_by  IN VARCHAR2 DEFAULT 'MODEL_NAME',
  p_max_rows IN PLS_INTEGER DEFAULT 50
) RETURN SYS_REFCURSOR IS
  c_cols CONSTANT VARCHAR2(200) := ',VEHICLE_ID,MAKE_NAME,MODEL_NAME,FIRST_USE_DATE,';
  v_col  VARCHAR2(30);
  v_pat  VARCHAR2(200);
  v_sql  VARCHAR2(1000);
  v_cur  SYS_REFCURSOR;
BEGIN
  IF p_make IS NULL OR LENGTH(p_make) > 60 THEN
    RAISE_APPLICATION_ERROR(-20010, 'search_vehicles: make must be 1 to 60 characters');
  END IF;
  -- identifier: validated by DBMS_ASSERT (raises ORA-44003 for anything that is not one plain SQL name) AND matched against a whitelist
  v_col := DBMS_ASSERT.SIMPLE_SQL_NAME(UPPER(TRIM(p_sort_by)));
  IF INSTR(c_cols, ',' || v_col || ',') = 0 THEN
    RAISE_APPLICATION_ERROR(-20011, 'search_vehicles: sort column must be one of VEHICLE_ID, MAKE_NAME, MODEL_NAME, FIRST_USE_DATE');
  END IF;
  -- value: wildcards escaped, then passed as a bind (never concatenated)
  v_pat := REPLACE(REPLACE(REPLACE(UPPER(TRIM(p_make)), '\', '\\'), '%', '\%'), '_', '\_') || '%';
  v_sql := 'SELECT v.vehicle_id, mk.make_name, md.model_name, v.first_use_date '
        || 'FROM vehicle v JOIN model md ON md.model_id = v.model_id JOIN make mk ON mk.make_id = md.make_id '
        || 'WHERE UPPER(mk.make_name) LIKE :pat ESCAPE ''\'' '
        || 'ORDER BY ' || v_col || ', 1 FETCH FIRST :n ROWS ONLY';
  OPEN v_cur FOR v_sql USING v_pat, LEAST(GREATEST(NVL(p_max_rows, 50), 1), 500);
  RETURN v_cur;
END search_vehicles;
/
SHOW ERRORS
