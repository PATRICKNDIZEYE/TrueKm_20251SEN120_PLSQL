-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Index every foreign-key column (plus search/report columns) in TKM_IDX, one-line reason each.
-- PK/UNIQUE constraints already own indexes (pk_*, uq_*); a FK column that is the leading column of one of
-- those needs no second index: failure_item.inspection_id (uq_failure_item_natural),
-- odometer_alert.flagged_inspection_id (uq_odometer_alert_flagged_inspection_id).
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.

SET ECHO ON

-- FK indexes
-- join/delete check MAKE -> MODEL
CREATE INDEX idx_model_make_id ON model (make_id) TABLESPACE TKM_IDX;
-- join VEHICLE to MODEL/MAKE in history reports
CREATE INDEX idx_vehicle_model_id ON vehicle (model_id) TABLESPACE TKM_IDX;
-- join to FUEL_TYPE, filter by fuel
CREATE INDEX idx_vehicle_fuel_type_code ON vehicle (fuel_type_code) TABLESPACE TKM_IDX;
-- COMPOSITE: FK index + vehicle history in date order + previous-reading (rollback) check
CREATE INDEX idx_inspection_vehicle_id_test_date ON inspection (vehicle_id, test_date) TABLESPACE TKM_IDX;
-- join to TEST_TYPE
CREATE INDEX idx_inspection_test_type_code ON inspection (test_type_code) TABLESPACE TKM_IDX;
-- join to TEST_OUTCOME, outcome counts
CREATE INDEX idx_inspection_test_outcome_code ON inspection (test_outcome_code) TABLESPACE TKM_IDX;
-- SET NULL on APP_USER delete scans this column
CREATE INDEX idx_inspection_recorded_by_user_id ON inspection (recorded_by_user_id) TABLESPACE TKM_IDX;
-- walk the item hierarchy downwards
CREATE INDEX idx_test_item_parent_test_item_id ON test_item (parent_test_item_id) TABLESPACE TKM_IDX;
-- FK index; all items of one section
CREATE INDEX idx_test_item_section_id ON test_item (section_id) TABLESPACE TKM_IDX;
-- reasons of one item
CREATE INDEX idx_rejection_reason_test_item_id ON rejection_reason (test_item_id) TABLESPACE TKM_IDX;
-- most common defects per reason
CREATE INDEX idx_failure_item_rfr_id ON failure_item (rfr_id) TABLESPACE TKM_IDX;
-- join to RFR_LOCATION
CREATE INDEX idx_failure_item_location_id ON failure_item (location_id) TABLESPACE TKM_IDX;
-- join to baseline inspection
CREATE INDEX idx_odometer_alert_previous_inspection_id ON odometer_alert (previous_inspection_id) TABLESPACE TKM_IDX;
-- join to corrected inspection
CREATE INDEX idx_odometer_alert_corrected_inspection_id ON odometer_alert (corrected_inspection_id) TABLESPACE TKM_IDX;
-- SET NULL on APP_USER delete; officer workload
CREATE INDEX idx_odometer_alert_reviewed_by_user_id ON odometer_alert (reviewed_by_user_id) TABLESPACE TKM_IDX;
-- audit trail of one user
CREATE INDEX idx_audit_log_user_id ON audit_log (user_id) TABLESPACE TKM_IDX;

-- Search / report indexes
-- FUNCTION-BASED: case-insensitive make search in the buyer app
CREATE INDEX idx_make_make_name_upper ON make (UPPER(make_name)) TABLESPACE TKM_IDX;
-- monthly report and date-range filters
CREATE INDEX idx_inspection_test_date ON inspection (test_date) TABLESPACE TKM_IDX;
-- officer queue of OPEN alerts
CREATE INDEX idx_odometer_alert_status ON odometer_alert (status) TABLESPACE TKM_IDX;
-- audit report by period
CREATE INDEX idx_audit_log_action_date ON audit_log (action_date) TABLESPACE TKM_IDX;
