# TrueKm: Vehicle Inspection History and Odometer Fraud Detection System

| | |
|---|---|
| **Student** | Patrick Ndizeye |
| **Student ID** | 20251SEN120 |
| **Course** | INSY 8311 — Database Development with PL/SQL |
| **Instructor** | Eric Maniraguha |
| **Group** | _[to be filled in]_ |
| **PDB name** | _to be completed (Phase III)_ |
| **Repository** | https://github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL |
| **Keywords** | odometer fraud, inspection history, vehicle verification |

> Status: **Phase 0 (research, data source, proposal)**. Sections marked _to be completed_ are filled in during later phases.

## Problem statement

A used-car buyer cannot easily verify a vehicle's real mileage. A seller can wind the odometer back, and the buyer usually sees only the number on the dashboard. Research on cross-border trade in the EU estimates that up to 50% of used cars traded across borders have manipulated odometers, with an average value gain of about €3,000 per car (Heflich, 2018). Public services such as GOV.UK's MOT history show past readings, but they do not check them or warn the buyer when a reading goes down.

## Proposed solution

TrueKm is an Oracle PL/SQL database that stores vehicle inspection and odometer records. Triggers and procedures check every new reading against the vehicle's earlier readings and record an alert when a reading is lower. A buyer enters a vehicle ID in a simple web app and gets a verified history report: past tests, readings over time, alerts and a risk level.

## Objectives

**Main objective:** Design and build an Oracle PL/SQL system that records vehicle inspection history and detects odometer rollback, so a used-car buyer can see a verified mileage report.

**Specific objectives:**

1. Load a sample of the DVSA anonymised MOT data into normalised (3NF) Oracle tables, and validate it (units, zero and missing readings).
2. Implement a trigger that compares each new odometer reading with the vehicle's previous reading, and blocks or flags a lower one.
3. Write a PL/SQL package with procedures and functions to record an inspection, compute a mileage-consistency risk score and produce a vehicle history report.
4. Keep an audit log of denied or flagged actions (who, what, when) using triggers.
5. Build a simple Streamlit app, connected to the Oracle database, that lets a user enter an inspection and view a history report by calling the PL/SQL code.

## Data source

UK Department for Transport / DVSA **Anonymised MOT tests and results**, a real dataset of MOT tests with make, model, odometer reading and failure reasons. Link: https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test
Licence on the page: UK Open Government Licence. Contains no names or registration plates. Details, fields and caveats: [data/dataset_card.md](data/dataset_card.md). The full dataset is large (the 2023 results ZIP alone is about 1.2 GB), so a sample will be loaded.

## Innovation

**Option: User interface.** A **Streamlit** app using the **python-oracledb** driver. The app calls the PL/SQL procedures and functions. It only displays data and sends input; the rules (rollback check, alerts, audit) stay in PL/SQL.
Why Streamlit rather than Flask: the app is a form plus tables and charts, which Streamlit builds in plain Python with no HTML templates or routes. This keeps the effort on the database. Flask is a good fallback if I need finer control of pages. python-oracledb's default Thin mode needs no Oracle Client install (python-oracledb docs).
_Details, run steps and screenshots: to be completed (Phase VII, `innovation/`)._

## Planned tables (draft, to be normalised in Phase II)

| Table | Purpose |
|-------|---------|
| `VEHICLE` | One row per anonymous vehicle: make, model, fuel type, first use date |
| `VEHICLE_MODEL` / `FUEL_TYPE` / `TEST_CLASS` | Lookup tables (reduce repetition, 3NF) |
| `POSTCODE_AREA` | Test location (area only) |
| `INSPECTION` | One row per MOT test: vehicle, date, type, result, odometer reading, unit, area |
| `FAILURE_ITEM` and `REJECTION_REASON` | Reasons for failure per test, and their descriptions |
| `ODOMETER_ALERT` | Flagged readings: previous and new reading, status (open / reviewed) |
| `AUDIT_LOG` | Denied and flagged actions with user and time |

## Planned PL/SQL features

| Feature | Where it is used |
|---------|------------------|
| Procedure `record_inspection` | Saves a new test from the app and checks the reading |
| Procedure `load_sample` (bulk) | Moves staged MOT rows into the final tables |
| Function `get_last_reading` | Returns a vehicle's latest earlier reading |
| Function `rollback_risk_score` | Gives a risk level from the vehicle's reading history |
| Procedure `vehicle_history_report` | Returns the report shown to the buyer |
| Explicit cursor | Walks a vehicle's inspections in date order to find drops and unusual jumps |
| Package `truekm_pkg` | Groups the above |
| Trigger on `INSPECTION` | Blocks (when entered through the app) or flags (during bulk load) a reading lower than the previous one; designed to avoid the "mutating table" error |
| Audit trigger | Writes denied and flagged actions to `AUDIT_LOG` |
| Exception handling | Named exceptions for rollback, unknown vehicle and bad unit |

## Repository layout (Phase 0 subset)

```
README.md
data/            raw/ · dataset_card.md
docs/research/   research_log.md
docs/proposal/   proposal.md
docs/presentation/ outline.md
```
Later folders (`database/`, `plsql/`, `queries/`, `tests/`, `innovation/`, `screenshots/`, `docs/design/` ...) will be added in their phases.

## Later sections

| Section | Status |
|---------|--------|
| Business process (Phase I) | _to be completed_ |
| Database design, ERD and data dictionary (Phase II) | _to be completed_ |
| How to run (scripts in order) | _to be completed_ |
| PL/SQL, triggers and security summary | _to be completed_ |
| Data pipeline, challenges, future work | _to be completed_ |

## References (APA)

Department for Transport. (2023). *MOT testing data user guide (post-May 2018)* (Version 5.1) [Data documentation]. https://data.dft.gov.uk/anonymised-mot-test/test_data/mot-testing-data-user-guide-v5.1.odt

Department for Transport. (2024). *Anonymised MOT tests and results* [Data set]. data.gov.uk. https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

GOV.UK. (n.d.). *Check the MOT history of a vehicle*. https://www.gov.uk/check-mot-history

Heflich, A. (2018). *Odometer manipulation in motor vehicles in the EU: European added value assessment* (PE 615.637). European Parliamentary Research Service. https://www.europarl.europa.eu/thinktank/en/document/EPRS_STU(2018)615637

Oracle. (n.d.-a). CREATE TRIGGER statement. In *Oracle Database PL/SQL language reference, 19c*. https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/CREATE-TRIGGER-statement.html

Oracle. (n.d.-b). Introduction to the Python driver for Oracle Database. In *python-oracledb documentation*. https://python-oracledb.readthedocs.io/en/latest/user_guide/introduction.html

Rosacker, T., Prabhudesai, K., Desai, H., Vengateshwaran, N., & Valsaraj, V. (2021). *Automated vehicle odometer reading using SAS for AI & computer vision* (Paper 1132-2021). SAS Institute. https://communities.sas.com/kntur85557/attachments/kntur85557/proceedings-2021/26/2/Paper%201132-2021_Automated%20Vehicle%20Odometer%20Reading%20Using%20SAS%20AI%20&%20Computer%20Vision.pdf

Wilson, R. E., Cairns, S., Notley, S., Anable, J., Chatterton, T., & McLeod, F. (2013). Techniques for the inference of mileage rates from MOT data. *Transportation Planning and Technology, 36*(1), 130–143. https://doi.org/10.1080/03081060.2012.745768
