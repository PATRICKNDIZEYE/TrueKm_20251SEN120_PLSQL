# TrueKm: Vehicle Inspection History and Odometer Fraud Detection System

**Patrick Ndizeye · ID 20251SEN120 · INSY 8311 Database Development with PL/SQL · Instructor: Eric Maniraguha · Group: [to be filled in]**
GitHub: https://github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL

## Problem Statement

Used-car buyers cannot verify a vehicle's real mileage. A seller can wind back an odometer, and the buyer sees only the dashboard number. Heflich (2018) estimates that up to 50% of used cars traded across EU borders have manipulated odometers, adding about €3,000 to a car's value on average. The UK's free MOT history service shows past readings but does not analyse them (GOV.UK, n.d.). Research on MOT data also shows that a lower reading may be a data-entry error rather than fraud (Wilson et al., 2013), so a useful system must flag readings for review, not just discard them.

## Proposed Solution

TrueKm is an Oracle PL/SQL system that stores inspection and odometer records. When a reading is saved, a trigger compares it with the vehicle's previous reading. A lower reading is blocked or recorded as an alert, and every denied or flagged action goes to an audit log. A buyer enters a vehicle ID in a simple app and receives a verified history report: past tests, readings over time, alerts and a risk level.

**Main objective:** build a database that lets a buyer see a verified mileage history. **Specific objectives:** (1) load and validate a sample of real MOT data in 3NF tables; (2) implement the rollback trigger; (3) write a package that records inspections, scores risk and produces the report; (4) keep an audit log; (5) connect a Streamlit app to the database.

## Data Source

Anonymised MOT tests and results, UK Department for Transport (DfT, 2024): real MOT tests with make, model, odometer reading and failure reasons, 2005–2023. Licence on the page: UK Open Government Licence. It has no names or registration plates, only an anonymous vehicle ID and postcode area (DfT, 2023). The files are large (the 2023 results ZIP is about 1.2 GB), so a sample of a few hundred thousand tests will be loaded. Known issues to handle: some pre-2022 readings are in kilometres and a zero reading means missing (DfT, 2023).
https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

## Planned Tables

`VEHICLE`, `VEHICLE_MODEL`, `FUEL_TYPE`, `TEST_CLASS`, `POSTCODE_AREA`, `INSPECTION`, `FAILURE_ITEM`, `REJECTION_REASON`, `ODOMETER_ALERT`, `AUDIT_LOG`. A vehicle has many inspections; an inspection has many failure items; an inspection can raise an alert. The design will be normalised to 3NF in Phase II.

## Planned PL/SQL Features

- **Trigger** on `INSPECTION`: a BEFORE row trigger (Oracle, n.d.-a) blocks a reading lower than the previous one when entered through the app, and flags it during bulk load.
- **Procedures:** `record_inspection` (app entry), bulk loader, `vehicle_history_report`.
- **Functions:** `get_last_reading`, `rollback_risk_score`.
- **Cursor:** walks a vehicle's tests in date order to find drops and unusual jumps.
- **Package** `truekm_pkg` grouping the above; **exceptions** for rollback, unknown vehicle and bad unit.
- **Audit trigger** writing denied and flagged actions to `AUDIT_LOG`.

## Innovation

Option: **User interface.** A Streamlit app using the python-oracledb driver calls the PL/SQL procedures and shows the report. I chose Streamlit over Flask because the app is a form with tables and charts, which Streamlit builds in plain Python without templates or routes, leaving the effort on the database. python-oracledb's default Thin mode connects without an Oracle Client install (Oracle, n.d.-b). The app only shows and sends data; all rules stay in PL/SQL.

## References

Department for Transport. (2023). *MOT testing data user guide (post-May 2018)* (Version 5.1). https://data.dft.gov.uk/anonymised-mot-test/test_data/mot-testing-data-user-guide-v5.1.odt

Department for Transport. (2024). *Anonymised MOT tests and results* [Data set]. https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

GOV.UK. (n.d.). *Check the MOT history of a vehicle*. https://www.gov.uk/check-mot-history

Heflich, A. (2018). *Odometer manipulation in motor vehicles in the EU* (PE 615.637). European Parliamentary Research Service. https://www.europarl.europa.eu/thinktank/en/document/EPRS_STU(2018)615637

Oracle. (n.d.-a). CREATE TRIGGER statement. In *Oracle Database PL/SQL language reference, 19c*. https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/CREATE-TRIGGER-statement.html

Oracle. (n.d.-b). Introduction to the Python driver for Oracle Database. In *python-oracledb documentation*. https://python-oracledb.readthedocs.io/en/latest/user_guide/introduction.html

Wilson, R. E., Cairns, S., Notley, S., Anable, J., Chatterton, T., & McLeod, F. (2013). Techniques for the inference of mileage rates from MOT data. *Transportation Planning and Technology, 36*(1), 130–143. https://doi.org/10.1080/03081060.2012.745768
