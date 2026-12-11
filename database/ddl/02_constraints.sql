-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Add every PRIMARY KEY, UNIQUE, CHECK and FOREIGN KEY constraint, all named
-- (pk_, uq_, ck_, fk_<child>_<parent>); NOT NULLs are named nn_ in 01_create_tables.sql.
-- PK/UNIQUE indexes are stored in TKM_IDX. Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
-- Cross-table rule "test_date >= vehicle.first_use_date" cannot be a CHECK (a CHECK sees one row of one
-- table only); it is checked by query in Part 2 and enforced by a trigger in the PL/SQL phase.

SET ECHO ON

-- ---------- PRIMARY KEYS ----------
ALTER TABLE make             ADD CONSTRAINT pk_make             PRIMARY KEY (make_id)           USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE model            ADD CONSTRAINT pk_model            PRIMARY KEY (model_id)          USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE fuel_type        ADD CONSTRAINT pk_fuel_type        PRIMARY KEY (fuel_type_code)    USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE test_type        ADD CONSTRAINT pk_test_type        PRIMARY KEY (test_type_code)    USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE test_outcome     ADD CONSTRAINT pk_test_outcome     PRIMARY KEY (test_outcome_code) USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE rfr_location     ADD CONSTRAINT pk_rfr_location     PRIMARY KEY (location_id)       USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE test_item        ADD CONSTRAINT pk_test_item        PRIMARY KEY (test_item_id)      USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE rejection_reason ADD CONSTRAINT pk_rejection_reason PRIMARY KEY (rfr_id)            USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE vehicle          ADD CONSTRAINT pk_vehicle          PRIMARY KEY (vehicle_id)        USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE app_user         ADD CONSTRAINT pk_app_user         PRIMARY KEY (user_id)           USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE inspection       ADD CONSTRAINT pk_inspection       PRIMARY KEY (inspection_id)     USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE failure_item     ADD CONSTRAINT pk_failure_item     PRIMARY KEY (failure_item_id)   USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE odometer_alert   ADD CONSTRAINT pk_odometer_alert   PRIMARY KEY (alert_id)          USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE audit_log        ADD CONSTRAINT pk_audit_log        PRIMARY KEY (audit_id)          USING INDEX TABLESPACE TKM_IDX;

-- ---------- UNIQUE ----------
ALTER TABLE make           ADD CONSTRAINT uq_make_make_name                 UNIQUE (make_name)                USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE model          ADD CONSTRAINT uq_model_make_id_model_name       UNIQUE (make_id, model_name)      USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE fuel_type      ADD CONSTRAINT uq_fuel_type_fuel_type_name       UNIQUE (fuel_type_name)           USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE test_type      ADD CONSTRAINT uq_test_type_test_type_name       UNIQUE (test_type_name)           USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE test_outcome   ADD CONSTRAINT uq_test_outcome_outcome_name      UNIQUE (outcome_name)             USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE vehicle        ADD CONSTRAINT uq_vehicle_dft_vehicle_id         UNIQUE (dft_vehicle_id)           USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE app_user       ADD CONSTRAINT uq_app_user_username              UNIQUE (username)                 USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE inspection     ADD CONSTRAINT uq_inspection_dft_test_id         UNIQUE (dft_test_id)              USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE failure_item   ADD CONSTRAINT uq_failure_item_natural           UNIQUE (inspection_id, rfr_id, location_id, rfr_type_code, is_dangerous) USING INDEX TABLESPACE TKM_IDX;
ALTER TABLE odometer_alert ADD CONSTRAINT uq_odometer_alert_flagged_inspection_id UNIQUE (flagged_inspection_id) USING INDEX TABLESPACE TKM_IDX;

-- ---------- CHECK ----------
ALTER TABLE make ADD CONSTRAINT ck_make_make_name CHECK (make_name = UPPER(TRIM(make_name)));
ALTER TABLE model ADD CONSTRAINT ck_model_model_name CHECK (model_name = UPPER(TRIM(model_name)));
ALTER TABLE rfr_location ADD CONSTRAINT ck_rfr_location_location_id CHECK (location_id >= 0);
ALTER TABLE test_item ADD CONSTRAINT ck_test_item_parent_test_item_id CHECK (parent_test_item_id <> test_item_id);
ALTER TABLE rejection_reason ADD CONSTRAINT ck_rejection_reason_deficiency_category
  CHECK (deficiency_category IN ('Dangerous','Major','Minor','Pre-EU Directive'));
ALTER TABLE rejection_reason ADD CONSTRAINT ck_rejection_reason_is_minor_item CHECK (is_minor_item IN ('Y','N'));
ALTER TABLE rejection_reason ADD CONSTRAINT ck_rejection_reason_has_location_marker CHECK (has_location_marker IN ('Y','N'));
ALTER TABLE vehicle ADD CONSTRAINT ck_vehicle_colour CHECK (colour = UPPER(TRIM(colour)));
ALTER TABLE vehicle ADD CONSTRAINT ck_vehicle_cylinder_capacity CHECK (cylinder_capacity > 0);
ALTER TABLE vehicle ADD CONSTRAINT ck_vehicle_first_use_date CHECK (first_use_date >= DATE '1900-01-01');
ALTER TABLE app_user ADD CONSTRAINT ck_app_user_role CHECK (role IN ('INSPECTOR','COMPLIANCE_OFFICER','BUYER'));
ALTER TABLE app_user ADD CONSTRAINT ck_app_user_is_active CHECK (is_active IN ('Y','N'));
ALTER TABLE inspection ADD CONSTRAINT ck_inspection_status CHECK (status IN ('VERIFIED','FLAGGED','ARCHIVED'));
ALTER TABLE inspection ADD CONSTRAINT ck_inspection_odometer_reading CHECK (odometer_reading >= 0);
ALTER TABLE inspection ADD CONSTRAINT ck_inspection_test_date CHECK (test_date >= DATE '1960-01-01');
ALTER TABLE inspection ADD CONSTRAINT ck_inspection_test_class_id CHECK (test_class_id BETWEEN 1 AND 7);
ALTER TABLE inspection ADD CONSTRAINT ck_inspection_postcode_area CHECK (REGEXP_LIKE(postcode_area, '^[A-Z]{1,2}$'));
ALTER TABLE failure_item ADD CONSTRAINT ck_failure_item_rfr_type_code CHECK (rfr_type_code IN ('A','F','M','P'));
ALTER TABLE failure_item ADD CONSTRAINT ck_failure_item_is_dangerous CHECK (is_dangerous IN ('Y','N'));
ALTER TABLE odometer_alert ADD CONSTRAINT ck_odometer_alert_status CHECK (status IN ('OPEN','CLOSED_TYPO','CONFIRMED_FRAUD'));
ALTER TABLE odometer_alert ADD CONSTRAINT ck_odometer_alert_previous_inspection_id CHECK (previous_inspection_id <> flagged_inspection_id);
ALTER TABLE odometer_alert ADD CONSTRAINT ck_odometer_alert_reviewed_at
  CHECK ((status = 'OPEN' AND reviewed_at IS NULL) OR (status <> 'OPEN' AND reviewed_at IS NOT NULL AND reviewed_at >= created_at));
ALTER TABLE odometer_alert ADD CONSTRAINT ck_odometer_alert_corrected_inspection_id
  CHECK (corrected_inspection_id IS NULL OR (status = 'CLOSED_TYPO' AND corrected_inspection_id NOT IN (flagged_inspection_id, previous_inspection_id)));
ALTER TABLE audit_log ADD CONSTRAINT ck_audit_log_operation CHECK (operation IN ('INSERT','UPDATE','DELETE','SELECT'));
ALTER TABLE audit_log ADD CONSTRAINT ck_audit_log_result CHECK (result IN ('ALLOWED','DENIED'));

-- ---------- FOREIGN KEYS (rule: ON DELETE CASCADE / SET NULL where written, otherwise NO ACTION = Oracle default) ----------
ALTER TABLE model            ADD CONSTRAINT fk_model_make                       FOREIGN KEY (make_id) REFERENCES make (make_id);
ALTER TABLE vehicle          ADD CONSTRAINT fk_vehicle_model                    FOREIGN KEY (model_id) REFERENCES model (model_id);
ALTER TABLE vehicle          ADD CONSTRAINT fk_vehicle_fuel_type                FOREIGN KEY (fuel_type_code) REFERENCES fuel_type (fuel_type_code);
ALTER TABLE inspection       ADD CONSTRAINT fk_inspection_vehicle               FOREIGN KEY (vehicle_id) REFERENCES vehicle (vehicle_id);
ALTER TABLE inspection       ADD CONSTRAINT fk_inspection_test_type             FOREIGN KEY (test_type_code) REFERENCES test_type (test_type_code);
ALTER TABLE inspection       ADD CONSTRAINT fk_inspection_test_outcome          FOREIGN KEY (test_outcome_code) REFERENCES test_outcome (test_outcome_code);
ALTER TABLE inspection       ADD CONSTRAINT fk_inspection_app_user              FOREIGN KEY (recorded_by_user_id) REFERENCES app_user (user_id) ON DELETE SET NULL;
ALTER TABLE test_item        ADD CONSTRAINT fk_test_item_test_item              FOREIGN KEY (parent_test_item_id) REFERENCES test_item (test_item_id);
ALTER TABLE test_item        ADD CONSTRAINT fk_test_item_test_item_section      FOREIGN KEY (section_id) REFERENCES test_item (test_item_id);
ALTER TABLE rejection_reason ADD CONSTRAINT fk_rejection_reason_test_item       FOREIGN KEY (test_item_id) REFERENCES test_item (test_item_id);
ALTER TABLE failure_item     ADD CONSTRAINT fk_failure_item_inspection          FOREIGN KEY (inspection_id) REFERENCES inspection (inspection_id) ON DELETE CASCADE;
ALTER TABLE failure_item     ADD CONSTRAINT fk_failure_item_rejection_reason    FOREIGN KEY (rfr_id) REFERENCES rejection_reason (rfr_id);
ALTER TABLE failure_item     ADD CONSTRAINT fk_failure_item_rfr_location        FOREIGN KEY (location_id) REFERENCES rfr_location (location_id);
ALTER TABLE odometer_alert   ADD CONSTRAINT fk_odometer_alert_inspection_flagged   FOREIGN KEY (flagged_inspection_id) REFERENCES inspection (inspection_id);
ALTER TABLE odometer_alert   ADD CONSTRAINT fk_odometer_alert_inspection_previous  FOREIGN KEY (previous_inspection_id) REFERENCES inspection (inspection_id);
ALTER TABLE odometer_alert   ADD CONSTRAINT fk_odometer_alert_inspection_corrected FOREIGN KEY (corrected_inspection_id) REFERENCES inspection (inspection_id);
ALTER TABLE odometer_alert   ADD CONSTRAINT fk_odometer_alert_app_user          FOREIGN KEY (reviewed_by_user_id) REFERENCES app_user (user_id) ON DELETE SET NULL;
ALTER TABLE audit_log        ADD CONSTRAINT fk_audit_log_app_user               FOREIGN KEY (user_id) REFERENCES app_user (user_id);
