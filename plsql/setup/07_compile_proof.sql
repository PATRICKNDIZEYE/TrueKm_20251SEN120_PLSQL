-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Compile proof (design answer 7): every Phase V object must be VALID and USER_ERRORS must be empty.
-- Also lists the subprograms of the package spec and the ones that exist only in the body.
-- Run as patrick_admin inside c_20251sen120_patrick_tkm_db after the build.
SET ECHO ON LINESIZE 200 PAGESIZE 100
COLUMN object_name FORMAT A22
COLUMN object_type FORMAT A14
COLUMN status FORMAT A8
COLUMN name FORMAT A26
COLUMN text FORMAT A100
PROMPT === USER_OBJECTS: status of the Phase V objects ===
SELECT object_name, object_type, status FROM user_objects
WHERE  object_name IN ('IS_VALID_READING','COUNT_OPEN_ALERTS','AVG_MILES_PER_YEAR','RESCAN_HISTORY','TRUEKM_PKG')
ORDER  BY object_type, object_name;
PROMPT === USER_ERRORS: expect "no rows selected" ===
SELECT name, type, line, text FROM user_errors ORDER BY name, type, sequence;
PROMPT === Standalone procedures and functions in the schema (LOG_STEP is the Phase IV loader helper) ===
SELECT object_type, object_name, status FROM user_objects WHERE object_type IN ('PROCEDURE','FUNCTION') ORDER BY object_type, object_name;
PROMPT === Count of procedures and functions: standalone + package spec (must be 3-5 each) ===
SELECT 'PROCEDURE' AS object_type,
       (SELECT COUNT(*) FROM user_objects WHERE object_type = 'PROCEDURE')
     + (SELECT COUNT(*) FROM user_procedures WHERE object_name = 'TRUEKM_PKG' AND procedure_name IS NOT NULL)
     - (SELECT COUNT(DISTINCT subprogram_id) FROM user_arguments WHERE package_name = 'TRUEKM_PKG' AND position = 0 AND argument_name IS NULL) AS n
FROM   dual
UNION ALL
SELECT 'FUNCTION',
       (SELECT COUNT(*) FROM user_objects WHERE object_type = 'FUNCTION')
     + (SELECT COUNT(DISTINCT subprogram_id) FROM user_arguments WHERE package_name = 'TRUEKM_PKG' AND position = 0 AND argument_name IS NULL)
FROM   dual;
PROMPT === Package subprograms: public (in spec) ===
SELECT procedure_name, DECODE((SELECT COUNT(*) FROM user_arguments a WHERE a.package_name = 'TRUEKM_PKG' AND a.object_name = p.procedure_name
                                AND a.position = 0 AND a.argument_name IS NULL), 0, 'PROCEDURE', 'FUNCTION') AS kind
FROM   user_procedures p WHERE object_name = 'TRUEKM_PKG' AND procedure_name IS NOT NULL ORDER BY subprogram_id;
PROMPT === Package subprograms: private (defined in the body, NOT declared in the spec) ===
SELECT DISTINCT UPPER(REGEXP_SUBSTR(b.text, '(FUNCTION|PROCEDURE)\s+(\w+)', 1, 1, 'i', 2)) AS private_subprogram
FROM   user_source b
WHERE  b.name = 'TRUEKM_PKG' AND b.type = 'PACKAGE BODY' AND REGEXP_LIKE(b.text, '^  (FUNCTION|PROCEDURE)\s', 'i')
AND    UPPER(REGEXP_SUBSTR(b.text, '(FUNCTION|PROCEDURE)\s+(\w+)', 1, 1, 'i', 2))
       NOT IN (SELECT procedure_name FROM user_procedures WHERE object_name = 'TRUEKM_PKG' AND procedure_name IS NOT NULL)
ORDER  BY 1;
