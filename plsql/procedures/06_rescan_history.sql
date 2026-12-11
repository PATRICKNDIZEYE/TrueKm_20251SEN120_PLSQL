-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Bulk re-scan of the inspection history (batch job). EXPLICIT CURSOR + BULK COLLECT ... LIMIT + FORALL: finds every
-- reading that is lower than the vehicle's previous valid reading and has no alert yet, then flags it and creates the OPEN alert.
-- Parameters: p_commit_each_batch IN ('Y' = the job COMMITs after every batch, 'N' = the caller commits; default 'N'),
--             p_alerts_created IN OUT = running total: the caller starts it (e.g. 0) and the procedure ADDS this run's alerts to it,
--             p_batches OUT = number of batches processed in this run.
-- COMMIT rule: the only place that may commit (with 'Y'); batches already committed stay saved if a later batch fails.
-- When is bulk faster? With many rows (re-scan after an import or a new rule) FORALL sends a whole batch in ONE call to the SQL engine
-- instead of one call per row; LIMIT keeps memory bounded. For a single inspection one INSERT is already optimal.
-- Errors: -20003 bad p_commit_each_batch, -20010 BULK_LIMIT missing/not numeric, -20008/-20009/-20007 data errors, -20099 other.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db, after the package (it uses its constants).
SET ECHO ON
SET SQLBLANKLINES ON

CREATE OR REPLACE PROCEDURE rescan_history (
  p_commit_each_batch IN     VARCHAR2 DEFAULT 'N',
  p_alerts_created    IN OUT NUMBER,
  p_batches           OUT    NUMBER
) IS
  -- reading lower than the previous valid reading of the same vehicle, and no alert yet
  CURSOR cur_missing_alerts IS
    SELECT x.inspection_id AS flagged_id, x.prev_id AS previous_id
    FROM  (SELECT i.inspection_id, i.odometer_reading, i.status,
                  LAST_VALUE(CASE WHEN i.odometer_reading IS NOT NULL AND i.status <> truekm_pkg.c_insp_archived
                                  THEN i.inspection_id END IGNORE NULLS)
                    OVER (PARTITION BY i.vehicle_id ORDER BY i.test_date, i.inspection_id
                          ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_id
           FROM   inspection i) x
    JOIN   inspection p ON p.inspection_id = x.prev_id
    WHERE  x.odometer_reading IS NOT NULL
    AND    x.status <> truekm_pkg.c_insp_archived
    AND    x.odometer_reading < p.odometer_reading
    AND    NOT EXISTS (SELECT 1 FROM odometer_alert a WHERE a.flagged_inspection_id = x.inspection_id)
    ORDER  BY x.inspection_id;

  TYPE t_flagged_ids  IS TABLE OF odometer_alert.flagged_inspection_id%TYPE  INDEX BY PLS_INTEGER;
  TYPE t_previous_ids IS TABLE OF odometer_alert.previous_inspection_id%TYPE INDEX BY PLS_INTEGER;
  e_parent_missing EXCEPTION;  PRAGMA EXCEPTION_INIT(e_parent_missing, -2291);
  v_flagged_ids  t_flagged_ids;
  v_previous_ids t_previous_ids;
  v_limit_text   tkm_config.param_value%TYPE;
  v_limit        PLS_INTEGER;
  v_created      NUMBER := 0;          -- this run only; added to the caller's counter at the very end
  v_batches      NUMBER := 0;
  v_committed    BOOLEAN := FALSE;     -- after a batch COMMIT the savepoint no longer exists
BEGIN
  SAVEPOINT sp_rescan_history;
  p_batches := 0;
  IF p_commit_each_batch IS NULL OR p_commit_each_batch NOT IN ('Y', 'N') THEN
    RAISE truekm_pkg.e_invalid_input;
  END IF;
  SELECT param_value INTO v_limit_text FROM tkm_config WHERE param_name = 'BULK_LIMIT';
  v_limit := TO_NUMBER(v_limit_text);

  OPEN cur_missing_alerts;
  LOOP
    FETCH cur_missing_alerts BULK COLLECT INTO v_flagged_ids, v_previous_ids LIMIT v_limit;
    EXIT WHEN v_flagged_ids.COUNT = 0;

    FORALL i IN 1 .. v_flagged_ids.COUNT
      UPDATE inspection SET status = truekm_pkg.c_insp_flagged
      WHERE  inspection_id = v_flagged_ids(i) AND status = truekm_pkg.c_insp_verified;
    FORALL i IN 1 .. v_flagged_ids.COUNT
      INSERT INTO odometer_alert (flagged_inspection_id, previous_inspection_id, status)
      VALUES (v_flagged_ids(i), v_previous_ids(i), truekm_pkg.c_alert_open);

    v_created := v_created + v_flagged_ids.COUNT;
    v_batches := v_batches + 1;
    IF p_commit_each_batch = 'Y' THEN      -- batch job: finished batches stay saved if a later one fails
      COMMIT;
      v_committed := TRUE;
    END IF;
  END LOOP;
  CLOSE cur_missing_alerts;

  p_alerts_created := NVL(p_alerts_created, 0) + v_created;   -- IN OUT: running total handed back to the caller
  p_batches        := v_batches;
EXCEPTION
  WHEN truekm_pkg.e_invalid_input THEN
    RAISE_APPLICATION_ERROR(truekm_pkg.c_err_invalid_input, 'rescan_history: p_commit_each_batch must be Y or N');
  WHEN NO_DATA_FOUND THEN
    IF cur_missing_alerts%ISOPEN THEN CLOSE cur_missing_alerts; END IF;
    RAISE_APPLICATION_ERROR(truekm_pkg.c_err_config, 'rescan_history: setting BULK_LIMIT is missing from TKM_CONFIG');
  WHEN DUP_VAL_ON_INDEX THEN
    IF cur_missing_alerts%ISOPEN THEN CLOSE cur_missing_alerts; END IF;
    IF v_committed THEN ROLLBACK; ELSE ROLLBACK TO SAVEPOINT sp_rescan_history; END IF;
    RAISE_APPLICATION_ERROR(truekm_pkg.c_err_duplicate, 'rescan_history: an alert for one of these inspections already exists');
  WHEN VALUE_ERROR THEN
    IF cur_missing_alerts%ISOPEN THEN CLOSE cur_missing_alerts; END IF;
    IF v_committed THEN ROLLBACK; ELSE ROLLBACK TO SAVEPOINT sp_rescan_history; END IF;
    RAISE_APPLICATION_ERROR(truekm_pkg.c_err_value, 'rescan_history: BULK_LIMIT is not a number, or a value is too long');
  WHEN e_parent_missing THEN
    IF cur_missing_alerts%ISOPEN THEN CLOSE cur_missing_alerts; END IF;
    IF v_committed THEN ROLLBACK; ELSE ROLLBACK TO SAVEPOINT sp_rescan_history; END IF;
    RAISE_APPLICATION_ERROR(truekm_pkg.c_err_parent_missing, 'rescan_history: an inspection referenced by an alert does not exist');
  WHEN OTHERS THEN
    IF cur_missing_alerts%ISOPEN THEN CLOSE cur_missing_alerts; END IF;
    IF v_committed THEN ROLLBACK; ELSE ROLLBACK TO SAVEPOINT sp_rescan_history; END IF;
    IF SQLCODE BETWEEN -20999 AND -20000 THEN RAISE; END IF;
    RAISE_APPLICATION_ERROR(truekm_pkg.c_err_unexpected, 'rescan_history failed: ' || SQLERRM);
END rescan_history;
/
SHOW ERRORS
