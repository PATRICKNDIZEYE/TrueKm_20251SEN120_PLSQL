# Dataset Card — Anonymised MOT tests and results (DfT)

*Phase 0 draft, updated in Phase II (tasks 1–2) with the real extract and quality counts. Nothing has been cleaned or changed.*

| Item | Detail |
|------|--------|
| Name | Anonymised MOT tests and results |
| Publisher | Department for Transport (UK), on data.gov.uk |
| Link | https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test |
| Files base URL | https://data.dft.gov.uk/anonymised-mot-test/test_data/ |
| Licence | "UK Open Government Licence (OGL)" as stated on the dataset page (links to OGL v3.0). I could not open the licence text itself (HTTP 403), so I have not quoted its terms. **To do:** read the licence and copy the required attribution wording here before Phase II. |
| Coverage | MOT tests 2005–2023 (yearly files). The page says it was last updated 29 February 2024. |
| Formats | 2017–2023: ZIP of test results and of failure items; 2005–2016: gzipped text. |
| Size | The page shows no sizes. The HTTP header for `dft_test_result_2023.zip` reports 1,192,881,905 bytes (about 1.2 GB compressed) for that one year. The full dataset is **not** downloaded; TrueKm uses a vehicle-based sample of the 2022 and 2023 files (below). |
| Local copy | See *Phase II raw extract* below. The full dataset is **not** downloaded; the earlier 50-row file `mot_test_result_2023_first50.txt` was replaced by the new extract and removed. |

## Fields (from DfT user guide v5.1, test result file)

| Field | Meaning | Note |
|-------|---------|------|
| TestID | Unique id of the test | |
| VehicleID | Anonymous vehicle id; links tests of the same vehicle | Introduced in recent releases; key for history |
| TestDate | Date of the test | |
| TestClassID | Vehicle test class | Class 4 = cars/light vehicles |
| TestType | e.g. NT normal test, RT re-test | Lookup file `mdr_test_type.csv` |
| TestResult | e.g. P, F, PRS, ABA | Lookup `mdr_test_outcome.csv` |
| TestMileage | Odometer reading at test | 0 or blank = no reading; before 2022 some values are kilometres, not miles |
| PostcodeRegion | Test location, postcode area only (2 characters) | |
| Make, Model, Colour | Vehicle details | |
| FuelType | 2-character code | Lookup `mdr_fuel_types.csv` |
| CylinderCapacity | Engine size | |
| FirstUseDate | Date of first use | Unknown manufacture dates are set to 01/01/1971 |

Failure-item file: TestID, RfRID (reason for rejection), RfRType (F/P/A/M), LocationID, DMark. Lookup tables (`lookup.zip`) give descriptions of failure reasons.

## Phase II raw extract

| Item | Detail |
|------|--------|
| Source | DfT anonymised MOT tests and results: https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test (files from https://data.dft.gov.uk/anonymised-mot-test/) |
| Licence | UK Open Government Licence (OGL) as stated on the dataset page (see Licence row above; the attribution wording is still a to-do) |
| Date collected | 2026-12-11 |
| Format | Plain text, `\|`-delimited, UTF-8, one header line, columns exactly as published |
| Files | `data/raw/mot_test_result_sample.txt` (417,421 bytes, 4,815 data rows); `data/raw/mot_test_item_sample.txt` (154,623 bytes, 6,957 data rows; columns test_id, rfr_id, rfr_type_code, location_id, dangerous_mark); `data/raw/lookup/*.csv` (the 6 lookup files from `lookup.zip`, unchanged: item_detail, item_group, mdr_fuel_types, mdr_rfr_location, mdr_test_outcome, mdr_test_type). All well under 50 MB. |
| One record | One MOT test (test_id) of one vehicle (vehicle_id) on one date, with the odometer reading, result and vehicle details. One item-file row = one reason for rejection / advisory recorded in one test. |
| Selection method | Every row of `dft_test_result_2022.zip` and `dft_test_result_2023.zip` whose `vehicle_id mod 20000 = 7` (header once; rows copied unchanged, 2022 rows then 2023 rows, in published order). Item rows are every row of `dft_test_item_2022/2023.zip` whose test_id is in the selected tests. No row is edited. A vehicle-based sample keeps each selected vehicle's whole 2022–2023 history, so odometer readings can be compared over time. |
| Reproduce | `scripts/extract_mot_sample.sh 20000 7` (streams with curl + funzip, ~14 min, nothing large saved). funzip prints "zipfile has more than one entry--rest ignored"; it reads the first entry, which is the data file in each archive. Counts: `python3 -I scripts/quality_counts.py data/raw/mot_test_result_sample.txt`. SHA-256 of result file: `4e89c232…4213`; item file: `2df2ed1b…8166b`. |
| Personal data | None. Columns are test_id, vehicle_id (anonymous), test_date, test_class_id, test_type, test_result, test_mileage, postcode_area (area only, 1–2 letters), make, model, colour, fuel_type, cylinder_capacity, first_use_date. No names, addresses, plates, VINs or station ids. |

## Data quality counts (result file, 4,815 rows; counted, not fixed)

| Check | Count |
|-------|------:|
| Total rows (excluding header) | 4,815 (2,309 from 2022, 2,506 from 2023) |
| Rows with wrong number of fields | 0 |
| Distinct vehicles | 2,162 |
| Tests per vehicle: min / avg / max | 1 / 2.23 / 7 |
| Vehicles with 2 or more tests / 3 or more tests | 1,881 / 622 |
| Missing (blank) odometer reading | 24 |
| Zero odometer reading | 0 |
| Readings in km vs miles | Cannot be counted: the published layout has **no unit column**. The 2022–2023 files are read as miles (the card's note on km applies to pre-2022 data). |
| Readings above 500,000 / equal to 99,999 or 999,999 | 0 / 0 |
| Duplicate rows (identical full line) | 0 |
| Duplicate test_ids | 0 |
| Missing or invalid test_date / first_use_date | 0 / 0 |
| first_use_date = 1971-01-01 (unknown placeholder) | 0 |
| first_use_date after test_date | 0 |
| Blank make / model / colour / fuel_type | 0 / 0 / 0 / 0 |
| Make spelling variants (same name, different punctuation) | 1 group: `HARLEY DAVIDSON` vs `HARLEY-DAVIDSON` |
| Model values not upper-case | 19 |
| Colour, fuel_type, postcode_area, test_type, test_result not upper-case | 0 |
| Distinct make / model / colour / fuel_type / postcode_area | 62 / 486 / 18 / 7 / 118 |
| Blank cylinder_capacity | 45 |
| Re-tests (test_type RT) | 643 (4,172 are NT) |
| Consecutive same-vehicle reading pairs (valid readings, ordered by test_date; same-date rows in file order) | 2,631 |
| **Consecutive readings that go DOWN** | **11 pairs, in 11 vehicles** (largest drop 110,799) |
| Consecutive readings equal | 347 |
| Item file: rows / tests with items / fully identical duplicate rows | 6,957 / 2,531 / 17 |
| Item file: rows by rfr_type_code | A 4,749, F 1,449, M 427, P 331 |

Notes: the 11 drops are flagged for review, not proof of fraud (see known issues). Equal readings include same-day re-tests. Mileage data in this extract is cleaner than the known-issues list suggests (no zeros or 99999 artefacts), but a sample of 4,815 rows cannot rule them out in the full files.

## Personal data

The dataset contains no names, addresses or registration plates. Vehicles are identified by an anonymous VehicleID and test locations only by postcode area (user guide v5.1; Wilson et al., 2013, also note that plates and test-station ids are withheld). TrueKm will not try to re-identify vehicles or owners. The app will show anonymous IDs only, and any user records in the system will be test accounts, not real people.

## Known quality issues to handle in Phase II

- Units: miles vs kilometres (pre-2022).
- Zero mileage means missing, not a real reading.
- Odd values such as 99999 or 999999 are common data-entry artefacts (Wilson et al., 2013).
- Lower later readings can be typing errors, so alerts are flagged for review, not treated as proof of fraud.
- The 2018 MOT regime change affects some fields (dataset page).
