-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Package TRUEKM_PKG (specification): the core business logic of TrueKm. Public: record_inspection,
-- review_alert, vehicle_history_report, get_last_reading, rollback_risk_score, plus the named
-- exceptions and error codes callers can rely on. Hidden in the body: get_config_num, last_valid_inspection, risk_level_for.
-- COMMIT rule: no procedure of the package commits; the caller commits.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db, after the functions and procedures (see plsql/run_all.sql).
SET ECHO ON
SET SQLBLANKLINES ON

CREATE OR REPLACE PACKAGE truekm_pkg AS
  -- Statuses (same values as the CHECK constraints of INSPECTION and ODOMETER_ALERT)
  c_insp_verified   CONSTANT inspection.status%TYPE      := 'VERIFIED';
  c_insp_flagged    CONSTANT inspection.status%TYPE      := 'FLAGGED';
  c_insp_archived   CONSTANT inspection.status%TYPE      := 'ARCHIVED';
  c_alert_open      CONSTANT odometer_alert.status%TYPE  := 'OPEN';
  c_closed_typo     CONSTANT odometer_alert.status%TYPE  := 'CLOSED_TYPO';
  c_confirmed_fraud CONSTANT odometer_alert.status%TYPE  := 'CONFIRMED_FRAUD';
  c_role_officer    CONSTANT app_user.role%TYPE          := 'COMPLIANCE_OFFICER';
  c_risk_low        CONSTANT VARCHAR2(6) := 'LOW';
  c_risk_medium     CONSTANT VARCHAR2(6) := 'MEDIUM';
  c_risk_high       CONSTANT VARCHAR2(6) := 'HIGH';

  -- Application error codes (ORA-20001 .. ORA-20099)
  c_err_unknown_vehicle CONSTANT PLS_INTEGER := -20001;
  c_err_invalid_reading CONSTANT PLS_INTEGER := -20002;
  c_err_invalid_input   CONSTANT PLS_INTEGER := -20003;
  c_err_alert_not_found CONSTANT PLS_INTEGER := -20004;
  c_err_alert_reviewed  CONSTANT PLS_INTEGER := -20005;
  c_err_bad_reviewer    CONSTANT PLS_INTEGER := -20006;
  c_err_parent_missing  CONSTANT PLS_INTEGER := -20007;   -- ORA-02291
  c_err_duplicate       CONSTANT PLS_INTEGER := -20008;   -- DUP_VAL_ON_INDEX
  c_err_value           CONSTANT PLS_INTEGER := -20009;   -- VALUE_ERROR
  c_err_config          CONSTANT PLS_INTEGER := -20010;
  c_err_rule_violated   CONSTANT PLS_INTEGER := -20012;   -- ORA-02290 CHECK constraint
  c_err_unexpected      CONSTANT PLS_INTEGER := -20099;

  -- User-defined exceptions, tied to the codes above so a caller can write WHEN truekm_pkg.e_unknown_vehicle
  e_unknown_vehicle  EXCEPTION;  PRAGMA EXCEPTION_INIT(e_unknown_vehicle,  -20001);
  e_invalid_reading  EXCEPTION;  PRAGMA EXCEPTION_INIT(e_invalid_reading,  -20002);
  e_invalid_input    EXCEPTION;  PRAGMA EXCEPTION_INIT(e_invalid_input,    -20003);
  e_alert_not_found  EXCEPTION;  PRAGMA EXCEPTION_INIT(e_alert_not_found,  -20004);
  e_alert_reviewed   EXCEPTION;  PRAGMA EXCEPTION_INIT(e_alert_reviewed,   -20005);
  e_bad_reviewer     EXCEPTION;  PRAGMA EXCEPTION_INIT(e_bad_reviewer,     -20006);

  -- Records one inspection. VERIFIED, or FLAGGED + OPEN alert when the reading is lower than the vehicle's last valid
  -- reading on or before p_test_date. Equal is VERIFIED. Does NOT commit. A correction is a NEW inspection.
  PROCEDURE record_inspection (
    p_vehicle_id          IN  inspection.vehicle_id%TYPE,
    p_test_type_code      IN  inspection.test_type_code%TYPE,
    p_test_outcome_code   IN  inspection.test_outcome_code%TYPE,
    p_test_date           IN  inspection.test_date%TYPE,
    p_test_class_id       IN  inspection.test_class_id%TYPE,
    p_odometer_reading    IN  inspection.odometer_reading%TYPE,
    p_postcode_area       IN  inspection.postcode_area%TYPE,
    p_recorded_by_user_id IN  inspection.recorded_by_user_id%TYPE,
    p_inspection_id       OUT inspection.inspection_id%TYPE,
    p_status              OUT inspection.status%TYPE);

  -- Compliance officer decision on an OPEN alert: CLOSED_TYPO (bad inspection -> ARCHIVED, never deleted) or
  -- CONFIRMED_FRAUD. Stores reviewer and time. p_corrected_inspection_id is optional (CLOSED_TYPO only). Does NOT commit.
  PROCEDURE review_alert (
    p_alert_id                IN  odometer_alert.alert_id%TYPE,
    p_decision                IN  odometer_alert.status%TYPE,
    p_reviewer_user_id        IN  odometer_alert.reviewed_by_user_id%TYPE,
    p_corrected_inspection_id IN  odometer_alert.corrected_inspection_id%TYPE DEFAULT NULL,
    p_alert_status            OUT odometer_alert.status%TYPE);

  -- Buyer report: one row per inspection (test, reading, previous reading, status, alert) with the vehicle's risk.
  PROCEDURE vehicle_history_report (
    p_vehicle_id  IN  vehicle.vehicle_id%TYPE,
    p_report      OUT SYS_REFCURSOR,
    p_risk_score  OUT NUMBER,
    p_risk_level  OUT VARCHAR2);

  -- Last valid reading of a vehicle on or before p_as_of_date (NULL = latest). NULL when it has no valid reading.
  FUNCTION get_last_reading (
    p_vehicle_id  IN vehicle.vehicle_id%TYPE,
    p_as_of_date  IN inspection.test_date%TYPE DEFAULT NULL
  ) RETURN inspection.odometer_reading%TYPE;

  -- Risk score 0..RISK_SCORE_CAP from the vehicle's alerts (points per status come from TKM_CONFIG).
  FUNCTION rollback_risk_score (
    p_vehicle_id  IN vehicle.vehicle_id%TYPE
  ) RETURN NUMBER;
END truekm_pkg;
/
SHOW ERRORS
