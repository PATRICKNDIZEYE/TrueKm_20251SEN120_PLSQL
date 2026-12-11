# Phase I: Business Process Modeling — TrueKm

**Student:** Patrick Ndizeye (20251SEN120) | **Course:** INSY 8311 (Group C) | **Instructor:** Eric Maniraguha  
**Selected Process:** Vehicle Inspection Recording and Odometer Fraud Detection

## 1. Process Overview and Importance
Used-car buyers often cannot tell whether a vehicle’s displayed mileage is genuine. Between periodic inspections, a dishonest seller can roll the odometer back to sell a high-mileage car at a higher price. This process explains how TrueKm records vehicle inspections, checks every new mileage reading against earlier records, reviews suspicious drops, and publishes verified histories and fraud warnings to buyers.

Its main objectives are to record every inspection in one database, automatically flag any reading lower than a previous one, distinguish honest typing mistakes from actual fraud without erasing audit history, and give buyers a clear history report. The expected outcome is a vehicle history record showing either a verified inspection or a confirmed fraud warning. For transport authorities and buyers, this reduces financial loss, improves road safety, and builds a reliable audit trail. *(Note: Because no public Rwandan inspection dataset is available, the UK DVSA/MOT dataset serves as an external data source to populate and test the database.)*

## 2. Actors and Responsibilities
* **Vehicle Inspector (Inspection Centre Staff):** Conducts the physical inspection, enters the vehicle ID, test outcome, and current odometer reading into the TrueKm app, and enters the corrected mileage as a new inspection if a typing mistake is reported.
* **TrueKm System (Streamlit App and Oracle PL/SQL Engine):** Looks up the vehicle’s previous mileage, saves valid inspections as `VERIFIED`, saves suspicious lower readings as `FLAGGED`, generates odometer alerts and audit logs, and compiles buyer history reports.
* **Compliance Officer (Inspection Centre Supervisor or Transport Authority Reviewer):** Reviews flagged alerts alongside the vehicle’s past mileage history to determine whether a drop is a clerical typing error or suspected odometer fraud, and updates the alert status.
* **Used-Car Buyer:** Queries TrueKm using a vehicle ID to view the verified mileage history and any confirmed fraud warnings before purchasing a vehicle.

## 3. How the Process Works (Flow, Decisions, and Data)
The process starts when a car arrives for inspection and the **Vehicle Inspector** enters the vehicle details, test result, and current odometer reading into the app (**Create**). The **TrueKm System** retrieves the car’s last recorded mileage (**Retrieve**) and evaluates the first decision: *Is the new mileage lower than the last recorded mileage?*

* **No (Normal):** The system saves the inspection with status `VERIFIED` (**Create**), making the reading immediately visible in the vehicle’s history report.
* **Yes (Rollback Detected):** The system saves the inspection with status `FLAGGED`, creates an open odometer alert, and writes an entry to the audit log (**Create**).

The alert moves to the **Compliance Officer**, who retrieves the flagged alert and full past mileage history (**Retrieve**) and evaluates the second decision: *Was it a typing error?*

* **Yes (Typing Error):** The officer updates the alert as a clerical error, archives the erroneous reading (`STATUS = 'ARCHIVED'`) without hard-deleting audit records (**Update / Archive**), and notifies the inspector. The inspector enters the corrected mileage as a new inspection (**Create**), which returns to the system mileage check.
* **No (Suspected Fraud):** The officer updates the alert to confirm an odometer fraud warning on the vehicle (**Update**). This confirmed warning is published on the vehicle’s history for buyers and recorded for transport authority compliance reporting.

Finally, the **Used-Car Buyer** views the vehicle history report—showing verified mileage records and any confirmed fraud warnings (**Retrieve**)—and the process ends.

## 4. Support for Operations and Management Decisions
In daily operations, automated PL/SQL checks remove manual mileage verification for normal inspections so supervisors only review genuine anomalies. For management, stored inspection statuses, alerts, and audit logs reveal fraud patterns by vehicle model or inspection area, supporting targeted audits and stronger buyer protection.