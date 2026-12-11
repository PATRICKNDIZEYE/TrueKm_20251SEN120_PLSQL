# Phase II — Normalization, Field Mapping and Target Design (TrueKm)

Source: `data/raw/mot_test_result_sample.txt` (4,815 tests), `data/raw/mot_test_item_sample.txt` (6,956 failure-item rows) and `data/raw/lookup/*.csv`. Raw files are never edited. All counts below come from `python3 -I scripts/check_fds.py data/raw` (read-only; re-run it to re-check any claim). Quality counts are in [`data/dataset_card.md`](../../data/dataset_card.md). Table and column definitions: [`data_dictionary.md`](data_dictionary.md). ERD: [`erd.png`](erd.png).

## 0. Functional dependencies checked against the data first

| Claim (X → Y) | Evidence | Decision |
|---|---|---|
| `vehicle_id` → make | 0 of 2,162 vehicles change make across their tests (0 also after treating `HARLEY DAVIDSON` = `HARLEY-DAVIDSON`) | vehicle attribute |
| `vehicle_id` → model | 0 of 2,162 vehicles vary | vehicle attribute |
| `vehicle_id` → colour | 0 of 2,162 vary | vehicle attribute |
| `vehicle_id` → fuel_type | 0 of 2,162 vary | vehicle attribute |
| `vehicle_id` → cylinder_capacity | 0 of 2,162 vary | vehicle attribute |
| `vehicle_id` → first_use_date | 0 of 2,162 vary | vehicle attribute |
| `vehicle_id` → postcode_area | **491 of 2,162 vehicles vary** (tested in more than one area) | **test attribute** |
| `vehicle_id` → test_class_id | **1 of 2,162 varies** (vehicle 1232940007: class 4 in 2022, class 7 in 2023) | **test attribute** |
| `test_id` → everything in the result row | 4,815 distinct test_ids in 4,815 rows | test_id is the key of INSPECTION |
| model name → make | **4 of 486 model names belong to more than one make** (`DS3`: DS and CITROEN; `SWIFT`: SUZUKI and FIAT; `3`: MG and MAZDA; `UNCLASSIFIED`: 7 makes). So a model is identified by (make, model name): 495 distinct pairs. | MODEL has its own key and a make_id |
| `rfr_id` → every other `item_detail` column | 0 of 7,505 rfr_ids vary (`item_detail.csv` has 21,069 rows because each rfr_id is repeated once per test_class_id, with identical text) | REJECTION_REASON keyed by rfr_id only |
| `rfr_id` → rfr_type_code | **79 of the 322 rfr_ids used in the sample appear with more than one type** | rfr_type belongs to FAILURE_ITEM, not to the reason |
| `test_item_id` → item_name, parent_id, section id (`item_group.csv`) | 0 of 1,273 test_item_ids vary across test classes | TEST_ITEM keyed by test_item_id only |
| (test_id, rfr_id, location_id) → rfr_type / dangerous mark | **3 keys carry two rows** that differ in type or mark (e.g. test 90510711, rfr 31194, location 1: `F`+`D` and `A`) — one test can both fail and advise on the same reason | the key of a failure item must include type and dangerous mark (or be a surrogate) |
| All codes in the data exist in the lookups | fuel, test_type, test_result codes: 0 unmatched; rfr_ids in items: 0 of 322 unmatched; location_ids: 0 of 44 unmatched; test_ids in items not in results: 0 | foreign keys will hold after loading |

## 1. UNF — one vehicle, with its list of tests, each with its list of failure items

Real vehicle 543620007 (a FORD TRANSIT). Raw lines (grep them): result file `grep 543620007 data/raw/mot_test_result_sample.txt`; items `grep -E '^10052819\|' data/raw/mot_test_item_sample.txt`.

```
vehicle 543620007  { make: FORD, model: TRANSIT, colour: WHITE, fuel_type: DI, cylinder_capacity: 1995, first_use_date: 2017-03-29,
  tests: [
   { test_id: 369496503,  test_date: 2022-04-20, class: 4, type: NT, result: P, mileage: 111481, postcode_area: G,  items: [] },
   { test_id: 10052819,   test_date: 2023-08-17, class: 4, type: NT, result: F, mileage: 123123, postcode_area: KY,
     items: [ {rfr_id: 30305, type: F, location: 17, dmark: ""}, {rfr_id: 31084, type: M, location: 13, dmark: ""},
              {rfr_id: 30599, type: F, location: 33, dmark: ""}, {rfr_id: 31604, type: M, location: 27, dmark: ""} ] },
   { test_id: 1567326527, test_date: 2023-08-19, class: 4, type: RT, result: P, mileage: 12324,  postcode_area: KY, items: [] }
  ] }
```

Problems in UNF: the vehicle holds a **repeating group of tests**, and each test holds a **repeating group of failure items**. The raw files already store the two lists in two flat files (results and items), but the vehicle's own data is repeated on every test line and the item text lives in lookups.

## 2. 1NF — remove the repeating groups

**Split:** the list of tests inside the vehicle and the list of failure items inside each test become one row each; every column holds a single value. A test with no items keeps one row with blank item columns (shown as `∅`). Key: **(test_id, rfr_id, location_id, rfr_type_code, dangerous_mark)** (the last two are needed because of the 3 same-key rows above; tests with no items use test_id alone).
**Dependency removed: repeating group** (tests per vehicle; items per test).

| test_id | vehicle_id | test_date | type | result | mileage | make | model | fuel | rfr_id | rfr_type | location_id | dmark | rfr_desc | category |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10052819 | 543620007 | 2023-08-17 | NT | F | 123123 | FORD | TRANSIT | DI | 30305 | F | 17 | | excessively corroded | Major |
| 10052819 | 543620007 | 2023-08-17 | NT | F | 123123 | FORD | TRANSIT | DI | 31084 | M | 13 | | inoperative in the case of multiple lamps or light sources | Minor |
| 10052819 | 543620007 | 2023-08-17 | NT | F | 123123 | FORD | TRANSIT | DI | 30599 | F | 33 | | has excessive play | Major |
| 10052819 | 543620007 | 2023-08-17 | NT | F | 123123 | FORD | TRANSIT | DI | 31604 | M | 27 | | constant velocity boot severely deteriorated | Minor |
| 1567326527 | 543620007 | 2023-08-19 | RT | P | 12324 | FORD | TRANSIT | DI | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ |

Still wrong: make, model, fuel, mileage and date are repeated on every item row, and `rfr_desc` is repeated for every use of a reason.

## 3. 2NF — remove partial dependencies

The 1NF key is composite, so any column that depends on only part of it must move.

| Partial dependency | Moves to | Evidence |
|---|---|---|
| **Partial:** test_date, test_type, test_result, mileage, postcode_area, test_class_id and all vehicle columns depend on `test_id` alone | `TEST_RESULT` | 4,815 distinct test_ids = 4,815 rows |
| **Partial:** rfr_desc, category and the other reason texts depend on `rfr_id` alone | `REJECTION_REASON` | 0 of 7,505 rfr_ids vary |
| **Partial:** lateral/longitudinal/vertical depend on `location_id` alone | `RFR_LOCATION` | `mdr_rfr_location.csv`, one row per id |
| rfr_type and dangerous mark depend on the whole item key, so they stay | `FAILURE_ITEM` | 79 of 322 rfr_ids change type, so type cannot move to the reason |

**TEST_RESULT** (one row per test; raw lines in the result file):

| test_id | vehicle_id | test_date | test_class_id | test_type | test_result | test_mileage | postcode_area | make | model | colour | fuel_type | cylinder_capacity | first_use_date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 369496503 | 543620007 | 2022-04-20 | 4 | NT | P | 111481 | G | FORD | TRANSIT | WHITE | DI | 1995 | 2017-03-29 |
| 10052819 | 543620007 | 2023-08-17 | 4 | NT | F | 123123 | KY | FORD | TRANSIT | WHITE | DI | 1995 | 2017-03-29 |
| 1567326527 | 543620007 | 2023-08-19 | 4 | RT | P | 12324 | KY | FORD | TRANSIT | WHITE | DI | 1995 | 2017-03-29 |

**FAILURE_ITEM** (key test_id, rfr_id, location_id, type, mark; raw lines: `grep -E '^10052819\|' data/raw/mot_test_item_sample.txt`):

| test_id | rfr_id | rfr_type_code | location_id | dangerous_mark |
|---|---|---|---|---|
| 10052819 | 30305 | F | 17 | |
| 10052819 | 31084 | M | 13 | |
| 10052819 | 30599 | F | 33 | |
| 10052819 | 31604 | M | 27 | |

**REJECTION_REASON** (from `item_detail.csv`, class 4 rows, collapsed to one row per rfr_id):

| rfr_id | test_item_id | deficiency_category | rfr_desc | minor_item |
|---|---|---|---|---|
| 30305 | 20033 | Major | excessively corroded | N |
| 31084 | 20208 | Minor | inoperative in the case of multiple lamps or light sources | N |
| 30599 | 20113 | Major | has excessive play | N |
| 31604 | 20330 | Minor | constant velocity boot severely deteriorated | N |

**RFR_LOCATION** (`mdr_rfr_location.csv`): `13|Nearside|Rear|` · `17|Offside|Rear|` · `27|Offside|Front|` · `33|Offside|Front|Lower`.

Still wrong: in TEST_RESULT, make, model, colour, fuel, cylinder capacity and first-use date describe the *vehicle*, and repeat for every test of it; `test_type`/`test_result`/`fuel_type` hold codes whose names are in lookups; in REJECTION_REASON, `test_item_id` determines the item name and section.

## 4. 3NF — remove transitive dependencies

| Transitive dependency removed | New / changed table | Evidence |
|---|---|---|
| **Transitive:** test_id → vehicle_id → make, model, colour, fuel_type, cylinder_capacity, first_use_date. These describe the vehicle, not the test. | `VEHICLE` (one row per vehicle, 2,162 rows) | 0 of 2,162 vehicles vary on any of the six columns |
| **Transitive:** vehicle_id → model → make (a model belongs to one make) | `MODEL` (make_id) and `MAKE` | 62 makes; 495 (make, model) pairs; model name alone is not unique (4 clashes), so MODEL has its own key |
| **Transitive:** vehicle_id → fuel_type code → fuel name | `FUEL_TYPE` (`mdr_fuel_types.csv`) | 7 codes used, 0 unmatched |
| **Transitive:** test_id → test_type code → name; test_id → test_result code → name | `TEST_TYPE`, `TEST_OUTCOME` (lookups) | 2 test types and 4 results used, 0 unmatched |
| **Transitive:** rfr_id → test_item_id → item_name, parent, section | `TEST_ITEM` (`item_group.csv`, collapsed to one row per test_item_id) | 0 of 1,273 test_item_ids vary across classes |
| New (Phase I process, not in raw data): inspection status, who recorded it, alerts, users, audit | `INSPECTION.status`, `APP_USER`, `ODOMETER_ALERT`, `AUDIT_LOG` | see section 6 |

Resulting 3NF rows (all taken from the real rows above):

| MAKE | | MODEL | | | FUEL_TYPE | |
|---|---|---|---|---|---|---|
| make_id | make_name | model_id | make_id | model_name | code | name |
| (new) | FORD | (new) | FORD | TRANSIT | DI | Diesel |
| (new) | NISSAN | (new) | NISSAN | LEAF | EL | Electric |
| (new) | HARLEY-DAVIDSON | (new) | HARLEY-DAVIDSON | FXSB BREAKOUT 1690 17 | PE | Petrol |

| VEHICLE: vehicle_id | model | colour | fuel | cylinder_capacity | first_use_date |
|---|---|---|---|---|---|
| 543620007 | FORD TRANSIT | WHITE | DI | 1995 | 2017-03-29 |
| 1328120007 | NISSAN LEAF | WHITE | EL | NULL (blank in raw) | 2017-09-30 |
| 1138540007 | HARLEY-DAVIDSON FXSB BREAKOUT 1690 17 | ORANGE | PE | 1690 | 2017-05-13 |

| INSPECTION: test_id | vehicle_id | test_date | type | outcome | class | odometer | postcode_area |
|---|---|---|---|---|---|---|---|
| 369496503 | 543620007 | 2022-04-20 | NT | P | 4 | 111481 | G |
| 10052819 | 543620007 | 2023-08-17 | NT | F | 4 | 123123 | KY |
| 1567326527 | 543620007 | 2023-08-19 | RT | P | 4 | 12324 | KY |

| TEST_TYPE | | TEST_OUTCOME | | TEST_ITEM | | | |
|---|---|---|---|---|---|---|---|
| NT | Normal Test | F | Failed | 20033 | Rigid brake pipes | parent 20003 (Brakes) | section 20003 |
| RT | Re-Test | P | Passed | 20113 | Ball joint | parent 20112 | section 20106 (Steering) |

FAILURE_ITEM and REJECTION_REASON look as in section 3 (REJECTION_REASON now holds test_item_id as a foreign key only; item name and section live in TEST_ITEM). FAILURE_ITEM is the junction between INSPECTION and REJECTION_REASON (many failure reasons per test, many tests per reason) and also references RFR_LOCATION; it gets a system-generated key `failure_item_id`.

Every non-key column now depends on the key, the whole key, and nothing but the key.

## 5. Field mapping (Phase IV cleaning checklist)

Conventions: raw text is UTF-8, `|`-delimited. Blank in the raw file → `NULL` unless stated. Dates are `YYYY-MM-DD` text → DATE. "Trim" means strip leading/trailing spaces.

### 5.1 `mot_test_result_sample.txt` (14 columns)

| Raw field | Target | Conversion / note |
|---|---|---|
| test_id | INSPECTION.inspection_id | text → NUMBER; unique, 0 duplicates |
| vehicle_id | VEHICLE.vehicle_id and INSPECTION.vehicle_id | text → NUMBER; one VEHICLE row per distinct value (2,162) |
| test_date | INSPECTION.test_date | text → DATE |
| test_class_id | INSPECTION.test_class_id | text → NUMBER; varies per test (1 vehicle changes class) |
| test_type | INSPECTION.test_type_code (FK TEST_TYPE) | trim; 2 values used (NT 4,172; RT 643) |
| test_result | INSPECTION.test_outcome_code (FK TEST_OUTCOME) | trim; P 3,891, F 687, PRS 219, ABR 18 |
| test_mileage | INSPECTION.odometer_reading | text → NUMBER; **24 blanks → NULL** (a blank is "no reading", not 0; such rows are skipped when comparing with the previous reading); assume miles (no unit column) |
| postcode_area | INSPECTION.postcode_area | trim; 118 values; kept as a column (see section 6) |
| make | MAKE.make_name (via MODEL.make_id) | upper-case, trim; **merge `HARLEY DAVIDSON` (3 rows) into `HARLEY-DAVIDSON` (4 rows)**; look up/create MAKE |
| model | MODEL.model_name | **upper-case (19 rows are not, e.g. `S-Class`, `cx-3`, `macan`)**, trim; key is (make, model) |
| colour | VEHICLE.colour | trim; 18 values, all upper-case |
| fuel_type | VEHICLE.fuel_type_code (FK FUEL_TYPE) | trim; 7 codes |
| cylinder_capacity | VEHICLE.cylinder_capacity | text → NUMBER; **45 blanks → NULL** (all 45 are fuel EL, electric) |
| first_use_date | VEHICLE.first_use_date | text → DATE; 0 placeholders (1971-01-01) in this sample |
| *(not in raw)* | INSPECTION.status | system-generated: VERIFIED by default; FLAGGED when reading < previous reading (11 in this sample) |
| *(not in raw)* | INSPECTION.recorded_by_user_id, created_at | NULL for bulk-loaded history / load time |

### 5.2 `mot_test_item_sample.txt` (5 columns)

| Raw field | Target | Conversion / note |
|---|---|---|
| test_id | FAILURE_ITEM.inspection_id (FK INSPECTION) | text → NUMBER; 0 orphans |
| rfr_id | FAILURE_ITEM.rfr_id (FK REJECTION_REASON) | text → NUMBER; 0 of 322 unmatched |
| rfr_type_code | FAILURE_ITEM.rfr_type_code | trim; values A 4,749, F 1,449, M 427, P 331 (check rule A/F/M/P) |
| location_id | FAILURE_ITEM.location_id (FK RFR_LOCATION) | text → NUMBER; 0 of 44 unmatched |
| dangerous_mark | FAILURE_ITEM.is_dangerous | `D` → `Y`, blank → `N` (394 D, 6,562 blank) |
| *(none)* | FAILURE_ITEM.failure_item_id | system-generated |

**Phase IV note:** remove the **17 fully identical duplicate rows** before loading (keep one of each; e.g. test 1213327849 rfr 31194 appears twice as `F|13|D`; test 1955292327 rfr 32037 twice as `A|13|`). Do **not** treat the 3 same-(test, rfr, location) pairs with different type/mark as duplicates (`90510711|31194|F|1|D` and `90510711|31194|A|1|` are two valid rows). Expected load: 6,956 − 17 = 6,939 rows.

### 5.3 Lookup files

| File.column | Target | Conversion / note |
|---|---|---|
| `item_detail.rfr_id` | REJECTION_REASON.rfr_id | one row per rfr_id: 21,069 rows → 7,505 |
| `item_detail.test_class_id` | dropped | the same reason text is repeated for each class (0 of 7,505 rfr_ids differ), so the class adds no information to the reason |
| `item_detail.test_item_id` | REJECTION_REASON.test_item_id (FK TEST_ITEM) | text → NUMBER |
| `item_detail.minor_item` | REJECTION_REASON.is_minor_item | Y/N kept as is (not the same as category: Y occurs in all four categories) |
| `item_detail.rfr_deficiency_category` | REJECTION_REASON.deficiency_category | allowed: Dangerous, Major, Minor, Pre-EU Directive |
| `item_detail.rfr_desc` | REJECTION_REASON.rfr_desc | trim (e.g. `has excessive play ` has a trailing space) |
| `item_detail.rfr_loc_marker` | REJECTION_REASON.has_location_marker | Y/N |
| `item_detail.rfr_insp_manual_desc` | REJECTION_REASON.inspection_manual_desc | blank → NULL (132 of 21,069 rows are blank) |
| `item_detail.rfr_advisory_text` | REJECTION_REASON.advisory_text | blank → NULL (14,245 of 21,069 rows are blank) |
| `item_detail.test_item_set_section_id` | dropped from REJECTION_REASON; kept as TEST_ITEM.section_id | it depends on test_item_id (0 of 984 vary), not on the reason |
| `item_group.test_item_id` | TEST_ITEM.test_item_id | one row per id: 4,136 rows → 1,273 |
| `item_group.test_class_id` | dropped | name/parent/section identical across classes (0 of 1,273 vary) |
| `item_group.parent_id` | TEST_ITEM.parent_test_item_id (self FK) | top-level sections have parent 0, the root `Vehicle` item (id 0), which has parent 0 itself; load NULL as the parent of id 0 so the self-FK holds |
| `item_group.test_item_set_section_id` | TEST_ITEM.section_id | NUMBER (a TEST_ITEM id; 0 missing) |
| `item_group.item_name` | TEST_ITEM.item_name | trim |
| `mdr_fuel_types.type_code` / `.fuel_type` | FUEL_TYPE.fuel_type_code / fuel_type_name | 14 rows; only 7 used in the sample |
| `mdr_test_type.type_code` / `.test_type` | TEST_TYPE.test_type_code / test_type_name | 6 rows |
| `mdr_test_outcome.result_code` / `.result` | TEST_OUTCOME.test_outcome_code / outcome_name | 7 rows |
| `mdr_rfr_location.id` | RFR_LOCATION.location_id | 129 rows |
| `mdr_rfr_location.lateral` / `.longitudinal` / `.vertical` | RFR_LOCATION.lateral / longitudinal / vertical | blank → NULL (id 1 is all blank = "no specific location") |

## 6. Target design and why each table exists

Matches the Phase I process ([`business_process_explanation.md`](../business_process/business_process_explanation.md)): inspections are saved VERIFIED or FLAGGED; a lower reading creates an alert for the compliance officer; a typing error is closed as `CLOSED_TYPO`, the wrong inspection is ARCHIVED (never deleted) and the corrected reading is entered as a **new** inspection; confirmed fraud is published to buyers.

| Table | Why (from the data or the process) |
|---|---|
| MAKE | 62 makes; needed to hold the HARLEY spelling clean-up once. |
| MODEL | 495 (make, model) pairs; model→make is transitive from the vehicle, and model names clash across makes (4 cases), so it has its own key. |
| FUEL_TYPE | Lookup `mdr_fuel_types.csv`; 7 codes used. |
| VEHICLE | 2,162 vehicles; six attributes proven constant per vehicle. |
| TEST_TYPE | Lookup `mdr_test_type.csv`. |
| TEST_OUTCOME | Lookup `mdr_test_outcome.csv`. |
| INSPECTION | One row per MOT test; carries the odometer reading and the Phase I `status` (VERIFIED / FLAGGED / ARCHIVED). A correction is a new INSPECTION row; the old one is set to ARCHIVED. |
| TEST_ITEM | Item hierarchy from `item_group.csv`; removes the transitive dependency test_item_id → name/section out of REJECTION_REASON. |
| REJECTION_REASON | 7,505 reasons from `item_detail.csv`. |
| RFR_LOCATION | `mdr_rfr_location.csv`; 44 ids used. |
| FAILURE_ITEM | Junction INSPECTION–REJECTION_REASON (many-to-many), with type, location and dangerous mark. 2,530 of 4,815 tests have items. |
| APP_USER | Records which inspector / compliance officer / buyer did what (test accounts, no real people). Role is a check-constrained column (3 values, no extra attributes), so no ROLE table. |
| ODOMETER_ALERT | One alert per flagged inspection, linked to the flagged inspection and the previous inspection it was compared with (previous and new readings are read from INSPECTION, not copied), status OPEN / CLOSED_TYPO / CONFIRMED_FRAUD, reviewer, and an optional link to the corrected new inspection. |
| AUDIT_LOG | User, date, table, operation, result ALLOWED/DENIED (needed by the security phases). |

**Deliberately not tables:** *colour* (18 values with no attributes, kept as a column of VEHICLE), *postcode_area* (118 values, only a 1–2 letter code, no attributes, and it varies per test, so a column of INSPECTION), *test_class_id* (no lookup file gives it a description; varies per test; a column of INSPECTION), *rfr_type_code* (4 values, no lookup file; check rule). Making any of these a table would add a join and no information; if a later phase needs their descriptions it is a small change.

**Phase IV notes (cleaning):** (1) `HARLEY DAVIDSON` (3 rows) vs `HARLEY-DAVIDSON` (4 rows): no vehicle uses both spellings, so merging into `HARLEY-DAVIDSON` changes no history. (2) 19 model values not upper-case. (3) 17 duplicate item rows (section 5.2). (4) 24 blank readings → NULL. (5) the 11 reading drops are loaded as FLAGGED with an OPEN alert; they are flags for review, not proof of fraud.

## In-class walkthrough

Raw row (`grep '^10052819|' data/raw/mot_test_result_sample.txt`): `10052819|543620007|2023-08-17|4|NT|F|123123|KY|FORD|TRANSIT|WHITE|DI|1995|2017-03-29`. Vehicle 543620007 is one of the 11 whose reading drops: this test (123123) is followed two days later by test 1567326527 at 12,324 (looks like a dropped digit). Where the values go: `10052819` → INSPECTION.inspection_id; `543620007` → VEHICLE.vehicle_id and INSPECTION.vehicle_id; `2023-08-17` → INSPECTION.test_date; `4` → INSPECTION.test_class_id; `NT` → INSPECTION.test_type_code (TEST_TYPE: Normal Test); `F` → INSPECTION.test_outcome_code (TEST_OUTCOME: Failed); `123123` → INSPECTION.odometer_reading (status VERIFIED, since it is higher than the previous 111481 of test 369496503); `KY` → INSPECTION.postcode_area; `FORD` → MAKE.make_name; `TRANSIT` → MODEL.model_name (with the FORD make_id); `WHITE` → VEHICLE.colour; `DI` → VEHICLE.fuel_type_code (FUEL_TYPE: Diesel); `1995` → VEHICLE.cylinder_capacity; `2017-03-29` → VEHICLE.first_use_date. Its four item rows (`10052819|30305|F|17|`, `…|31084|M|13|`, `…|30599|F|33|`, `…|31604|M|27|`) become four FAILURE_ITEM rows, each pointing to this inspection, to a REJECTION_REASON (30305 "excessively corroded", under TEST_ITEM 20033 "Rigid brake pipes") and to an RFR_LOCATION (17 = Offside Rear). Then test 1567326527 (12324 < 123123) is saved as FLAGGED, and an ODOMETER_ALERT (status OPEN) points to it as the flagged inspection and to 10052819 as the previous inspection; if the officer finds a typo, the alert becomes CLOSED_TYPO, the bad inspection is set to ARCHIVED, and a new inspection with the corrected reading is entered.
