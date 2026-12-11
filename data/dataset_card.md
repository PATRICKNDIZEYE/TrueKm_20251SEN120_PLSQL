# Dataset Card — Anonymised MOT tests and results (DfT)

*Draft for Phase 0. Phase II will add real row counts after a sample is loaded.*

| Item | Detail |
|------|--------|
| Name | Anonymised MOT tests and results |
| Publisher | Department for Transport (UK), on data.gov.uk |
| Link | https://www.data.gov.uk/dataset/e3939ef8-30c7-4ca8-9c7c-ad9475cc9b2f/anonymised_mot_test |
| Files base URL | https://data.dft.gov.uk/anonymised-mot-test/test_data/ |
| Licence | "UK Open Government Licence (OGL)" as stated on the dataset page (links to OGL v3.0). I could not open the licence text itself (HTTP 403), so I have not quoted its terms. **To do:** read the licence and copy the required attribution wording here before Phase II. |
| Coverage | MOT tests 2005–2023 (yearly files). The page says it was last updated 29 February 2024. |
| Formats | 2017–2023: ZIP of test results and of failure items; 2005–2016: gzipped text. |
| Size | The page shows no sizes. The HTTP header for `dft_test_result_2023.zip` reports 1,192,881,905 bytes (about 1.2 GB compressed) for that one year. The full dataset is **not** downloaded; TrueKm will load a sample (target: a few hundred thousand tests for a chosen year/class, well above the "few hundred records" minimum). |
| Local copy | Full dataset not downloaded. `data/raw/mot_test_result_2023_first50.txt` holds the header and first 50 rows of the 2023 results file (pipe-delimited), read by streaming the start of the ZIP and stopping. The Phase II sample will also go in `data/raw/`. |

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

## Personal data

The dataset contains no names, addresses or registration plates. Vehicles are identified by an anonymous VehicleID and test locations only by postcode area (user guide v5.1; Wilson et al., 2013, also note that plates and test-station ids are withheld). TrueKm will not try to re-identify vehicles or owners. The app will show anonymous IDs only, and any user records in the system will be test accounts, not real people.

## Known quality issues to handle in Phase II

- Units: miles vs kilometres (pre-2022).
- Zero mileage means missing, not a real reading.
- Odd values such as 99999 or 999999 are common data-entry artefacts (Wilson et al., 2013).
- Lower later readings can be typing errors, so alerts are flagged for review, not treated as proof of fraud.
- The 2018 MOT regime change affects some fields (dataset page).
