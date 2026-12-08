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
