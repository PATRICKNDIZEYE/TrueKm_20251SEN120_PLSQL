# Presentation Outline — TrueKm (12 slides, Phase 0)

Speaker: Patrick Ndizeye (20251SEN120). Slide file: [TrueKm_Phase0_Presentation.pptx](TrueKm_Phase0_Presentation.pptx), built from this outline (12 slides). Slide 3 motivation is a first-person draft for Patrick to edit.

## Slide 1 — Title
- TrueKm: Vehicle Inspection History and Odometer Fraud Detection System
- Patrick Ndizeye · 20251SEN120 · Group C · INSY 8311 Database Development with PL/SQL · Instructor Eric Maniraguha
- GitHub: https://github.com/PATRICKNDIZEYE/TrueKm_20251SEN120_PLSQL

## Slide 2 — Background and problem
- Who: used-car buyers (and honest sellers, garages, inspectors).
- Problem: a buyer cannot verify real mileage; odometers can be wound back.
- Why it matters: EU study estimates up to 50% of cross-border used cars are manipulated, about €3,000 value gain per car (Heflich, 2018). Higher mileage means hidden wear and repair cost.

## Slide 3 — Motivation
- Why this project: buying a used car is a major purchase and mileage is the first thing buyers check.
- Real inspection data exists but is not checked automatically.
- Fits the course: triggers, procedures, cursors, packages, audit all have a natural job.
- Personally: I wanted a project where the database itself protects people, not just stores records, and mileage fraud is a clear case where a rule in a trigger can warn a buyer before they pay.

## Slide 4 — Objectives
- **Main:** build an Oracle PL/SQL system that stores inspection history and detects odometer rollback so a buyer sees a verified report.
- Specific: (1) load and validate sample MOT data in 3NF tables; (2) trigger that flags/blocks a lower reading; (3) package for recording inspections, risk score and report; (4) audit log; (5) Streamlit app connected to Oracle.

## Slide 5 — Research: existing solutions and gaps
- GOV.UK MOT history: shows readings per test, no automatic check, plate lookup only.
- Belgian Car-Pass (described in Heflich, 2018): central readings from inspection centres and garages, reported 97% fraud reduction; shows the approach works but is a national system.
- Wilson et al. (2013): cleaned MOT data and dropped lower readings; a drop may be a typing error, so TrueKm flags for review.
- Rosacker et al. (2021): reads odometer from photos (88.3% detection accuracy); does not check history.
- Gap: no small, open, rule-based history check with an audit trail.

## Slide 6 — Data source
- DfT Anonymised MOT tests and results, data.gov.uk; licence: UK Open Government Licence (as stated on the page).
- Size: 2005–2023 yearly files; 2023 results ZIP about 1.2 GB; a sample of a few hundred thousand tests will be loaded.
- Fields (2023 file header): test_id, vehicle_id, test_date, test_class_id, test_type, test_result, test_mileage, postcode_area, make, model, colour, fuel_type, cylinder_capacity, first_use_date.
- Sample (real rows, 2023 file; vehicle_id | date | type | result | mileage | make model | first use):
- 838565361 | 2023-01-02 | NT | P | 179,357 | TOYOTA PRIUS + | 2016-06-17
- 606755010 | 2023-01-02 | NT | F | 65,810 | TOYOTA PRIUS | 2007-03-28
- 606755010 | 2023-01-02 | RT | P | 65,810 | TOYOTA PRIUS | 2007-03-28 (same car re-tested: history links by vehicle_id)
- 484499974 | 2023-01-01 | NT | P | 300,072 | TOYOTA PRIUS | 2008-09-13
- No names or plates. Caveats: some pre-2022 mileage in km; 0 = missing.

## Slide 7 — Proposed solution and innovation
- Solution: Oracle database + PL/SQL rules + buyer history report.
- Innovation option: **User interface** with **Streamlit** + python-oracledb. The app calls PL/SQL procedures; rules stay in the database.
- Why Streamlit over Flask: forms, tables and charts in plain Python with no templates; Flask is the fallback.

## Slide 8 — Planned database
- Main tables: VEHICLE, INSPECTION, FAILURE_ITEM / REJECTION_REASON, ODOMETER_ALERT, AUDIT_LOG, lookups (VEHICLE_MODEL, FUEL_TYPE, TEST_CLASS, POSTCODE_AREA).
- Relations: VEHICLE 1—N INSPECTION; INSPECTION 1—N FAILURE_ITEM; INSPECTION 1—0..1 ODOMETER_ALERT.
- Simple relationship sketch only; the ERD comes in Phase II.

## Slide 9 — PL/SQL approach (where each feature is used)
- **Trigger** on INSPECTION: blocks an odometer reading lower than the previous inspection when entered through the app; during bulk load it flags it in ODOMETER_ALERT instead.
- **Audit trigger:** writes every blocked or flagged reading to AUDIT_LOG with user and time.
- **Procedure `record_inspection`:** called by the app when a garage enters a test.
- **Procedure `vehicle_history_report`:** returns the report the buyer sees.
- **Function `get_last_reading`:** used by the trigger/procedure to compare readings.
- **Function `rollback_risk_score`:** turns a vehicle's history into a risk level shown in the report.
- **Cursor:** walks one vehicle's inspections in date order to spot drops and unusual jumps.
- **Package `truekm_pkg`:** groups the above so the app has one entry point.
- **Exceptions:** `e_odometer_rollback` stops a bad entry with a clear message; a no-data handler answers "vehicle not found".

## Slide 10 — Expected results
- Live demo: enter a normal inspection (accepted), enter a lower reading (blocked and in audit log).
- Open a vehicle's report with readings, alerts and risk level.
- Query showing flagged readings from the loaded MOT sample.

## Slide 11 — Future improvements and limitations
- Limitations: a lower reading may be a typing error, not fraud (Wilson et al., 2013); units mix miles and km before 2022; only readings in the data are checked, so a car never tested twice cannot be verified; sample, not full dataset.
- Future: more data sources (garages, services), photo capture of the odometer, scheduled nightly checks, Rwanda inspection data.

## Slide 12 — References (APA)
- The eight APA references listed in `README.md` (DfT 2023, 2024; GOV.UK n.d.; Heflich 2018; Oracle n.d.-a, n.d.-b; Rosacker et al. 2021; Wilson et al. 2013).
