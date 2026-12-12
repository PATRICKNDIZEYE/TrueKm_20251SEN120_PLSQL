-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase V tests write INSPECTION/ODOMETER_ALERT, which the Phase VI rule now blocks on weekdays and in the month before a holiday.
-- This script sets the TEST CLOCK to a Saturday whose upcoming month (Nov-2026) has no holiday so the Phase V tests behave as before.
-- Does nothing if Phase VI is not installed. run_phase5.sh runs it before every Phase V test. The clock is session-level and ends with the session.
SET SERVEROUTPUT ON
BEGIN
  EXECUTE IMMEDIATE 'BEGIN truekm_security_pkg.set_test_clock(DATE ''2026-10-17''); END;';
  DBMS_OUTPUT.PUT_LINE('Phase VI present: test clock set to Saturday 2026-10-17 for this Phase V run');
EXCEPTION WHEN OTHERS THEN DBMS_OUTPUT.PUT_LINE('Phase VI not installed (' || SQLCODE || '): no clock needed');
END;
/
