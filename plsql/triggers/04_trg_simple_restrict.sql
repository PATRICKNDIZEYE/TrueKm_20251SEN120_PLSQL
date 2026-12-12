-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: SIMPLE triggers trg_<table>_restrict (BEFORE INSERT OR UPDATE OR DELETE, statement level) on the protected tables
-- ODOMETER_ALERT, VEHICLE, FAILURE_ITEM and APP_USER (APP_USER: accounts and roles decide who may review alerts, so changing
-- them is as sensitive as changing alerts). They call truekm_security_pkg.enforce: ALLOWED is logged, or DENIED is logged
-- (autonomous transaction) and ORA-20101 (weekday) / ORA-20102 (holiday) is raised with a clear message.
-- Statement level = the rule is checked and logged ONCE per statement, however many rows it touches (a bulk load does not write
-- one autonomous commit per row). INSPECTION is NOT here: it has the compound trigger in 05_trg_inspection_compound.sql, so a
-- statement on INSPECTION is checked and logged exactly once (no double block, no double log).
-- AUDIT_LOG, HOLIDAYS and TKM_* support tables are deliberately unprotected: the log must stay writable and cannot block itself.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db, after 03_truekm_security_pkg_body.sql.
SET ECHO ON SQLBLANKLINES ON

CREATE OR REPLACE TRIGGER trg_odometer_alert_restrict
BEFORE INSERT OR UPDATE OR DELETE ON odometer_alert
DECLARE
  v_op VARCHAR2(10) := CASE WHEN INSERTING THEN 'INSERT' WHEN UPDATING THEN 'UPDATE' ELSE 'DELETE' END;
BEGIN
  truekm_security_pkg.enforce('odometer_alert', v_op, NULL, 'statement on odometer_alert');
END trg_odometer_alert_restrict;
/
SHOW ERRORS

CREATE OR REPLACE TRIGGER trg_vehicle_restrict
BEFORE INSERT OR UPDATE OR DELETE ON vehicle
DECLARE
  v_op VARCHAR2(10) := CASE WHEN INSERTING THEN 'INSERT' WHEN UPDATING THEN 'UPDATE' ELSE 'DELETE' END;
BEGIN
  truekm_security_pkg.enforce('vehicle', v_op, NULL, 'statement on vehicle');
END trg_vehicle_restrict;
/
SHOW ERRORS

CREATE OR REPLACE TRIGGER trg_failure_item_restrict
BEFORE INSERT OR UPDATE OR DELETE ON failure_item
DECLARE
  v_op VARCHAR2(10) := CASE WHEN INSERTING THEN 'INSERT' WHEN UPDATING THEN 'UPDATE' ELSE 'DELETE' END;
BEGIN
  truekm_security_pkg.enforce('failure_item', v_op, NULL, 'statement on failure_item');
END trg_failure_item_restrict;
/
SHOW ERRORS

CREATE OR REPLACE TRIGGER trg_app_user_restrict
BEFORE INSERT OR UPDATE OR DELETE ON app_user
DECLARE
  v_op VARCHAR2(10) := CASE WHEN INSERTING THEN 'INSERT' WHEN UPDATING THEN 'UPDATE' ELSE 'DELETE' END;
BEGIN
  truekm_security_pkg.enforce('app_user', v_op, NULL, 'statement on app_user');
END trg_app_user_restrict;
/
SHOW ERRORS
