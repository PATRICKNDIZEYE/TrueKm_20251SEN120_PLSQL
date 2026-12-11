# Data Dictionary — TrueKm logical design (Phase II)

Logical level only: no Oracle data types or sizes (added in Phase IV). Design and evidence: [`normalization.md`](normalization.md). Diagram: [`erd.png`](erd.png).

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
