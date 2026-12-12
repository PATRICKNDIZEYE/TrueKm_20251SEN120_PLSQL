-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI numbered ALTER of AUDIT_LOG (Phase IV table, reused). The PDF needs "the user" of every attempt; the Phase IV
-- table only holds an APP_USER id (NOT NULL), but the person acting is a DATABASE session user (SYS_CONTEXT SESSION_USER) who has
-- no APP_USER row. Changes: (1) user_id becomes nullable (still FK; filled when the db user matches APP_USER.username),
-- (2) new columns db_user, os_user, client_identifier, reason, (3) operation check also allows CLOCK_ON / CLOCK_OFF so test-clock
-- changes are logged. Re-runnable. Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET ECHO ON SERVEROUTPUT ON SQLBLANKLINES ON
DECLARE
  PROCEDURE ddl(p_sql VARCHAR2, p_ignore PLS_INTEGER) IS
  BEGIN EXECUTE IMMEDIATE p_sql;
  EXCEPTION WHEN OTHERS THEN IF SQLCODE <> p_ignore THEN RAISE; END IF; END;
BEGIN
  ddl('ALTER TABLE audit_log MODIFY (user_id NULL)', -1451);                       -- already nullable
  ddl('ALTER TABLE audit_log ADD (db_user VARCHAR2(128))', -1430);
  ddl('ALTER TABLE audit_log ADD (os_user VARCHAR2(128))', -1430);
  ddl('ALTER TABLE audit_log ADD (client_identifier VARCHAR2(64))', -1430);
  ddl('ALTER TABLE audit_log ADD (reason VARCHAR2(10))', -1430);
  ddl('ALTER TABLE audit_log DROP CONSTRAINT ck_audit_log_operation', -2443);
  ddl('ALTER TABLE audit_log ADD CONSTRAINT ck_audit_log_operation CHECK (operation IN (''INSERT'',''UPDATE'',''DELETE'',''SELECT'',''CLOCK_ON'',''CLOCK_OFF''))', -2264);
  ddl('ALTER TABLE audit_log ADD CONSTRAINT ck_audit_log_reason CHECK (reason IN (''WEEKDAY'',''HOLIDAY''))', -2264);
END;
/
