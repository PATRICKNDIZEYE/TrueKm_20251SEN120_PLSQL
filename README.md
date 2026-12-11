# TrueKm: Vehicle Inspection History and Odometer Fraud Detection System

| | |
|---|---|
| **Student** | Patrick Ndizeye |
| **Student ID** | 20251SEN120 |
| **Course** | INSY 8311 — Database Development with PL/SQL |
| **Instructor** | Eric Maniraguha |
| **Group** | C |
| **PDB name** | `c_20251sen120_patrick_tkm_db` |
| **Repository** | https://github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL |
| **Keywords** | odometer fraud, inspection history, vehicle verification |

> Status: **Phases 0–III are complete**. Sections marked _to be completed_ are filled in during later phases.

## Problem statement

Used-car buyers are hurt most: they pay for a car whose real mileage they cannot check. Garages and insurers are hurt too, because repair advice and cover depend on a mileage figure that may be false; insurers are already testing photo-based odometer reading (Rosacker et al., 2021). The fraud is simple. A seller rolls the odometer back between two inspections, and there is no single history for the buyer to check. In the EU, up to 50% of cross-border used cars are estimated to have manipulated odometers, adding about €3,000 per car and costing at least €1.31 billion (Heflich, 2018). A database is the fix because readings are recorded over time for each vehicle, and a trigger can catch a new reading that is lower than the previous one. A lower reading can also be a typing error (Wilson et al., 2013), so TrueKm records an alert for review instead of deleting it.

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

**Rwanda context and why UK data.** UNEP's 2020 study, as reported by Down To Earth (Pandey, 2020), found Rwanda had no age limit on imported light-duty vehicles, and that 5.6 million of 14 million used light-duty vehicles exported by the EU, Japan and the US in 2015–2018 went to Africa. I found no public Rwandan odometer or inspection dataset, so TrueKm uses UK MOT data, which has the same structure a Rwandan inspection centre would produce.

UK Department for Transport / DVSA **Anonymised MOT tests and results**, a real dataset of MOT tests with make, model, odometer reading and failure reasons. Link: https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test
Licence on the page: UK Open Government Licence. Contains no names or registration plates. Details, fields and caveats: [data/dataset_card.md](data/dataset_card.md). The full dataset is large (the 2023 results ZIP alone is about 1.2 GB), so a sample will be loaded.

## Innovation

**Option: User interface.** A **Streamlit** app using the **python-oracledb** driver. The app calls the PL/SQL procedures and functions. It only displays data and sends input; the rules (rollback check, alerts, audit) stay in PL/SQL.
Why Streamlit rather than Flask: the app is a form plus tables and charts, which Streamlit builds in plain Python with no HTML templates or routes. This keeps the effort on the database. Flask is a good fallback if I need finer control of pages.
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

## Phase I – Business Process Modeling

### Selected Business Process
**Vehicle Inspection Recording, Odometer Rollback Detection, and History Verification** — This process models how periodic vehicle inspections and odometer readings are entered by inspectors via the Streamlit interface, validated automatically by Oracle PL/SQL triggers against prior `INSPECTION` records, escalated to compliance officers via `ODOMETER_ALERT` and `AUDIT_LOG` when a lower reading is detected, and retrieved by used-car buyers as a verified history and risk report.

[![TrueKm Business Process Diagram](docs/business_process/business_process_diagram.png)](docs/business_process/business_process_diagram.png)

Click the image or the published link for the interactive version.

### Modeling Tool Used
- **Tool:** diagrams.net (draw.io)

### Deliverables
- **Published Interactive Diagram:** [View TrueKm Business Process Diagram](https://viewer.diagrams.net/?tags=%7B%7D&lightbox=1&viewer-ui=classic&highlight=0000ff&edit=_blank&layers=1&nav=1&title=Business_Process_Diagram&dark=auto#Uhttps%3A%2F%2Fdrive.google.com%2Fuc%3Fid%3D1d5ttdqz6xLeGmROLhM-MBDTJopRWm9QE%26export%3Ddownload)
- **Diagram PDF:** [docs/business_process/business_process_diagram.pdf](docs/business_process/business_process_diagram.pdf)
- **One-Page Explanation:** [docs/business_process/business_process_explanation.pdf](docs/business_process/business_process_explanation.pdf)

## Phase II – Data Sourcing, Normalization and Logical Design

- **Data:** [data/dataset_card.md](data/dataset_card.md): source, licence, extract (4,815 tests, 6,956 failure items) and quality counts. Raw files in `data/raw/` are never edited.
- **Normalization:** [docs/design/normalization.md](docs/design/normalization.md): UNF → 1NF → 2NF → 3NF with real rows, functional dependencies checked against the data (`scripts/check_fds.py`), the field mapping (Phase IV cleaning checklist) and the in-class walkthrough.
- **Data dictionary:** [docs/design/data_dictionary.md](docs/design/data_dictionary.md): 14 tables in 3NF, every column with meaning, keys, required/unique, rules and source.
- **ERD (crow's-foot):** generated by [docs/design/erd.py](docs/design/erd.py).

[![TrueKm logical ERD](docs/design/erd.png)](docs/design/erd.png)

## Phase III – Database (PDB) creation

- **PDB:** `c_20251sen120_patrick_tkm_db` (in the local Oracle XE 21c container `oracle-xe`)
- **Admin user:** `patrick_admin` (DBA role; default tablespace `tkm_data`, temporary `tkm_temp`)
- **Tablespaces:** `tkm_data` 100M (autoextend +10M, max 1G), `tkm_idx` 50M (+10M, max 500M), `tkm_temp` temporary 50M (+10M, max 500M)
- **Archive log:** ARCHIVELOG enabled on the CDB (local installation only), explained in `04_archive_log.sql`

**Start the environment**

```
colima start oracle
docker start oracle-xe
```

**Run order** (from the repo root; scripts prompt for passwords at run time, none are stored in the repo):

1. `database/setup/01_create_pdb.sql` – create/open/save the PDB and set the EM Express HTTPS port 5520
2. `database/setup/02_create_user.sql` – create `patrick_admin`, grant DBA
3. `database/setup/03_tablespaces.sql` – tablespaces, user defaults and quotas
4. `database/setup/04_archive_log.sql` – show mode, enable ARCHIVELOG (restarts the whole CDB)
5. `database/setup/05_verify.sql` – verification queries, connects as `patrick_admin`

Example: `sqlplus / as sysdba @database/setup/01_create_pdb.sql` (05 uses `sqlplus /nolog @database/setup/05_verify.sql`). Spooled outputs are in `screenshots/phase3_<nn>_output.txt`.

**EM Express:** https://localhost:5520/em – user `patrick_admin`, password `<your_password>`, container name `c_20251sen120_patrick_tkm_db` if asked.

**EM Express screenshots:**

![EM Express Database Home for the PDB](screenshots/phase3_em_home.png)

EM Express Database Home for `c_20251sen120_patrick_tkm_db`, logged in as `patrick_admin`.

![EM Express Tablespace page](screenshots/phase3_em_tablespaces.png)

EM Express Tablespace page listing SYSAUX, SYSTEM, TEMP, TKM_DATA, TKM_IDX, TKM_TEMP and UNDOTBS1.

![EM Express TKM tablespaces with their datafiles](screenshots/phase3_em_tablespaces_datafiles.png)

EM Express tablespace tree with the datafiles of TKM_DATA (`tkm_data01.dbf`), TKM_IDX (`tkm_idx01.dbf`) and TKM_TEMP (`tkm_temp01.dbf`).

> **Note:** EM Express 21c shows 'UNLIMITED' in its Max Size column even for the datafiles. The real per-file limits (TKM_DATA 1024 MB, TKM_IDX 500 MB, TKM_TEMP 500 MB, next 10 MB) are shown by dba_data_files/dba_temp_files in screenshots/phase3_05_output.txt.

## Phase IV – Tables, data loading and validation

**Part A – Design and build (done)**

- Final design and justification: [`docs/design/data_dictionary.md`](docs/design/data_dictionary.md) (Phase IV section: tables, 3NF, keys, column dictionary, referential actions, foreign-key decision table, key updates, indexes, views)
- ERD: [`docs/design/erd.png`](docs/design/erd.png), source [`docs/design/erd.py`](docs/design/erd.py) (reads the data dictionary, so picture and tables cannot drift; run `python3 docs/design/erd.py`). A SQL Developer Data Modeler version (reverse-engineered from the created tables) will be added by the student.
- DDL, run as `patrick_admin` in `c_20251sen120_patrick_tkm_db` (tables in `TKM_DATA`, indexes in `TKM_IDX`), in this order:
  1. [`database/ddl/00_drop_all.sql`](database/ddl/00_drop_all.sql) – drop this project's views and tables (re-runnable build)
  2. [`database/ddl/01_create_tables.sql`](database/ddl/01_create_tables.sql) – 14 tables, parents first
  3. [`database/ddl/02_constraints.sql`](database/ddl/02_constraints.sql) – named PK, UNIQUE, CHECK and FK constraints (1 CASCADE, 2 SET NULL, 15 NO ACTION)
  4. [`database/ddl/03_indexes.sql`](database/ddl/03_indexes.sql) – FK, composite and function-based indexes
  5. [`database/ddl/04_views.sql`](database/ddl/04_views.sql) – `vw_vehicle_history` (WITH READ ONLY), `vw_inspections_per_month`, `vw_alerts_summary`
  6. [`database/ddl/05_verify_ddl.sql`](database/ddl/05_verify_ddl.sql) – constraint/index/view listing
- `sh database/ddl/run_all.sh` runs 00–05 and spools the result (password prompted at run time, never stored). Output: [`screenshots/phase4_ddl_output.txt`](screenshots/phase4_ddl_output.txt)

**Part B – Data loading, constraint/cascade tests, view results and execution plans (in progress)**

| Step | Status |
|------|--------|
| Staging load, cleaning, load into tables (`database/dml/05–07`) | in progress |
| Constraint, cascade and validation tests (`database/tests/08–10`) | in progress |
| View results and index execution plans (before/after) | in progress |

## Later sections

| Section | Status |
|---------|--------|
| How to run (scripts in order) | _to be completed_ |
| PL/SQL, triggers and security summary | _to be completed_ |
| Data pipeline, challenges, future work | _to be completed_ |

## References (APA)

Department for Transport. (2024). *Anonymised MOT tests and results* [Data set]. data.gov.uk. https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

GOV.UK. (n.d.). *Check the MOT history of a vehicle*. https://www.gov.uk/check-mot-history

Heflich, A. (2018). *Odometer manipulation in motor vehicles in the EU: European added value assessment* (PE 615.637). European Parliamentary Research Service. https://www.europarl.europa.eu/thinktank/en/document/EPRS_STU(2018)615637

Oracle. (n.d.). CREATE TRIGGER statement. In *Oracle Database PL/SQL language reference, 19c*. https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/CREATE-TRIGGER-statement.html

Pandey, K. (2020, October 30). Used vehicles on Africa's roads: UN report flags environment concerns. *Down To Earth*. https://www.downtoearth.org.in/amp/story/africa/used-vehicles-on-africa-s-roads-un-report-flags-environment-concerns-74024

Rosacker, T., Prabhudesai, K., Desai, H., Vengateshwaran, N., & Valsaraj, V. (2021). *Automated vehicle odometer reading using SAS for AI & computer vision* (Paper 1132-2021). SAS Institute. https://communities.sas.com/kntur85557/attachments/kntur85557/proceedings-2021/26/2/Paper%201132-2021_Automated%20Vehicle%20Odometer%20Reading%20Using%20SAS%20AI%20&%20Computer%20Vision.pdf

Wilson, R. E., Cairns, S., Notley, S., Anable, J., Chatterton, T., & McLeod, F. (2013). Techniques for the inference of mileage rates from MOT data. *Transportation Planning and Technology, 36*(1), 130–143. https://doi.org/10.1080/03081060.2012.745768
