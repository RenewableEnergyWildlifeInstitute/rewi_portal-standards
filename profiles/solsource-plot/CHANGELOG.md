# SolSource Established Plot changelog

## 1.0.0 (unreleased)

- First version: protocol definition; tables `locations`, `location_groups`,
  `location_habitats`, `location_facilities`, `location_management`, `surveys`,
  `survey_covariates`, `observations`, `opportunistic_observations`; the
  `location_geometries` GeoJSON resource; plot vocabularies (now in `core/vocabularies/`); `plot-rules.yaml`.
- Searched area is recorded with `proportionSearched` (review Q1); D15 is removed.
- `surveys` gains the search-effort fields `searchDuration_min` (active minutes, greater
  than zero) and `observerCount`; rule R15 keeps them consistent with the survey times and
  observer codes. The user guide's "Search effort" section defines a survey's effort.
- Excel data-entry workbooks, generated from the schemas: `templates/solsource-plot-template.xlsx`
  (blank: start sheet, one sheet per table with dropdowns and checks, field guide,
  vocabularies, rules) and `templates/solsource-plot-example-tortoise.xlsx` (the example,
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
