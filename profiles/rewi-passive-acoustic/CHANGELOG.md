# REWI Passive Acoustic changelog

## 1.0.0 (unreleased)

- First version, from `docs/design/rewi-passive-acoustic.md`: protocol definition
  (requires `targetTaxaComplete`); tables `deployments`, `deployment_covariates`,
  `recordings`, `classification_runs`, `identifications`, `presence`, with the core
  `sites`, `site_facilities`, `taxa` and location tables; `acoustic-rules.yaml`
  (AC01–AC14); the `example-bats` example (Kaleidoscope primary run, SonoBat second
  opinion, a manual review, a deployment ended by battery failure); invalid tests.
- `recordings.channel` is required (0 for mono), unlike the design, because the
  `uniqueKeys` check skips rows with an empty cell and so would never catch a repeated
  file name.
- Lists the new core tables `site_references`, `transmission_lines`, `turbines`,
  `location_solar_arrays`, `location_turbines` and `location_transmission_lines` (all
  optional), so detectors at wind turbines, on transmission structures and at reference
  sites are described the same way as in REWI Observational.
- Lists the curtailment tables, so acoustic data at wind turbines can record curtailment.
- Uses the renamed sampling location tables and fields (see core). Workbook: example values
  are quoted; each column note names its vocabulary; columns with a defined vocabulary
  have italic headers (legend and an explanation on the Start sheet); help text cites no
  rule IDs; the Rules sheet shows each rule's plain-language explanation.
- `classification_runs` now comes from core (same columns; `software` uses
  `classification-software`). AC07 narrowed to `reviewOutcome`; AC10 to one primary run
  per recording; AC12 removed (now core D43).
