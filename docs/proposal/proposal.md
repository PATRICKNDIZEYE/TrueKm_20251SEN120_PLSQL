# TrueKm: Vehicle Inspection History and Odometer Fraud Detection System

**Patrick Ndizeye · ID 20251SEN120 · INSY 8311 Database Development with PL/SQL · Instructor: Eric Maniraguha · Group: C**
GitHub: https://github.com/PATRICKNDIZEYE/patrick_20251SEN120_trueKm

## Problem Statement

Used-car buyers are hurt most: they pay for a car whose real mileage they cannot check. Garages and insurers are hurt too, because repair advice and cover depend on a mileage figure that may be false; insurers are already testing photo-based odometer reading (Rosacker et al., 2021). The fraud is simple. A seller rolls the odometer back between two inspections, and there is no single history for the buyer to check. In the EU, up to 50% of cross-border used cars are estimated to have manipulated odometers, adding about €3,000 per car and costing at least €1.31 billion (Heflich, 2018). A database is the fix because readings are recorded over time for each vehicle, and a trigger can catch a new reading that is lower than the previous one. A lower reading can also be a typing error (Wilson et al., 2013), so TrueKm records an alert for review instead of deleting it.

## Proposed Solution

TrueKm is an Oracle PL/SQL system that stores inspection and odometer records. A trigger compares each new reading with the vehicle's previous one; a lower reading is blocked or recorded as an alert, and denied or flagged actions go to an audit log. A buyer enters a vehicle ID in a simple app and gets a history report: tests, readings over time, alerts and a risk level.

**Objectives:** (1) load and validate real MOT data in 3NF tables; (2) implement the rollback trigger; (3) write a package that records inspections, scores risk and builds the report; (4) keep an audit log; (5) connect a Streamlit app.

## Data Source

Anonymised MOT tests and results, UK Department for Transport (DfT, 2024), 2005–2023. Licence on the page: UK Open Government Licence. No names or plates, only an anonymous vehicle ID and postcode area. A sample of the 1.2 GB 2023 file will be loaded. Known issues (see `data/dataset_card.md`): some pre-2022 readings are in kilometres, and zero means missing.

**Why UK data, and Rwanda context.** UNEP's 2020 study, as reported by Down To Earth (Pandey, 2020), found Rwanda had no age limit on imported light-duty vehicles. I found no public Rwandan odometer or inspection dataset; UK MOT data has the same structure a Rwandan inspection centre would produce.

## Planned Tables

`VEHICLE`, lookup tables, `INSPECTION`, `FAILURE_ITEM`, `REJECTION_REASON`, `ODOMETER_ALERT`, `AUDIT_LOG`; normalised to 3NF in Phase II.

## Planned PL/SQL Features

- **Trigger** on `INSPECTION` (BEFORE row; Oracle, n.d.): blocks a lower reading from the app, flags it in bulk load.
- **Procedures:** `record_inspection`, bulk loader, `vehicle_history_report`.
- **Functions:** `get_last_reading`, `rollback_risk_score`.
- **Cursor**, **package** `truekm_pkg`, named **exceptions**, and an **audit trigger**.

## Innovation

Option: **User interface.** A Streamlit app (python-oracledb driver) calls the PL/SQL procedures and shows the report. Streamlit suits a form with tables and charts in plain Python, unlike Flask which needs templates. All rules stay in PL/SQL.

## References

Department for Transport. (2024). *Anonymised MOT tests and results* [Data set]. data.gov.uk. https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test

GOV.UK. (n.d.). *Check the MOT history of a vehicle*. https://www.gov.uk/check-mot-history

Heflich, A. (2018). *Odometer manipulation in motor vehicles in the EU: European added value assessment* (PE 615.637). European Parliamentary Research Service. https://www.europarl.europa.eu/thinktank/en/document/EPRS_STU(2018)615637

Oracle. (n.d.). CREATE TRIGGER statement. In *Oracle Database PL/SQL language reference, 19c*. https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/CREATE-TRIGGER-statement.html

Pandey, K. (2020, October 30). Used vehicles on Africa's roads: UN report flags environment concerns. *Down To Earth*. https://www.downtoearth.org.in/amp/story/africa/used-vehicles-on-africa-s-roads-un-report-flags-environment-concerns-74024

Rosacker, T., Prabhudesai, K., Desai, H., Vengateshwaran, N., & Valsaraj, V. (2021). *Automated vehicle odometer reading using SAS for AI & computer vision* (Paper 1132-2021). SAS Institute. https://communities.sas.com/kntur85557/attachments/kntur85557/proceedings-2021/26/2/Paper%201132-2021_Automated%20Vehicle%20Odometer%20Reading%20Using%20SAS%20AI%20&%20Computer%20Vision.pdf

Wilson, R. E., Cairns, S., Notley, S., Anable, J., Chatterton, T., & McLeod, F. (2013). Techniques for the inference of mileage rates from MOT data. *Transportation Planning and Technology, 36*(1), 130–143. https://doi.org/10.1080/03081060.2012.745768
