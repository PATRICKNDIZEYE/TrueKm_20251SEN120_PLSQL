-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Package TRUEKM_SECURITY_PKG (spec): the weekday/holiday restriction rule, the TEST CLOCK and the audit logger.
-- RULE (exact): on effective date d the reason is
--   WEEKDAY  if d is Monday-Friday (NLS-independent: TRUNC(d) - TRUNC(d,'IW') < 5), else
--   HOLIDAY  if d itself is in HOLIDAYS, else NULL (allowed). Nothing else is denied: a weekend before a holiday is allowed.
-- HOLIDAYS is seeded with the public holidays of the upcoming month(s). UPCOMING_MONTH_START(d) = ADD_MONTHS(TRUNC(d,'MM'),1)
-- (12-Dec-2026 -> 01-Jan-2027; the year changes automatically) is used only by VW_UPCOMING_MONTH_HOLIDAYS (report Q1).
-- Effective date = test-clock override if set (session level), else SYSDATE. The override procedures are NOT granted to anyone.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db, after 01_holidays.sql and 00_alter_audit_log.sql.
SET ECHO ON SQLBLANKLINES ON
CREATE OR REPLACE PACKAGE truekm_security_pkg AS
  c_reason_weekday CONSTANT VARCHAR2(10) := 'WEEKDAY';
  c_reason_holiday CONSTANT VARCHAR2(10) := 'HOLIDAY';
  c_err_weekday    CONSTANT PLS_INTEGER  := -20101;
  c_err_holiday    CONSTANT PLS_INTEGER  := -20102;
  c_err_clock      CONSTANT PLS_INTEGER  := -20103;

  FUNCTION effective_date RETURN DATE;                                   -- override date if set, else SYSDATE
  FUNCTION restriction_reason (p_date IN DATE DEFAULT NULL) RETURN VARCHAR2;  -- WEEKDAY / HOLIDAY / NULL (NULL arg = effective date)
  FUNCTION upcoming_month_start (p_date IN DATE DEFAULT NULL) RETURN DATE;
  FUNCTION restriction_message (p_reason IN VARCHAR2, p_date IN DATE DEFAULT NULL) RETURN VARCHAR2;

  -- Logs one attempt to AUDIT_LOG in an autonomous transaction (survives the rollback of the blocked statement).
  PROCEDURE log_attempt (p_table IN VARCHAR2, p_operation IN VARCHAR2, p_result IN VARCHAR2,
                         p_record_key IN VARCHAR2 DEFAULT NULL, p_detail IN VARCHAR2 DEFAULT NULL,
                         p_reason IN VARCHAR2 DEFAULT NULL);

  -- Used by the triggers: checks the rule, logs ALLOWED or DENIED, raises -20101/-20102 when denied.
  PROCEDURE enforce (p_table IN VARCHAR2, p_operation IN VARCHAR2, p_record_key IN VARCHAR2 DEFAULT NULL,
                     p_detail IN VARCHAR2 DEFAULT NULL);

  -- TEST CLOCK (not granted to anyone: only the owner patrick_admin, or SYS, can call them). Both write to AUDIT_LOG.
  PROCEDURE set_test_clock (p_date IN DATE);
  PROCEDURE clear_test_clock;
END truekm_security_pkg;
/
SHOW ERRORS
