-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Phase VI audit-log queries on AUDIT_LOG (filled by the triggers via truekm_security_pkg.log_attempt).
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET LINESIZE 220 PAGESIZE 100
COLUMN db_user FORMAT A14
COLUMN table_name FORMAT A16
COLUMN detail FORMAT A50

-- Q1. Denied attempts per user per day (with the reason)
SELECT db_user, TRUNC(action_date) AS day, reason, COUNT(*) AS denied_attempts
  FROM audit_log WHERE result = 'DENIED'
 GROUP BY db_user, TRUNC(action_date), reason ORDER BY day DESC, db_user, reason;

-- Q2. Latest 20 attempts (allowed or denied)
SELECT audit_id, TO_CHAR(action_date,'YYYY-MM-DD HH24:MI:SS') AS at, db_user, table_name, operation, result, reason, detail
  FROM (SELECT * FROM audit_log ORDER BY audit_id DESC) WHERE ROWNUM <= 20 ORDER BY audit_id DESC;

-- Q3. Count by table, operation and result
SELECT table_name, operation, result, COUNT(*) AS attempts
  FROM audit_log GROUP BY table_name, operation, result ORDER BY table_name, operation, result;

-- Q4. Share of denied attempts per user (analytic: window over the user)
SELECT db_user, result, COUNT(*) AS attempts, ROUND(100 * RATIO_TO_REPORT(COUNT(*)) OVER (PARTITION BY db_user), 1) AS pct_of_user
  FROM audit_log WHERE operation IN ('INSERT','UPDATE','DELETE') GROUP BY db_user, result ORDER BY db_user, result;

-- Q5. Test-clock changes (who set or cleared the simulated date, and when)
SELECT audit_id, TO_CHAR(action_date,'YYYY-MM-DD HH24:MI:SS') AS at, db_user, os_user, operation, record_key, detail
  FROM audit_log WHERE table_name = 'TEST_CLOCK' ORDER BY audit_id;
