-- Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
-- Purpose: Verify the Phase IV part 1 build: tables, constraints (name/type/table/status/validated), indexes, views.

COLUMN table_name FORMAT A18
COLUMN constraint_name FORMAT A46
COLUMN index_name FORMAT A46
COLUMN view_name FORMAT A28
COLUMN delete_rule FORMAT A10
COLUMN fk_unindexed_col FORMAT A28
COLUMN index_type FORMAT A26
COLUMN uniqueness FORMAT A10
COLUMN tablespace_name FORMAT A14

SELECT table_name, tablespace_name FROM user_tables ORDER BY table_name;
SELECT constraint_name, constraint_type, table_name, delete_rule, status, validated FROM user_constraints ORDER BY constraint_type, table_name, constraint_name;
SELECT constraint_type, COUNT(*) AS n, SUM(CASE WHEN status='ENABLED' AND validated='VALIDATED' THEN 1 ELSE 0 END) AS enabled_validated FROM user_constraints GROUP BY constraint_type ORDER BY 1;
SELECT COUNT(*) AS sys_c_names FROM user_constraints WHERE constraint_name LIKE 'SYS\_C%' ESCAPE '\';
SELECT delete_rule, COUNT(*) AS n FROM user_constraints WHERE constraint_type='R' GROUP BY delete_rule;
SELECT index_name, index_type, table_name, tablespace_name, uniqueness FROM user_indexes ORDER BY table_name, index_name;
SELECT cc.table_name, cc.column_name AS fk_unindexed_col FROM user_constraints c JOIN user_cons_columns cc ON cc.constraint_name=c.constraint_name
 WHERE c.constraint_type='R' AND NOT EXISTS (SELECT 1 FROM user_ind_columns ic WHERE ic.table_name=cc.table_name AND ic.column_name=cc.column_name AND ic.column_position=1);
-- view constraints (type O = WITH READ ONLY; Oracle reports them NOT VALIDATED by design)
SELECT view_name FROM user_views ORDER BY 1;
SELECT constraint_name, constraint_type, table_name AS view_name, status, validated FROM user_constraints WHERE constraint_type IN ('O','V');
SELECT * FROM vw_alerts_summary;
SELECT * FROM vw_inspections_per_month;
SELECT * FROM vw_vehicle_history;
