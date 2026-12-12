-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: HOLIDAYS table (named constraints, TKM_DATA) + REAL Rwanda public holidays Dec 2026 - Feb 2027.
-- SOURCES (checked 2026-12-12):
--   [GOV] https://www.gov.rw/holidays  (official Government of Rwanda list; it publishes 2026 only: 25 Dec Christmas, 26 Dec Boxing Day)
--   [OH]  https://www.officeholidays.com/countries/rwanda/2027  (credible third party; the gov.rw page has no 2027 list yet:
--         1 Jan New Year's Day, 2 Jan New Year holiday by presidential order, 1 Feb Heroes' Day)
-- NOT seeded because I could not verify them: any Islamic or movable holiday, and any "day after a weekend holiday" substitute day.
-- The 2 Jan 2027 and 1 Feb 2027 rows rest on [OH] only; re-check them against the official 2027 list when MIFOTRA/gov.rw publishes it.
-- A TEST holiday exists ONLY inside the test scripts (inserted and rolled back), never here.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db.
SET ECHO ON SQLBLANKLINES ON
DECLARE
  v_n NUMBER;
BEGIN
  SELECT COUNT(*) INTO v_n FROM all_tables WHERE owner = SYS_CONTEXT('USERENV','CURRENT_SCHEMA') AND table_name = 'HOLIDAYS';
  IF v_n = 0 THEN
    EXECUTE IMMEDIATE 'CREATE TABLE holidays (
      holiday_date  DATE          CONSTRAINT nn_holidays_holiday_date NOT NULL,
      holiday_name  VARCHAR2(80)  CONSTRAINT nn_holidays_holiday_name NOT NULL,
      country       VARCHAR2(40)  DEFAULT ''Rwanda'' CONSTRAINT nn_holidays_country NOT NULL,
      source        VARCHAR2(200),
      CONSTRAINT pk_holidays PRIMARY KEY (holiday_date) USING INDEX TABLESPACE TKM_IDX,
      CONSTRAINT ck_holidays_holiday_date CHECK (holiday_date = TRUNC(holiday_date))
    ) TABLESPACE TKM_DATA';
  END IF;
END;
/
MERGE INTO holidays h USING (
  SELECT DATE '2026-12-25' d, 'Christmas Day' n, 'https://www.gov.rw/holidays' s FROM dual UNION ALL
  SELECT DATE '2026-12-26', 'Boxing Day',                   'https://www.gov.rw/holidays' FROM dual UNION ALL
  SELECT DATE '2027-01-01', 'New Year''s Day',              'https://www.officeholidays.com/countries/rwanda/2027' FROM dual UNION ALL
  SELECT DATE '2027-01-02', 'New Year holiday (presidential order)', 'https://www.officeholidays.com/countries/rwanda/2027' FROM dual UNION ALL
  SELECT DATE '2027-02-01', 'National Heroes'' Day',        'https://www.officeholidays.com/countries/rwanda/2027' FROM dual) x
ON (h.holiday_date = x.d)
WHEN NOT MATCHED THEN INSERT (holiday_date, holiday_name, source) VALUES (x.d, x.n, x.s);
COMMIT;
SET LINESIZE 200
COLUMN holiday_name FORMAT A40
COLUMN source FORMAT A55
SELECT TO_CHAR(holiday_date,'YYYY-MM-DD DY','NLS_DATE_LANGUAGE=ENGLISH') AS holiday_date, holiday_name, country, source FROM holidays ORDER BY holiday_date;
