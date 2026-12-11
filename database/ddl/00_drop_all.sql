-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Drop only the TrueKm objects (views, then tables child-first) so 01-04 can be re-run cleanly.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db. Indexes and constraints go with their tables.
-- Missing objects are ignored (ORA-00942 / ORA-12083), so it is safe on an empty schema.

SET ECHO ON
SET SERVEROUTPUT ON

BEGIN
  FOR v IN (SELECT column_value AS n FROM TABLE(sys.odcivarchar2list(
            'VW_VEHICLE_HISTORY','VW_INSPECTIONS_PER_MONTH','VW_ALERTS_SUMMARY'))) LOOP
    BEGIN
      EXECUTE IMMEDIATE 'DROP VIEW ' || v.n;
      DBMS_OUTPUT.PUT_LINE('dropped view ' || v.n);
    EXCEPTION WHEN OTHERS THEN
      IF SQLCODE NOT IN (-942, -4043) THEN RAISE; END IF;
    END;
  END LOOP;
  -- children first (reverse of the creation order in 01_create_tables.sql)
  FOR t IN (SELECT column_value AS n FROM TABLE(sys.odcivarchar2list(
            'AUDIT_LOG','ODOMETER_ALERT','FAILURE_ITEM','INSPECTION','APP_USER','VEHICLE',
            'REJECTION_REASON','TEST_ITEM','RFR_LOCATION','TEST_OUTCOME','TEST_TYPE',
            'FUEL_TYPE','MODEL','MAKE'))) LOOP
    BEGIN
      EXECUTE IMMEDIATE 'DROP TABLE ' || t.n || ' CASCADE CONSTRAINTS PURGE';
      DBMS_OUTPUT.PUT_LINE('dropped table ' || t.n);
    EXCEPTION WHEN OTHERS THEN
      IF SQLCODE <> -942 THEN RAISE; END IF;
    END;
  END LOOP;
END;
/
