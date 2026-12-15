# REWI Observational changelog

## 1.0.0 (unreleased)

- First version: protocol definition; tables `locations`, `location_groups`,
  `location_habitats`, `location_facilities`, `location_management`, `surveys`,
  `survey_covariates`, `observations`, `opportunistic_observations`; the
  `location_geometries` GeoJSON resource; plot vocabularies (now in `core/vocabularies/`); `plot-rules.yaml`.
- Searched area is recorded with `proportionSearched` (review Q1); D15 is removed.
- `surveys` gains the search-effort fields `searchDuration_min` (active minutes, greater
  than zero) and `observerCount`; rule R15 keeps them consistent with the survey times and
  observer codes. The user guide's "Search effort" section defines a survey's effort.
- Excel data-entry workbooks, generated from the schemas: `templates/rewi-observational-template.xlsx`
  (blank: start sheet, one sheet per table with dropdowns and checks, field guide,
  vocabularies, rules) and `templates/rewi-observational-example-tortoise.xlsx` (the example,
  filled). `scripts/xlsx_to_package.py` turns a filled workbook into a package. No schema
  changes.
- Field documentation for data entry: every field of the nine plot tables has a description
  (what it is, how to measure or record it, blank versus 0 or `unknown`, the rules that
  apply), and every measured field states its unit in `"rewi:unit"` (e.g. `m`, `m²`,
  `seconds`, `minutes`, `people`, `proportion 0–1`, `percent 0–100`). The workbook header
  notes now read: description, unit, type, required, allowed values, vocabulary values,
  keys, example, in comment boxes sized to their text; the Field guide sheet follows the
  same column order. The user guide gains a "Units" section. No field names, types or
  constraints changed.
- Field meanings settled (descriptions only): `location_facilities.panelDensity` is the
  ground coverage ratio; a transect's `latitude`/`longitude` are its start point;
  `coordinateUncertainty_m` is the accuracy of the point only (not Darwin Core
  `coordinateUncertaintyInMeters`); `location_habitats.rank` follows extent;
  `location_management.validTo` is the inclusive last day (rule D09).
- `location_management.managementRegime` is replaced by `managementMethods` (one or more
  values of the new core vocabulary `management-methods`, which adds `prescribedFire`,
  `herbicide` and `none` and drops `nativeManaged` and `minimalManagement`; nativeness is
  `seedMixType`) and `mowingsPerYear`; rules D31 and D32.
- `observations.behavior` may hold several behaviours separated by `;`. Multi-valued
  vocabulary fields carry the new field property `"rewi:separator": ";"` and get a
  `pattern` instead of an `enum`; the workbook's dropdown lets a typed list through.
- `survey_covariates`: `wetBulbTemperatureSun` and `wetBulbTemperatureShade` are replaced by
  `globeTemperatureUnderPanels` and `globeTemperatureBetweenRows` (black globe of a handheld
  WBGT meter, 10 cm above the ground); new optional column `instrument`; rule R16; the
  globe range is −40 to 80 °C (rule R10).
- `habitatClass` gains `riverine` and `wetland`, and its values are listed in the order to
  check them; `historicalLandUse` gains `wetland`, `riparian` and `openWater`. Rule D33: a
  `pair` group has exactly two locations.
- New guide for data-entry crews: `docs/data-entry-workbook.md` (filling in the Excel
  workbook, exporting, checking and uploading). The user guide gains sections on several
  values in one cell, location coordinates and groups, habitat classes, vegetation
  management and survey covariates.
- Renamed from "SolSource Established Plot" (`solsource-plot`) to
  "REWI Observational" (`rewi-observational`) before its first release: folder
  `profiles/rewi-observational/`, files `rewi-observational-profile.json`,
  `rewi-observational-template.xlsx` and so on, URLs
  `https://standards.rewi.org/profiles/rewi-observational/1.0.0/...`, release tags
  `rewi-observational-vX.Y.Z`. Version stays 1.0.0; no fields, rules or vocabularies
  changed. The workbook's Start here sheet now describes the validation that works today
  (table by table, or the portal) instead of `frictionless validate datapackage.json`.
- **Location tables are core.** `locations`, `location_groups`, `location_habitats`,
  `location_facilities` and `location_management` are REWI core tables, shared with
  other profiles; their schema URLs changed to `core/1.0.0/table-schemas/`.
- **New table `location_dimensions`:** `length_m`, `width_m`, `radius_m`,
  `truncationDistance_m`, `shape` and `designArea_m2` moved out of `locations` into a
  table with one row per location (rules D06, R07 and D20 now name it).
- `protocol.id`, `methodReference` and `targetTaxaComplete` are defined in core; this
  profile's protocol keeps `observationSource`, `observationAreaType`,
  `detectionFilter` and `baitType`, and still requires `targetTaxaComplete`. The
  tightened contributor, taxon and project requirements are core now (same effect).
- Profile shape comes from `manifest.yaml` (`package`, `resources`, `version`);
  `schema_from: plot` is now `schema_from: profile`.
- **Renamed** from REWI Solar Observational (`rewi-solar-observational`) to REWI
  Observational (`rewi-observational`) before the first release: the same method serves
  solar, wind and transmission sites and their reference sites. Profile and schema URLs,
  file names and workbook names change with the id.
- Lists the new core tables `site_references`, `transmission_lines`, `turbines`,
  `location_solar_arrays`, `location_turbines` and `location_transmission_lines` (all
  optional). New valid test `infrastructure-and-reference`, and invalid tests
  `comparisonType-unknown` and `location_turbines-orphan-turbineID`. The user guide gains
  "Reference sites"; the workbook guide covers the new sheets.
- Lists the curtailment tables (`curtailment_regimes`, `turbine_curtailment_regimes`).
  The guides describe `pair` as two or more matched locations, possibly across sites.
  R04 is split into R04 (future dates, error) and R17 (before 1980, warning), and D30 into
  D30 (errors) and D40 (warning). D06 is retitled "Location dimensions fit the area type".
  New invalid test `cutInSpeed-zero`.
- Uses the renamed sampling location tables and fields (see core). Workbook: example values
  are quoted; each column note names its vocabulary; columns with a defined vocabulary
  have italic headers (legend and an explanation on the Start sheet); help text cites no
  rule IDs; the Rules sheet shows each rule's plain-language explanation.
- New invalid test `fenceType-unknown`.
