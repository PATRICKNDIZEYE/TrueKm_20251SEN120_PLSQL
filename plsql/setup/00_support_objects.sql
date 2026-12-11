-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase V supporting objects: TKM_CONFIG (thresholds, no hard-coded numbers in code) and TKM_TEST_LOG
-- (expected vs actual of every test). Phase IV tables are NOT touched. Re-runnable (creates only what is missing,
-- and re-sets the default settings).
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET ECHO ON
SET SQLBLANKLINES ON

DECLARE
  PROCEDURE ddl_if_missing(p_sql VARCHAR2) IS
  BEGIN
    EXECUTE IMMEDIATE p_sql;
  EXCEPTION
    WHEN OTHERS THEN
      IF SQLCODE <> -955 THEN RAISE; END IF;   -- ORA-00955: name already used = already created
  END;
BEGIN
  ddl_if_missing('CREATE TABLE tkm_config (
      param_name   VARCHAR2(60)  CONSTRAINT nn_tkm_config_param_name NOT NULL,
      param_value  VARCHAR2(100) CONSTRAINT nn_tkm_config_param_value NOT NULL,
      description  VARCHAR2(200),
      CONSTRAINT pk_tkm_config PRIMARY KEY (param_name) USING INDEX TABLESPACE TKM_IDX
    ) TABLESPACE TKM_DATA');
  ddl_if_missing('CREATE TABLE tkm_test_log (
      test_id     NUMBER(10) GENERATED ALWAYS AS IDENTITY CONSTRAINT nn_tkm_test_log_test_id NOT NULL,
      run_at      DATE DEFAULT SYSDATE CONSTRAINT nn_tkm_test_log_run_at NOT NULL,
      test_group  VARCHAR2(12) CONSTRAINT nn_tkm_test_log_test_group NOT NULL,
      subprogram  VARCHAR2(60) CONSTRAINT nn_tkm_test_log_subprogram NOT NULL,
      test_case   VARCHAR2(200) CONSTRAINT nn_tkm_test_log_test_case NOT NULL,
      expected    VARCHAR2(300),
      actual      VARCHAR2(300),
      result      VARCHAR2(4) CONSTRAINT nn_tkm_test_log_result NOT NULL,
      CONSTRAINT pk_tkm_test_log PRIMARY KEY (test_id) USING INDEX TABLESPACE TKM_IDX,
      CONSTRAINT ck_tkm_test_log_test_group CHECK (test_group IN (''NORMAL'',''EDGE'',''INVALID'',''TRANSACTION'')),
      CONSTRAINT ck_tkm_test_log_result CHECK (result IN (''PASS'',''FAIL''))
    ) TABLESPACE TKM_DATA');
END;
/

MERGE INTO tkm_config c
USING (SELECT 'MIN_READING' AS n, '0' AS v, 'Lowest odometer reading accepted (miles)' AS d FROM dual UNION ALL
       SELECT 'MAX_READING', '999999', 'Highest odometer reading accepted (miles); the column itself allows 8 digits' FROM dual UNION ALL
       SELECT 'BULK_LIMIT', '500', 'Rows per BULK COLLECT ... LIMIT batch in the re-scan job' FROM dual UNION ALL
       SELECT 'PTS_CONFIRMED_FRAUD', '50', 'Risk points per CONFIRMED_FRAUD alert on a vehicle' FROM dual UNION ALL
       SELECT 'PTS_OPEN_ALERT', '25', 'Risk points per OPEN (not yet reviewed) alert' FROM dual UNION ALL
       SELECT 'PTS_CLOSED_TYPO', '5', 'Risk points per alert closed as a typing error' FROM dual UNION ALL
       SELECT 'RISK_SCORE_CAP', '100', 'Highest possible risk score' FROM dual UNION ALL
       SELECT 'RISK_HIGH_MIN', '50', 'Score at or above this = HIGH risk' FROM dual UNION ALL
       SELECT 'RISK_MEDIUM_MIN', '20', 'Score at or above this (and below HIGH) = MEDIUM risk' FROM dual) s
ON (c.param_name = s.n)
WHEN MATCHED THEN UPDATE SET c.param_value = s.v, c.description = s.d
WHEN NOT MATCHED THEN INSERT (param_name, param_value, description) VALUES (s.n, s.v, s.d);
COMMIT;

SELECT param_name, param_value, description FROM tkm_config ORDER BY param_name;
