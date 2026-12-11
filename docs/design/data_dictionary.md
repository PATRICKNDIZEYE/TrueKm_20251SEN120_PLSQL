# Data Dictionary — TrueKm logical design (Phase II)

Logical level only in this Phase II part (Oracle data types, sizes and the final tables are in the Phase IV section further down). Design and evidence: [`normalization.md`](normalization.md). Diagram: [`erd.png`](erd.png) (Phase II logical ERD; final ERD: [`erd.drawio`](erd.drawio)).

Legend: **PK** primary key, **FK** foreign key (→ parent table), **Req** = required (Y = NOT NULL), **Uniq** = unique on its own (a composite rule is stated in the table note). "Source" is the raw field (result file = `mot_test_result_sample.txt`, item file = `mot_test_item_sample.txt`, or a lookup file) or "system-generated".

## MAKE — a vehicle manufacturer
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| make_id | Identifier of the make | PK | Y | Y | positive whole number | system-generated |
| make_name | Name of the make, cleaned (upper-case, `HARLEY-DAVIDSON` spelling) | | Y | Y | non-blank, upper-case | result file `make` |

## MODEL — a model of one make
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| model_id | Identifier of the model | PK | Y | Y | positive whole number | system-generated |
| make_id | Make this model belongs to | FK → MAKE | Y | N | must exist in MAKE | result file `make` (looked up) |
| model_name | Model name, cleaned (upper-case) | | Y | N | non-blank, upper-case; unique together with make_id | result file `model` |

## FUEL_TYPE — fuel code lookup
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| fuel_type_code | 2-letter fuel code | PK | Y | Y | codes of `mdr_fuel_types.csv` (CN, DI, ED, EL, FC, GA, GB, GD, HY, LN, LP, OT, PE, ST) | `mdr_fuel_types.type_code` |
| fuel_type_name | Description of the fuel | | Y | Y | non-blank | `mdr_fuel_types.fuel_type` |

## VEHICLE — one physical vehicle (anonymous id)
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| vehicle_id | Anonymous vehicle id, same on all its tests | PK | Y | Y | positive whole number | result file `vehicle_id` |
| model_id | Model of the vehicle (and so its make) | FK → MODEL | Y | N | must exist in MODEL | result file `make`, `model` (looked up) |
| fuel_type_code | Fuel of the vehicle | FK → FUEL_TYPE | Y | N | must exist in FUEL_TYPE | result file `fuel_type` |
| colour | Colour | | Y | N | upper-case word | result file `colour` |
| cylinder_capacity | Engine size in cc; empty for electric vehicles | | N | N | positive whole number when present | result file `cylinder_capacity` (blank → NULL) |
| first_use_date | Date of first use | | Y | N | valid date; not after the vehicle's earliest test_date | result file `first_use_date` |

## TEST_TYPE — test type lookup
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| test_type_code | Code of the type of test | PK | Y | Y | EI, ES, NT, PL, PV, RT | `mdr_test_type.type_code` |
| test_type_name | Description (e.g. Normal Test, Re-Test) | | Y | Y | non-blank | `mdr_test_type.test_type` |

## TEST_OUTCOME — test result lookup
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| test_outcome_code | Code of the test result | PK | Y | Y | ABA, ABR, ABRVE, F, P, PRS, R | `mdr_test_outcome.result_code` |
| outcome_name | Description (e.g. Failed, Passed) | | Y | Y | non-blank | `mdr_test_outcome.result` |

## APP_USER — an application account (test accounts only)
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| user_id | Identifier of the account | PK | Y | Y | positive whole number | system-generated |
| username | Login name | | Y | Y | non-blank | system-generated (set when accounts are created) |
| role | What the user may do | | Y | N | INSPECTOR, COMPLIANCE_OFFICER, BUYER | system-generated |
| is_active | Whether the account may log in | | Y | N | Y or N | system-generated |

## INSPECTION — one MOT test of one vehicle on one date
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| inspection_id | Identifier of the inspection (the DfT test id) | PK | Y | Y | positive whole number | result file `test_id` |
| vehicle_id | Vehicle tested | FK → VEHICLE | Y | N | must exist in VEHICLE | result file `vehicle_id` |
| test_type_code | Type of test | FK → TEST_TYPE | Y | N | must exist in TEST_TYPE | result file `test_type` |
| test_outcome_code | Result of the test | FK → TEST_OUTCOME | Y | N | must exist in TEST_OUTCOME | result file `test_result` |
| test_date | Date of the test | | Y | N | valid date | result file `test_date` |
| test_class_id | Vehicle test class (4 = cars/light vehicles) | | Y | N | whole number (1, 2, 3, 4, 5, 7 in the sample) | result file `test_class_id` |
| odometer_reading | Odometer reading in miles; empty when none was recorded | | N | N | whole number ≥ 0 when present; a blank is NULL, never 0 | result file `test_mileage` (blank → NULL) |
| postcode_area | Postcode area of the test location (1–2 letters) | | Y | N | upper-case letters | result file `postcode_area` |
| status | Phase I status of the inspection | | Y | N | VERIFIED, FLAGGED, ARCHIVED. VERIFIED = reading not lower than the previous one; FLAGGED = lower, alert opened; ARCHIVED = erroneous reading closed as a typo (never deleted) | system-generated |
| recorded_by_user_id | App user who entered the inspection; empty for history loaded from the DfT file | FK → APP_USER | N | N | must exist in APP_USER when present | system-generated |
| created_at | When the row was added | | Y | N | date and time | system-generated |

## TEST_ITEM — item (component) hierarchy for rejection reasons
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| test_item_id | Identifier of the item | PK | Y | Y | whole number | `item_group.test_item_id` |
| parent_test_item_id | Item one level up (e.g. Rigid brake pipes → Brakes); empty for the root | FK → TEST_ITEM | N | N | must exist in TEST_ITEM | `item_group.parent_id` (0 on the root → NULL) |
| item_name | Name of the item | | Y | N | non-blank | `item_group.item_name` |
| section_id | Id of the top-level section the item belongs to | | Y | N | whole number (an existing test_item_id) | `item_group.test_item_set_section_id` |

## REJECTION_REASON — a reason for rejection or advisory (catalogue)
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| rfr_id | Identifier of the reason | PK | Y | Y | whole number | `item_detail.rfr_id` |
| test_item_id | Item the reason is about | FK → TEST_ITEM | Y | N | must exist in TEST_ITEM | `item_detail.test_item_id` |
| deficiency_category | Severity category | | Y | N | Dangerous, Major, Minor, Pre-EU Directive | `item_detail.rfr_deficiency_category` |
| rfr_desc | Short description of the defect | | Y | N | non-blank | `item_detail.rfr_desc` |
| inspection_manual_desc | Wording from the inspection manual | | N | N | text | `item_detail.rfr_insp_manual_desc` (blank → NULL) |
| advisory_text | Wording used when given as an advisory | | N | N | text | `item_detail.rfr_advisory_text` (blank → NULL) |
| is_minor_item | Whether the reason is flagged as minor | | Y | N | Y or N | `item_detail.minor_item` |
| has_location_marker | Whether a location is normally recorded | | Y | N | Y or N | `item_detail.rfr_loc_marker` |

## RFR_LOCATION — where on the vehicle a defect is
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| location_id | Identifier of the location | PK | Y | Y | whole number | `mdr_rfr_location.id` |
| lateral | Side (e.g. Nearside, Offside, Centre) | | N | N | text | `mdr_rfr_location.lateral` (blank → NULL) |
| longitudinal | Front / rear position | | N | N | text | `mdr_rfr_location.longitudinal` (blank → NULL) |
| vertical | Height (e.g. Upper, Lower) | | N | N | text | `mdr_rfr_location.vertical` (blank → NULL) |

## FAILURE_ITEM — a reason recorded in one inspection (junction INSPECTION–REJECTION_REASON)
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| failure_item_id | Identifier of the row | PK | Y | Y | positive whole number | system-generated |
| inspection_id | Inspection the reason was recorded in | FK → INSPECTION | Y | N | must exist in INSPECTION | item file `test_id` |
| rfr_id | Reason recorded | FK → REJECTION_REASON | Y | N | must exist in REJECTION_REASON | item file `rfr_id` |
| location_id | Location of the defect | FK → RFR_LOCATION | Y | N | must exist in RFR_LOCATION | item file `location_id` |
| rfr_type_code | Type of the entry | | Y | N | A, F, M, P (the codes in the data; meanings as in the DfT user guide) | item file `rfr_type_code` |
| is_dangerous | Marked dangerous | | Y | N | Y or N | item file `dangerous_mark` (D → Y, blank → N) |

Composite unique rule: (inspection_id, rfr_id, location_id, rfr_type_code, is_dangerous) is unique after the 17 duplicate rows are removed.

## ODOMETER_ALERT — a lower reading raised for review
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| alert_id | Identifier of the alert | PK | Y | Y | positive whole number | system-generated |
| flagged_inspection_id | The inspection with the lower reading | FK → INSPECTION | Y | Y | must exist; its status is FLAGGED (or ARCHIVED after a typo); one alert per flagged inspection | system-generated |
| previous_inspection_id | The earlier inspection it was compared with | FK → INSPECTION | Y | N | must exist; different from flagged_inspection_id; its reading is higher | system-generated |
| status | Review state | | Y | N | OPEN, CLOSED_TYPO, CONFIRMED_FRAUD | system-generated (OPEN on creation) |
| reviewed_by_user_id | Compliance officer who closed or confirmed it | FK → APP_USER | N | N | required when status is not OPEN; user role COMPLIANCE_OFFICER | system-generated |
| reviewed_at | When the review was done | | N | N | required when status is not OPEN | system-generated |
| corrected_inspection_id | The new inspection entered with the corrected reading | FK → INSPECTION | N | N | only when status is CLOSED_TYPO | system-generated |
| created_at | When the alert was raised | | Y | N | date and time | system-generated |

## AUDIT_LOG — who did what (never updated or deleted)
| Column | Meaning | Key | Req | Uniq | Allowed values / rule | Source |
|---|---|---|---|---|---|---|
| audit_id | Identifier of the entry | PK | Y | Y | positive whole number | system-generated |
| user_id | App user who attempted the action | FK → APP_USER | Y | N | must exist in APP_USER | system-generated |
| action_date | Date and time of the attempt | | Y | N | date and time | system-generated |
| table_name | Table the action was on | | Y | N | name of a table in this design | system-generated |
| operation | Kind of action | | Y | N | INSERT, UPDATE, DELETE, SELECT | system-generated |
| result | Whether it was permitted | | Y | N | ALLOWED, DENIED | system-generated |
| record_key | Key of the row concerned, if any | | N | N | text | system-generated |
| detail | Short reason or message (e.g. reading lower than previous) | | N | N | text | system-generated |

---

# Phase IV — Oracle tables (final design)

This section extends the Phase II logical dictionary above (kept unchanged as the history of the design). It describes the tables **as created** by [`database/ddl/`](../../database/ddl/) in the PDB `c_20251sen120_patrick_tkm_db`, schema `patrick_admin`, tables in `TKM_DATA`, indexes in `TKM_IDX`. Final ERD source: [`erd.drawio`](erd.drawio) (draw.io), generated from the live schema by [`../../scripts/make_erd_drawio.py`](../../scripts/make_erd_drawio.py) (metadata in [`erd_metadata.tsv`](erd_metadata.tsv)). [`erd.py`](erd.py) / [`erd.png`](erd.png) remain only the Phase II logical ERD.

Constraint names follow the course convention: `pk_<table>`, `fk_<child>_<parent>`, `uq_<table>_<column>`, `ck_<table>_<column>`, indexes `idx_<table>_<column>`, views `vw_<purpose>`. Every NOT NULL is also named `nn_<table>_<column>`, so no `SYS_C…` name exists. Constraint markers in the tables: **PK**, **FK**, **UQ** (unique), **CK** (check).

## Changes from the Phase II design

| Change | Why |
|---|---|
| `INSPECTION.inspection_id` is now an identity surrogate; the DfT `test_id` moves to `dft_test_id` (UNIQUE, nullable) | Corrections are new inspections created in the app and have no DfT id, so the source id cannot be the primary key. |
| `VEHICLE.vehicle_id` is now an identity surrogate; the DfT id is `dft_vehicle_id` (UNIQUE, nullable) | Same reason: vehicles added through the app have no DfT id; the source key stays unique for loading. |
| `ODOMETER_ALERT.reviewed_by_user_id` is no longer required when the status is not OPEN | The FK uses ON DELETE SET NULL; a "required reviewer" rule would make that delete fail. `reviewed_at` is still required once reviewed. The COMPLIANCE_OFFICER role of the reviewer cannot be a CHECK (it spans two tables) and is left to the PL/SQL phase. |
| `test_date >= vehicle.first_use_date` is not a CHECK | A CHECK sees one row of one table; the rule is verified by query in Part 2 and enforced by a trigger later. Row-level date checks are used instead (`ck_vehicle_first_use_date`, `ck_inspection_test_date`, `ck_odometer_alert_reviewed_at`). |
| Lookup/catalogue tables keep DfT natural keys; all others use identity surrogates | Natural codes are stable and official; text and generated records need a stable internal key. |
| Names `is_active`, `is_dangerous`, flags are `CHAR(1)` Y/N with CHECKs | Oracle has no BOOLEAN column type in SQL. |


## Phase IV tables


### MAKE — A vehicle manufacturer (VAUXHALL, CITROEN 

**Purpose:** A vehicle manufacturer (VAUXHALL, CITROEN ...). One row per make so the spelling is stored once.

**Normalization (3NF):** Each non-key column depends only on make_id (1NF/2NF: single-column key; 3NF: only one non-key column). Created in Phase II to remove the repeated make text from every vehicle (transitive dependency vehicle → model → make).

**Keys:** Surrogate identity `make_id`: make names are free text and get respelled (e.g. HARLEY-DAVIDSON), so they are a weak key. `make_name` is UNIQUE.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| make_id | NUMBER(10) | No | PK (identity) | Stable key that never changes even if the make is respelled. |
| make_name | VARCHAR2(60) | No | NOT NULL; UQ; CK upper-case, trimmed | Cleaned name; UNIQUE so a make exists once; CHECK forces the cleaned spelling so 'Ford' and 'FORD' cannot coexist. |

### MODEL — A model of one make (ASTRA of VAUXHALL)

**Purpose:** A model of one make (ASTRA of VAUXHALL).

**Normalization (3NF):** Key model_id; make_id and model_name depend only on it. A model name alone is not unique (the same name can exist for two makes), so (make_id, model_name) is a candidate key and nothing depends on part of it → 3NF. Removes the transitive dependency vehicle → model → make.

**Keys:** Surrogate identity `model_id`; natural key (make_id, model_name) kept UNIQUE.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| model_id | NUMBER(10) | No | PK (identity) | Stable key referenced by VEHICLE. |
| make_id | NUMBER(10) | No | NOT NULL; FK → MAKE (NO ACTION) | Every model belongs to exactly one make. |
| model_name | VARCHAR2(100) | No | NOT NULL; CK upper-case, trimmed; UQ with make_id | Cleaned model name; unique inside its make. |

### FUEL_TYPE — Lookup of fuel codes published by the DfT (PE, DI, EL 

**Purpose:** Lookup of fuel codes published by the DfT (PE, DI, EL ...).

**Normalization (3NF):** Two columns, code is the key and the description depends only on it → 3NF. Exists so the description is not repeated on each vehicle.

**Keys:** Natural PK `fuel_type_code`: official, stable 2-letter code that is also what the source data carries. `fuel_type_name` UNIQUE.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| fuel_type_code | VARCHAR2(2) | No | PK | Official code used in the MOT data; natural key avoids a join for the code. |
| fuel_type_name | VARCHAR2(60) | No | NOT NULL; UQ | Readable description for reports; unique so two codes cannot mean the same fuel. |

### TEST_TYPE — Lookup of MOT test types (Normal Test, Re-Test 

**Purpose:** Lookup of MOT test types (Normal Test, Re-Test ...).

**Normalization (3NF):** Code determines name only → 3NF. Removes repeated description from INSPECTION.

**Keys:** Natural PK `test_type_code` (official 2-letter code). `test_type_name` UNIQUE.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| test_type_code | VARCHAR2(2) | No | PK | Official code stored on every inspection. |
| test_type_name | VARCHAR2(60) | No | NOT NULL; UQ | Description shown in reports; unique per code. |

### TEST_OUTCOME — Lookup of test results (Passed, Failed, Pass after rectification 

**Purpose:** Lookup of test results (Passed, Failed, Pass after rectification ...).

**Normalization (3NF):** Code determines name only → 3NF.

**Keys:** Natural PK `test_outcome_code` (official code, up to 5 characters such as ABRVE). `outcome_name` UNIQUE.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| test_outcome_code | VARCHAR2(5) | No | PK | Official result code stored on every inspection. |
| outcome_name | VARCHAR2(60) | No | NOT NULL; UQ | Description shown in reports; unique per code. |

### RFR_LOCATION — Where on the vehicle a defect is (lateral / longitudinal / vertical)

**Purpose:** Where on the vehicle a defect is (lateral / longitudinal / vertical).

**Normalization (3NF):** Key location_id; the three position parts depend only on it → 3NF. Kept separate because the same location is reused by thousands of failure items.

**Keys:** Natural PK `location_id` taken from the DfT lookup (stable id, not generated by us).


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| location_id | NUMBER(5) | No | PK; CK >= 0 | DfT location id; CHECK rejects negative ids. |
| lateral | VARCHAR2(30) | Yes | — | Side (Nearside, Offside, Centre); blank in the source means not applicable, so NULL. |
| longitudinal | VARCHAR2(30) | Yes | — | Front or rear position; NULL when not applicable. |
| vertical | VARCHAR2(30) | Yes | — | Height (Upper, Lower); NULL when not applicable. |

### TEST_ITEM — The component hierarchy tested in an MOT (Brakes → Rigid brake pipes)

**Purpose:** The component hierarchy tested in an MOT (Brakes → Rigid brake pipes).

**Normalization (3NF):** Key test_item_id; item_name, section_id and parent depend only on it. The hierarchy is a self-reference (adjacency list) instead of repeating parent names → 3NF.

**Keys:** Natural PK `test_item_id` from the DfT item list (stable, shared with the source). Self-FK for the parent.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| test_item_id | NUMBER(10) | No | PK | DfT item id. |
| parent_test_item_id | NUMBER(10) | Yes | FK → TEST_ITEM (NO ACTION); CK <> test_item_id | Item one level up; NULL for the root; CHECK stops an item being its own parent. |
| item_name | VARCHAR2(100) | No | NOT NULL | Name shown on the report. |
| section_id | NUMBER(10) | No | NOT NULL; FK → TEST_ITEM (NO ACTION) | Top-level section the item belongs to; the FK makes sure it is an existing test_item_id (all 4,136 source rows satisfy it). |

### REJECTION_REASON — Catalogue of reasons for failure or advisory

**Purpose:** Catalogue of reasons for failure or advisory.

**Normalization (3NF):** Key rfr_id; all other columns describe the reason itself, none depends on another non-key column → 3NF. Split from FAILURE_ITEM to avoid repeating long texts for each occurrence.

**Keys:** Natural PK `rfr_id` from the DfT catalogue.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| rfr_id | NUMBER(10) | No | PK | DfT reason id. |
| test_item_id | NUMBER(10) | No | NOT NULL; FK → TEST_ITEM (NO ACTION) | Component the reason concerns. |
| deficiency_category | VARCHAR2(20) | No | NOT NULL; CK in (Dangerous, Major, Minor, Pre-EU Directive) | Severity; CHECK keeps only the four DfT categories. |
| rfr_desc | VARCHAR2(300) | No | NOT NULL | Short description of the defect (longest source value is 177 characters). |
| inspection_manual_desc | VARCHAR2(600) | Yes | — | Manual wording; blank in source → NULL (longest is 341). |
| advisory_text | VARCHAR2(300) | Yes | — | Wording used as an advisory; NULL when none. |
| is_minor_item | CHAR(1) | No | NOT NULL; CK in (Y, N) | Y/N flag as in the source. |
| has_location_marker | CHAR(1) | No | NOT NULL; CK in (Y, N) | Y when a location is normally recorded. |

### VEHICLE — One physical vehicle

**Purpose:** One physical vehicle.

**Normalization (3NF):** Key vehicle_id; model, fuel, colour, capacity and first-use date describe the vehicle only. Make is reached through MODEL (not stored) so no transitive dependency → 3NF.

**Keys:** Surrogate identity `vehicle_id` (vehicles registered by the app have no DfT id). The anonymous DfT `vehicle_id` is kept as `dft_vehicle_id`, UNIQUE (NULL allowed).


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| vehicle_id | NUMBER(10) | No | PK (identity) | Internal key referenced by INSPECTION. |
| dft_vehicle_id | NUMBER(12) | Yes | UQ | Source natural key from the MOT file; NULL for vehicles that did not come from it; UNIQUE so a vehicle is loaded once. |
| model_id | NUMBER(10) | No | NOT NULL; FK → MODEL (NO ACTION) | Model (and through it the make) of the vehicle. |
| fuel_type_code | VARCHAR2(2) | No | NOT NULL; FK → FUEL_TYPE (NO ACTION) | Fuel of the vehicle. |
| colour | VARCHAR2(30) | No | NOT NULL; CK upper-case, trimmed | Cleaned colour (longest source value 12). |
| cylinder_capacity | NUMBER(5) | Yes | CK > 0 | Engine size in cc; NULL for electric vehicles; a zero or negative size is rejected. |
| first_use_date | DATE | No | NOT NULL; CK >= 1900-01-01 | Date of first use; the rule test_date >= first_use_date spans two tables, so it is checked by query/trigger, not a CHECK. |

### APP_USER — An application account (inspector, compliance officer or buyer)

**Purpose:** An application account (inspector, compliance officer or buyer).

**Normalization (3NF):** Key user_id; the other columns describe the account only → 3NF.

**Keys:** Surrogate identity `user_id`; `username` UNIQUE (login name can change but must stay unique).


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| user_id | NUMBER(10) | No | PK (identity) | Stable key for audit and review links. |
| username | VARCHAR2(50) | No | NOT NULL; UQ | Login name; unique. |
| role | VARCHAR2(20) | No | NOT NULL; CK in (INSPECTOR, COMPLIANCE_OFFICER, BUYER) | Decides what the user may do. |
| is_active | CHAR(1) | No | NOT NULL; DEFAULT 'Y'; CK in (Y, N) | Accounts are deactivated, not deleted, so history keeps its author. |

### INSPECTION — One MOT test of one vehicle on one date (the odometer reading history)

**Purpose:** One MOT test of one vehicle on one date (the odometer reading history).

**Normalization (3NF):** Key inspection_id; every column describes this test. Vehicle facts live in VEHICLE and descriptions in the lookups, so there is no transitive dependency → 3NF. Corrections are new rows, never updates.

**Keys:** Surrogate identity `inspection_id` because a correction (new inspection) has no DfT id. The DfT `test_id` is kept as `dft_test_id`, UNIQUE.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| inspection_id | NUMBER(12) | No | PK (identity) | Internal key referenced by failures and alerts. |
| dft_test_id | NUMBER(12) | Yes | UQ | Source test id; NULL for inspections entered in the app; UNIQUE stops loading a test twice. |
| vehicle_id | NUMBER(10) | No | NOT NULL; FK → VEHICLE (NO ACTION) | Vehicle tested; history must never be lost with it. |
| test_type_code | VARCHAR2(2) | No | NOT NULL; FK → TEST_TYPE (NO ACTION) | Type of test. |
| test_outcome_code | VARCHAR2(5) | No | NOT NULL; FK → TEST_OUTCOME (NO ACTION) | Result of the test. |
| test_date | DATE | No | NOT NULL; CK >= 1960-01-01 | Date of the test; CHECK blocks impossible dates. |
| test_class_id | NUMBER(2) | No | NOT NULL; CK between 1 and 7 | Vehicle class (4 = cars). |
| odometer_reading | NUMBER(8) | Yes | CK >= 0 | Miles; NULL when not recorded (never 0); negative rejected. |
| postcode_area | VARCHAR2(2) | No | NOT NULL; CK 1–2 capital letters | Postcode area of the test station. |
| status | VARCHAR2(10) | No | NOT NULL; DEFAULT 'VERIFIED'; CK in (VERIFIED, FLAGGED, ARCHIVED) | Phase I status; new inspections start VERIFIED. |
| recorded_by_user_id | NUMBER(10) | Yes | FK → APP_USER (SET NULL) | Inspector who entered it; NULL for loaded history or if the account is removed. |
| created_at | DATE | No | NOT NULL; DEFAULT SYSDATE | When the row was added. |

### FAILURE_ITEM — A reason recorded in one inspection (junction of INSPECTION and REJECTION_REASON, resolving the many-to-many)

**Purpose:** A reason recorded in one inspection (junction of INSPECTION and REJECTION_REASON, resolving the many-to-many).

**Normalization (3NF):** An inspection has many reasons and a reason occurs in many inspections; this table holds the relationship plus location/type/dangerous flags that depend on the pair → 3NF. Removes the repeating group of reasons from INSPECTION.

**Keys:** Surrogate identity `failure_item_id` (the natural key has 5 columns). The 5-column natural key is kept UNIQUE.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| failure_item_id | NUMBER(12) | No | PK (identity) | Short key for the row. |
| inspection_id | NUMBER(12) | No | NOT NULL; FK → INSPECTION (CASCADE) | Inspection it was recorded in; part of uq_failure_item_natural. |
| rfr_id | NUMBER(10) | No | NOT NULL; FK → REJECTION_REASON (NO ACTION) | Reason recorded. |
| location_id | NUMBER(5) | No | NOT NULL; FK → RFR_LOCATION (NO ACTION) | Location of the defect. |
| rfr_type_code | VARCHAR2(1) | No | NOT NULL; CK in (A, F, M, P) | Entry type as in the DfT data. |
| is_dangerous | CHAR(1) | No | NOT NULL; DEFAULT 'N'; CK in (Y, N) | Dangerous mark (source D → Y, blank → N). |

### ODOMETER_ALERT — An alert raised when an inspection has a lower reading than the previous one

**Purpose:** An alert raised when an inspection has a lower reading than the previous one.

**Normalization (3NF):** Key alert_id; every column describes the alert. It references two inspections (flagged and previous) and optionally the corrected one, so those facts are not duplicated → 3NF.

**Keys:** Surrogate identity `alert_id`; `flagged_inspection_id` UNIQUE (one alert per flagged inspection).


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| alert_id | NUMBER(10) | No | PK (identity) | Key of the alert. |
| flagged_inspection_id | NUMBER(12) | No | NOT NULL; FK → INSPECTION (NO ACTION); UQ | The inspection with the lower reading; UNIQUE = one alert each. |
| previous_inspection_id | NUMBER(12) | No | NOT NULL; FK → INSPECTION (NO ACTION); CK <> flagged_inspection_id | Earlier inspection it was compared with; cannot be the same row. |
| status | VARCHAR2(15) | No | NOT NULL; DEFAULT 'OPEN'; CK in (OPEN, CLOSED_TYPO, CONFIRMED_FRAUD) | Review state; starts OPEN. |
| reviewed_by_user_id | NUMBER(10) | Yes | FK → APP_USER (SET NULL) | Compliance officer who reviewed it; NULL while OPEN or if the account is removed (role cannot be checked across tables). |
| reviewed_at | DATE | Yes | CK: NULL when OPEN, set and >= created_at otherwise | Review time. |
| corrected_inspection_id | NUMBER(12) | Yes | FK → INSPECTION (NO ACTION); CK only when CLOSED_TYPO and a different inspection | The new inspection with the corrected reading (corrections are new rows). |
| created_at | DATE | No | NOT NULL; DEFAULT SYSDATE | When the alert was raised. |

### AUDIT_LOG — Append-only record of who attempted what and whether it was allowed

**Purpose:** Append-only record of who attempted what and whether it was allowed.

**Normalization (3NF):** Key audit_id; each column describes one attempt → 3NF. table_name and operation are text facts about the event, not keys of other entities.

**Keys:** Surrogate identity `audit_id`.


| Column | Data type | Null? | Constraint | Why / description |
|---|---|---|---|---|
| audit_id | NUMBER(12) | No | PK (identity) | Key of the entry. |
| user_id | NUMBER(10) | No | NOT NULL; FK → APP_USER (NO ACTION) | Who attempted it; users with audit rows cannot be deleted (deactivate instead). |
| action_date | DATE | No | NOT NULL; DEFAULT SYSDATE | When it happened. |
| table_name | VARCHAR2(30) | No | NOT NULL | Table concerned. |
| operation | VARCHAR2(10) | No | NOT NULL; CK in (INSERT, UPDATE, DELETE, SELECT) | Kind of action. |
| result | VARCHAR2(10) | No | NOT NULL; CK in (ALLOWED, DENIED) | Outcome. |
| record_key | VARCHAR2(60) | Yes | — | Key of the row concerned, if any. |
| detail | VARCHAR2(200) | Yes | — | Reason or message. |

## Referential actions (Task 4)

| Rule | Oracle support | What happens to the child rows when the parent changes | When and why to apply it |
|---|---|---|---|
| ON DELETE CASCADE | Supported | The child rows that point to the deleted parent are deleted automatically in the same statement. | When a child has no meaning without its parent, e.g. a failure line without its inspection. Dangerous for evidence, so used sparingly. |
| ON DELETE SET NULL | Supported (FK column must be nullable) | The child rows stay, and their foreign-key column is set to NULL. | When the child is valuable on its own and the link is only informational, e.g. an inspection after its inspector's account is removed. |
| NO ACTION / RESTRICT | NO ACTION is Oracle's default (no clause written). The RESTRICT keyword is not supported in Oracle; it exists in MySQL and PostgreSQL. | The delete is rejected with an error (ORA-02292) while any child row exists; nothing changes. | The default for history and evidence: lookups in use, vehicles with inspections, flagged inspections with alerts, audit users. Forces a deliberate decision (archive or deactivate instead). |
| ON UPDATE CASCADE | Not supported in Oracle (available in MySQL, PostgreSQL, SQL Server) | Not available: changing a parent key that has children is rejected (ORA-02292). | Not used; see "Handling key updates" below. |

## Foreign-key decision table

| Foreign key name | Child table | Parent table | Rule chosen | Why this rule |
|---|---|---|---|---|
| fk_model_make | MODEL | MAKE | NO ACTION | A make with models cannot be removed; deleting it would orphan or erase vehicles' models. |
| fk_vehicle_model | VEHICLE | MODEL | NO ACTION | Vehicles must keep their model for history. |
| fk_vehicle_fuel_type | VEHICLE | FUEL_TYPE | NO ACTION | A lookup code in use must not be deleted. |
| fk_inspection_vehicle | INSPECTION | VEHICLE | NO ACTION | Inspection history is the evidence the system exists for; a vehicle with inspections cannot be deleted. |
| fk_inspection_test_type | INSPECTION | TEST_TYPE | NO ACTION | Lookup in use must not be deleted. |
| fk_inspection_test_outcome | INSPECTION | TEST_OUTCOME | NO ACTION | Lookup in use must not be deleted. |
| fk_inspection_app_user | INSPECTION | APP_USER | ON DELETE SET NULL | The inspection stays on record if the inspector's account is removed; the author becomes unknown. |
| fk_test_item_test_item | TEST_ITEM | TEST_ITEM | NO ACTION | An item with sub-items cannot be deleted, so the hierarchy never breaks. |
| fk_test_item_test_item_section | TEST_ITEM | TEST_ITEM | NO ACTION | A section item cannot be deleted while items still belong to its section. |
| fk_rejection_reason_test_item | REJECTION_REASON | TEST_ITEM | NO ACTION | Catalogue reasons must keep their item. |
| fk_failure_item_inspection | FAILURE_ITEM | INSPECTION | ON DELETE CASCADE | A failure line cannot exist without its inspection; removing a mistaken inspection removes its lines. |
| fk_failure_item_rejection_reason | FAILURE_ITEM | REJECTION_REASON | NO ACTION | A reason recorded on inspections must not be deleted from the catalogue. |
| fk_failure_item_rfr_location | FAILURE_ITEM | RFR_LOCATION | NO ACTION | A location in use must not be deleted. |
| fk_odometer_alert_inspection_flagged | ODOMETER_ALERT | INSPECTION | NO ACTION | Fraud evidence: a flagged inspection with an alert cannot be deleted (it is archived instead). |
| fk_odometer_alert_inspection_previous | ODOMETER_ALERT | INSPECTION | NO ACTION | The baseline reading proves the rollback and must stay. |
| fk_odometer_alert_inspection_corrected | ODOMETER_ALERT | INSPECTION | NO ACTION | The correction record is part of the alert's evidence. |
| fk_odometer_alert_app_user | ODOMETER_ALERT | APP_USER | ON DELETE SET NULL | The alert and its decision stay if the reviewer leaves; the reviewer becomes unknown. |
| fk_audit_log_app_user | AUDIT_LOG | APP_USER | NO ACTION | Audit rows must always name the user; users with a trail are deactivated, not deleted. |

Totals: 18 foreign keys — 1 CASCADE, 2 SET NULL, 15 NO ACTION.

### Handling key updates without ON UPDATE CASCADE

Oracle has no ON UPDATE CASCADE, so keys are designed never to change: all generated keys are identity surrogates that carry no meaning, and lookup codes are official DfT codes. If a key must change anyway, do it in one transaction: insert a new parent row with the new key, UPDATE the child rows to point to it, then delete the old parent row, and COMMIT (or ROLLBACK everything on error). Changing the parent key in place is rejected while children exist.

## Indexes (Task 5)

All in tablespace `TKM_IDX`. PK and UNIQUE constraints also create indexes there (`pk_*`, `uq_*`); `failure_item.inspection_id` and `odometer_alert.flagged_inspection_id` are FK columns already led by a unique index, so they need no second one.

| Index | On | Justification |
|---|---|---|
| idx_model_make_id | MODEL(make_id) | FK index; make → models join |
| idx_vehicle_model_id | VEHICLE(model_id) | FK index; vehicle → model/make join |
| idx_vehicle_fuel_type_code | VEHICLE(fuel_type_code) | FK index; fuel join/filter |
| idx_inspection_vehicle_id_test_date | INSPECTION(vehicle_id, test_date) | Composite; FK index and the vehicle history / previous-reading (rollback) lookup in date order |
| idx_inspection_test_type_code | INSPECTION(test_type_code) | FK index |
| idx_inspection_test_outcome_code | INSPECTION(test_outcome_code) | FK index; outcome counts |
| idx_inspection_recorded_by_user_id | INSPECTION(recorded_by_user_id) | FK index; SET NULL on user delete would otherwise scan the table |
| idx_test_item_parent_test_item_id | TEST_ITEM(parent_test_item_id) | FK index; walk the hierarchy |
| idx_test_item_section_id | TEST_ITEM(section_id) | FK index; all items of one section |
| idx_rejection_reason_test_item_id | REJECTION_REASON(test_item_id) | FK index; reasons of an item |
| idx_failure_item_rfr_id | FAILURE_ITEM(rfr_id) | FK index; defects per reason |
| idx_failure_item_location_id | FAILURE_ITEM(location_id) | FK index |
| idx_odometer_alert_previous_inspection_id | ODOMETER_ALERT(previous_inspection_id) | FK index |
| idx_odometer_alert_corrected_inspection_id | ODOMETER_ALERT(corrected_inspection_id) | FK index |
| idx_odometer_alert_reviewed_by_user_id | ODOMETER_ALERT(reviewed_by_user_id) | FK index; SET NULL on user delete |
| idx_audit_log_user_id | AUDIT_LOG(user_id) | FK index; audit trail of one user |
| idx_make_make_name_upper | MAKE(UPPER(make_name)) | Function-based; case-insensitive make search from the buyer app |
| idx_inspection_test_date | INSPECTION(test_date) | Monthly report and date-range filters |
| idx_odometer_alert_status | ODOMETER_ALERT(status) | Officer queue of OPEN alerts |
| idx_audit_log_action_date | AUDIT_LOG(action_date) | Audit report by period |

## Views (Task 6)

| View | Kind | Purpose |
|---|---|---|
| vw_vehicle_history | Reporting join, WITH READ ONLY (`ro_vw_vehicle_history`) | Buyer-facing history: vehicle, make/model, fuel, each inspection, outcome, reading and the previous reading. READ ONLY because buyers must never change inspection data through it. |
| vw_inspections_per_month | Summary (GROUP BY month) | Inspections, passes, failures, flagged and average reading per month. |
| vw_alerts_summary | Summary (GROUP BY status) | Alerts per review status for the compliance officer. |
