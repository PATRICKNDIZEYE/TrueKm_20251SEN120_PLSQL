<p align="center"><img src="assets/brand/truekm_logo.png" alt="TrueKm logo" width="260"></p>

# TrueKm: Vehicle Inspection History and Odometer Fraud Detection System

| | |
|---|---|
| **Title** | TrueKm: Vehicle Inspection History and Odometer Fraud Detection System |
| **Student** | Patrick Ndizeye, ID 20251SEN120, Group C |
| **Course** | INSY 8311, Database Development with PL/SQL (Instructor: Eric Maniraguha) |
| **PDB name** | `c_20251sen120_patrick_tkm_db` (Oracle XE 21c, admin user `patrick_admin`) |
| **Repository** | https://github.com/PATRICKNDIZEYE/patrick_20251SEN120_trueKm |

Full phase-by-phase details: [docs/PHASE_DETAILS.md](docs/PHASE_DETAILS.md)

Presentation & demo guide: [docs/PRESENTATION_GUIDE.md](docs/PRESENTATION_GUIDE.md)

## 1. Problem and objectives

Used-car buyers cannot check a vehicle's real mileage. A seller can roll the odometer back between two inspections, and no single history exists to expose it. TrueKm is an Oracle PL/SQL database that stores inspection and odometer records, flags any reading lower than the previous one with a trigger, and shows the buyer a verified history report in a simple app.

- Load a sample of the DVSA MOT data into 3NF Oracle tables and validate it.
- Flag each reading that is lower than the vehicle's previous reading.
- Provide a PL/SQL package to record inspections, score risk and report history.
- Keep an audit log of allowed and denied changes, written by triggers.
- Provide a Streamlit app that calls the PL/SQL code.

## 2. Data source

- **Dataset:** DfT / DVSA [Anonymised MOT tests and results](https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test)
- **Licence:** UK Open Government Licence
- **Size:** sample of 4,815 tests, 6,956 failure items and 2,162 vehicles (about 0.57 MB, in `data/raw/`)
- **Dataset card:** [data/dataset_card.md](data/dataset_card.md)

## 3. Business process (Phase I)

Modelled in diagrams.net (draw.io): [published interactive diagram](https://viewer.diagrams.net/?tags=%7B%7D&lightbox=1&viewer-ui=classic&highlight=0000ff&edit=_blank&layers=1&nav=1&title=Business_Process_Diagram&dark=auto#Uhttps%3A%2F%2Fdrive.google.com%2Fuc%3Fid%3D1d5ttdqz6xLeGmROLhM-MBDTJopRWm9QE%26export%3Ddownload), [PDF](docs/business_process/business_process_diagram.pdf), [explanation](docs/business_process/business_process_explanation.pdf).

[![TrueKm Business Process Diagram](docs/business_process/business_process_diagram.png)](docs/business_process/business_process_diagram.png)

## 4. Database design

14 tables in 3NF. See the [data dictionary](docs/design/data_dictionary.md) and [normalization](docs/design/normalization.md).

[![TrueKm final ERD](docs/design/erd.png)](docs/design/erd.png)

## 5. How to run

Run from the repository root. Passwords are never stored: type them when prompted or set `TKM_PWD`. Start the database first: `colima start oracle && docker context use colima-oracle && docker start oracle-xe`. Copy and connect steps: [docs/PHASE_DETAILS.md](docs/PHASE_DETAILS.md#6-how-to-run-every-script-in-order).

1. [`database/setup/01–05`](database/setup/): PDB, user, tablespaces, archive log, verify (SYSDBA, then `patrick_admin`)
2. [`database/ddl/`](database/ddl/): `00_drop_all` → `05_verify_ddl`, or `sh database/ddl/run_all.sh`
3. [`database/dml/`](database/dml/): `05_staging_load` → `06_clean` → `07_load_tables` (after [`06_staging_directory_sys.sql`](database/setup/06_staging_directory_sys.sql))
4. [`database/tests/`](database/tests/): `08_constraint_tests` → `09_cascade_tests` → `10_validation`
5. [`plsql/run_all.sql`](plsql/run_all.sql): support tables, functions, package, procedure, analytics
6. [`plsql/triggers/run_all.sql`](plsql/triggers/run_all.sql): holidays, security package, triggers
7. [`security/`](security/): `run_security.sh security/01…05_*.sql` (needs `TKM_PWD`, `TKM_INSPECTOR_PWD`, `TKM_BUYER_PWD`)
8. [`tests/`](tests/): `01…07`, then `phase6_01…03` (results: [tests/test_results.md](tests/test_results.md))
9. [`trace/`](trace/): `TKM_PWD=… trace/run_trace.sh patrick_admin trace/01_txn1_buyer_read.sql`, then `02`, `03` ([trace/README.md](trace/README.md))
10. App: `cd innovation && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then `export TKM_DB_PASSWORD=… && .venv/bin/streamlit run app.py` (http://localhost:8501)

## 6. PL/SQL, triggers and security

- **Package `truekm_pkg`:** `record_inspection`, `review_alert`, `vehicle_history_report`, `rollback_risk_score`, plus standalone functions and `rescan_history` (cursor, `BULK COLLECT`, `FORALL`). Design answers: [plsql/README.md](plsql/README.md).
- **Window functions:** `LAG`, `RANK`, running `SUM`/`AVG`, `NTILE`, `LEAD` in [plsql/analytics/](plsql/analytics/).
- **Triggers:** no INSERT, UPDATE or DELETE on weekdays or public holidays (ORA-20101, ORA-20102). Four simple triggers plus the compound trigger `trg_inspection_compound`.
- **Audit log:** `AUDIT_LOG` records every ALLOWED and DENIED attempt ([queries/05_audit_log.sql](queries/05_audit_log.sql)).
- **Access control:** three roles; the buyer can read only the view `vw_vehicle_history`.
- **SQL injection:** `SEARCH_VEHICLES` uses binds, `DBMS_ASSERT` and a whitelist; the app uses binds only.
- **Report:** [docs/phase6_report.pdf](docs/phase6_report.pdf).

## 7. Innovation

A Streamlit user interface on the PDB: buyers view history and risk, inspectors record tests through `truekm_pkg`, compliance reviews alerts. The rules stay in the database. Source and run steps: [innovation/](innovation/).

![Buyer page of the TrueKm app](innovation/screenshots/page1_buyer.png)

## 8. Data pipeline

Eight stages from the DfT source to the buyer's report ([docs/pipeline/](docs/pipeline/)).

![TrueKm data pipeline](docs/pipeline/data_pipeline.png)

## 9. Challenges and future work

**Challenges**

- The MOT data has no km/miles column, so units cannot be validated per row.
- Same-day tests have no order: test_id order gives 52 alerts, raw-file order gives 11 (chosen and documented).
- Oracle XE is an Intel image, so it runs emulated on an Apple Silicon Mac.
- The weekday rule needed a session test clock to be shown on a weekend.

**Future work**

- Add a unit column and convert pre-2022 readings.
- Add a tolerance setting for small same-day drops.
- Schedule a nightly rescan with `DBMS_SCHEDULER`.
- Use a least-privilege app account with user login.

## 10. References (APA)

Department for Transport. (2024). *Anonymised MOT tests and results* [Data set]. data.gov.uk. https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

GOV.UK. (n.d.). *Check the MOT history of a vehicle*. https://www.gov.uk/check-mot-history

Heflich, A. (2018). *Odometer manipulation in motor vehicles in the EU: European added value assessment* (PE 615.637). European Parliamentary Research Service. https://www.europarl.europa.eu/thinktank/en/document/EPRS_STU(2018)615637

Oracle. (n.d.). CREATE TRIGGER statement. In *Oracle Database PL/SQL language reference, 19c*. https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/CREATE-TRIGGER-statement.html

Pandey, K. (2020, October 30). Used vehicles on Africa's roads: UN report flags environment concerns. *Down To Earth*. https://www.downtoearth.org.in/amp/story/africa/used-vehicles-on-africa-s-roads-un-report-flags-environment-concerns-74024

Rosacker, T., Prabhudesai, K., Desai, H., Vengateshwaran, N., & Valsaraj, V. (2021). *Automated vehicle odometer reading using SAS for AI & computer vision* (Paper 1132-2021). SAS Institute. https://communities.sas.com/kntur85557/attachments/kntur85557/proceedings-2021/26/2/Paper%201132-2021_Automated%20Vehicle%20Odometer%20Reading%20Using%20SAS%20AI%20&%20Computer%20Vision.pdf

Wilson, R. E., Cairns, S., Notley, S., Anable, J., Chatterton, T., & McLeod, F. (2013). Techniques for the inference of mileage rates from MOT data. *Transportation Planning and Technology, 36*(1), 130–143. https://doi.org/10.1080/03081060.2012.745768

Oracle. (n.d.). *python-oracledb documentation*. https://python-oracledb.readthedocs.io/

Streamlit. (n.d.). *Streamlit documentation*. https://docs.streamlit.io/

## 11. Live demo (weekend)

Start Docker, then the app (step 10 above). Demo order:

1. Open the GitHub repository and this README.
2. Show the PDB: `SELECT SYS_CONTEXT('USERENV','CON_NAME') FROM dual;` → `C_20251SEN120_PATRICK_TKM_DB`.
3. Run `truekm_pkg.record_inspection` and `rollback_risk_score` for vehicle 543620007.
4. Run `EXEC truekm_security_pkg.set_test_clock(DATE '2026-12-14')`, try an INSERT (ORA-20101), show the DENIED row in `AUDIT_LOG`, then `EXEC truekm_security_pkg.clear_test_clock`.
5. Show the app (Buyer → Inspector → Compliance → Audit log) and the pipeline.

Reset afterwards, on a weekend: [`database/tests/99_reset_demo_data.sql`](database/tests/99_reset_demo_data.sql).
