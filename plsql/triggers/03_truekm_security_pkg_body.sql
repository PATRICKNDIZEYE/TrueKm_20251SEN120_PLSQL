-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Package TRUEKM_SECURITY_PKG (body). See the spec for the exact rule.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db, after 02_truekm_security_pkg_spec.sql.
SET ECHO ON SQLBLANKLINES ON
CREATE OR REPLACE PACKAGE BODY truekm_security_pkg AS
  g_override DATE;   -- test clock; session level, so one session's test never affects another's

  FUNCTION effective_date RETURN DATE IS
  BEGIN RETURN NVL(g_override, SYSDATE); END;

  FUNCTION upcoming_month_start (p_date IN DATE DEFAULT NULL) RETURN DATE IS
  BEGIN RETURN ADD_MONTHS(TRUNC(NVL(p_date, effective_date), 'MM'), 1); END;

  FUNCTION restriction_reason (p_date IN DATE DEFAULT NULL) RETURN VARCHAR2 IS
    v_d     DATE := TRUNC(NVL(p_date, effective_date));
    v_start DATE := ADD_MONTHS(TRUNC(v_d, 'MM'), 1);
    v_n     NUMBER;
  BEGIN
    IF v_d - TRUNC(v_d, 'IW') < 5 THEN RETURN c_reason_weekday; END IF;   -- Mon=0 .. Fri=4
    SELECT COUNT(*) INTO v_n FROM holidays
     WHERE holiday_date = v_d
        OR holiday_date >= v_start AND holiday_date < ADD_MONTHS(v_start, 1);
    IF v_n > 0 THEN RETURN c_reason_holiday; END IF;
    RETURN NULL;
  END;

  FUNCTION restriction_message (p_reason IN VARCHAR2, p_date IN DATE DEFAULT NULL) RETURN VARCHAR2 IS
    v_d     DATE := TRUNC(NVL(p_date, effective_date));
    v_start DATE := ADD_MONTHS(TRUNC(v_d, 'MM'), 1);
    v_txt   VARCHAR2(100) := TRIM(TO_CHAR(v_d, 'FMDay DD-Mon-YYYY', 'NLS_DATE_LANGUAGE=ENGLISH'));
    v_hol   VARCHAR2(120);
  BEGIN
    IF p_reason = c_reason_weekday THEN
      RETURN 'TrueKm rule: data changes are not allowed on weekdays (' || v_txt || '). Try again on the weekend.';
    ELSIF p_reason = c_reason_holiday THEN
      SELECT MIN(TO_CHAR(holiday_date,'DD-Mon-YYYY','NLS_DATE_LANGUAGE=ENGLISH') || ' ' || holiday_name) KEEP (DENSE_RANK FIRST ORDER BY holiday_date)
        INTO v_hol FROM holidays
       WHERE holiday_date = v_d OR holiday_date >= v_start AND holiday_date < ADD_MONTHS(v_start, 1);
      RETURN 'TrueKm rule: data changes are not allowed on a public holiday or in the month before one (' || v_txt
             || '; holiday: ' || v_hol || ').';
    END IF;
    RETURN NULL;
  END;

  PROCEDURE log_attempt (p_table IN VARCHAR2, p_operation IN VARCHAR2, p_result IN VARCHAR2,
                         p_record_key IN VARCHAR2 DEFAULT NULL, p_detail IN VARCHAR2 DEFAULT NULL,
                         p_reason IN VARCHAR2 DEFAULT NULL) IS
    PRAGMA AUTONOMOUS_TRANSACTION;          -- commits on its own: the DENIED row survives the caller's rollback
    v_user  VARCHAR2(128) := SYS_CONTEXT('USERENV','SESSION_USER');
    v_uid   app_user.user_id%TYPE;
  BEGIN
    BEGIN SELECT user_id INTO v_uid FROM app_user WHERE UPPER(username) = v_user;
    EXCEPTION WHEN NO_DATA_FOUND THEN v_uid := NULL; END;
    INSERT INTO audit_log (user_id, action_date, table_name, operation, result, record_key, detail,
                           db_user, os_user, client_identifier, reason)
    VALUES (v_uid, SYSDATE, UPPER(p_table), p_operation, p_result, SUBSTR(p_record_key,1,60), SUBSTR(p_detail,1,200),
            v_user, SUBSTR(SYS_CONTEXT('USERENV','OS_USER'),1,128), SUBSTR(SYS_CONTEXT('USERENV','CLIENT_IDENTIFIER'),1,64), p_reason);
    COMMIT;
  END;

  PROCEDURE enforce (p_table IN VARCHAR2, p_operation IN VARCHAR2, p_record_key IN VARCHAR2 DEFAULT NULL,
                     p_detail IN VARCHAR2 DEFAULT NULL) IS
    v_reason VARCHAR2(10) := restriction_reason;
    v_msg    VARCHAR2(300);
  BEGIN
    IF v_reason IS NULL THEN
      log_attempt(p_table, p_operation, 'ALLOWED', p_record_key, p_detail);
    ELSE
      v_msg := restriction_message(v_reason);
      log_attempt(p_table, p_operation, 'DENIED', p_record_key, v_reason || ': ' || p_detail, v_reason);
      RAISE_APPLICATION_ERROR(CASE v_reason WHEN c_reason_weekday THEN c_err_weekday ELSE c_err_holiday END, v_msg);
    END IF;
  END;

  PROCEDURE set_test_clock (p_date IN DATE) IS
  BEGIN
    IF p_date IS NULL THEN RAISE_APPLICATION_ERROR(c_err_clock, 'test clock: date must not be NULL (use clear_test_clock)'); END IF;
    g_override := TRUNC(p_date);
    log_attempt('TEST_CLOCK', 'CLOCK_ON', 'ALLOWED', TO_CHAR(g_override,'YYYY-MM-DD'), 'test clock set to ' || TO_CHAR(g_override,'YYYY-MM-DD'));
  END;

  PROCEDURE clear_test_clock IS
  BEGIN
    g_override := NULL;
    log_attempt('TEST_CLOCK', 'CLOCK_OFF', 'ALLOWED', NULL, 'test clock cleared; real SYSDATE in use');
  END;
END truekm_security_pkg;
/
SHOW ERRORS
CREATE OR REPLACE VIEW vw_upcoming_month_holidays AS
SELECT h.holiday_date, h.holiday_name, h.source,
       TRUNC(truekm_security_pkg.effective_date) AS as_of_date,
       truekm_security_pkg.upcoming_month_start  AS upcoming_month_start
  FROM holidays h
 WHERE h.holiday_date >= truekm_security_pkg.upcoming_month_start
   AND h.holiday_date <  ADD_MONTHS(truekm_security_pkg.upcoming_month_start, 1);
