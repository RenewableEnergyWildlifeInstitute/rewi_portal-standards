# REWI core changelog

## 1.0.0 (unreleased)

- First version: shared definitions (contributor, license, project, dateRange, geometry,
  taxon, relatedIdentifier, themes); table schemas `sites`, `site_facilities`, `taxa`;
  core vocabularies; `core-rules.yaml`.
- `vocabularies/sensitive-taxa.csv`: taxa whose exact locations must not be published
  (headers only until REWI scientists fill it). A portal uses it to refuse exact study
  areas for datasets that name one.
- Field documentation for data entry: every field of `sites`, `site_facilities` and
  `taxa` has a description (what it is, how to record it, when to leave it blank, the
  rules that apply), and every measured field states its unit in the new field property
  `"rewi:unit"` (`m`, `acres`, `MW AC`, `decimal degrees (WGS84)`). `check.py` requires
  `rewi:unit` on number fields and on fields whose names carry a unit suffix. Vocabulary
  definitions filled in where the meaning is clear; the rest are listed in
  `docs/open-items.md`. No field names, types or constraints changed.
- Every vocabulary now lives in `core/vocabularies/`, shared by all profiles: the
  plot profile vocabularies moved here from the profile's `vocabularies/` folder
  (names and values unchanged).
- Vocabularies: every `TODO(definition)` is filled. `management-regimes` is replaced by
  `management-methods` (`mown`, `hayed`, `grazed`, `rowCropped`, `prescribedFire`,
  `herbicide`, `none`, `hardSurface`); `covariate-variables` replaces the wet-bulb
  variables with `globeTemperatureUnderPanels` and `globeTemperatureBetweenRows`;
  `habitat-classes` has twelve classes with NLCD-style criteria, in the order to check
  them (`riverine` and `wetland` added); `historical-land-uses` gains `wetland`,
  `riparian` and `openWater`; `group-types` and `planting-contexts` are defined.
- `site_facilities.capacityMW_AC` and `projectFootprintArea_acres` describe the phase the
  row covers; `coordinateUncertainty_m` is the accuracy of the point only (descriptions
  only).
- `build_enums.py`: a field with `"rewi:separator"` gets a `pattern` of separator-joined
  vocabulary values instead of an `enum`.
- The plot profile was renamed from "SolSource Established Plot" (`solsource-plot`) to
  "REWI Solar Observational" (`rewi-solar-observational`) before its first release; core
  files are unchanged except for text that names the profile. It was then renamed
  "REWI Observational" (`rewi-observational`), still before its first release, because its
  surveys take place at solar, wind and transmission sites and at reference sites.
- **Multi-profile layout.** Core has a `manifest.yaml` with its id, version and the
  package-level shape (a JSON Schema fragment); `config.yaml` keeps only `BASE_URL`. The
  build finds every profile by its `profiles/<id>/manifest.yaml`, so no profile is named
  in the scripts.
- **Protocol is core.** New definition `protocol` (`id` required; `title`, `description`,
  `methodReference`, `targetTaxaComplete`). The core profile requires `protocol` and
  `targetTaxonomic`; each profile adds its own protocol fields.
- **Requirements every profile had are now core.** A contributor requires `roles`, a taxon
  (in `taxonomic` and `targetTaxonomic`) requires `taxonRank`, and `project` requires
  `individualAnimals`. A Data Package v1 `role` alone no longer passes.
- **Shared location tables.** `locations` (without plot dimensions), `location_groups`,
  `location_habitats`, `location_facilities` and `location_management` moved here from
  REWI Observational. Their rules moved with them (D07–D10, D22b, D31–D33), as did
  the rules that apply to every profile: D02, R14 (now with `check:` naming the
  `checks.py` check), R02 (every datetime field) and R10 (both covariate tables). Rule IDs
  are unchanged.
- New vocabularies for REWI Passive Acoustic: `deployment-end-reasons`,
  `acoustic-target-groups`, `microphone-orientations`, `microphone-mounts`,
  `recording-modes`, `classification-methods`, `review-scopes`, `acoustic-software`,
  `acoustic-label-types`, `acoustic-score-types`, `review-outcomes`, `presence-methods`;
  `clutter-types` and `water-types` are headers only (open item `nabat-vocabularies`).
- `vocabularies/unit-suffixes.csv`: the field-name suffixes and names that fix a unit, with
  UCUM codes where the mapping is unambiguous. `check.py` reads it, so the list is no
  longer hardcoded. Adds `_Hz`, `_dB` and `_dBVPa`.
- **Reference sites:** new table `site_references` (`referenceSiteID`,
  `infrastructureSiteID`, `comparisonType`; many-to-many) and vocabulary
  `comparison-types` (`pairedControl`, `unpairedControl`). A reference site keeps a
  land-cover or management `siteType`. Rules D34 and D35.
- **Infrastructure beyond solar:**
  - new tables `transmission_lines` (with `hifldLineID` and `voltage_kV`) and `turbines`
    (with `uswtdbCaseID`, hub height, rotor diameter);
  - link tables `location_turbines` and `location_transmission_lines`;
  - `trackingType` and `panelDensity` moved from `location_facilities` into a new
    `location_solar_arrays` table;
  - `facility-elements` gains `turbine`, `metTower`, `collectionLine`, `substation`,
    `transmissionStructure` and `rightOfWay`;
  - new vocabularies `current-types` and `transmission-structure-types`;
  - `microphone-mounts` gains `transmissionStructure`;
  - the `_kV` unit suffix;
  - rules D36 to D38;
  - D03, D05 and D08 are reworded for solar, wind and transmission; D04 moved to core and
    now counts from the first data collected (a survey or a deployment).
- One `siteType` per site: a plant with both wind and solar is two sites sharing
  `eiaPlantCode` (descriptions and rule D05).
- `check.py` lint: a required table must not have a foreign key to an optional table,
  because frictionless rejects a key to a resource the package does not contain.
- **Wind-turbine curtailment:** new table `curtailment_regimes` (season dates; daily start
  and end as a reference point plus an offset in minutes; cut-in speed; feathering below
  cut-in) and many-to-many table `turbine_curtailment_regimes`; vocabulary
  `time-references`; unit suffix `_mps` (m/s); rule D39.
- **Simpler location groups:** a `pair` is two or more matched locations, on one site or
  across sites. A location may be in several groups of one type (primary key
  `locationID`, `groupType`, `groupID`). Rule D33 (exactly two) is removed. Comparisons
  between clusters, or with reference sites, are made by grouping, with no comparisons
  table.
- **Rules:** every active rule names its check (`check:`, unique). R04 and D30 are split
  so that each rule has one severity: R17 (dates before 1980) and D40 (shape far from
  its location) are the warnings.
- **"Location" is now "sampling location"** everywhere, to match the language of field
  crews: table `locations` → `sampling_locations`; `location_*` tables →
  `sampling_location_*`, with `location_transmission_lines` → `sampling_location_powerlines`
  (Excel's 31-character sheet-name limit); fields `locationID` → `samplingLocationID` and
  `parentLocationID` → `parentSamplingLocationID`. Breaking for the portal's warehouse
  mapping and vendored files.
- **Fencing:** `sampling_location_facilities` gains `fenceType` (vocabulary `fence-types`),
  `fenceHeight_m`, `fenceGaps` (vocabulary `fence-gap-types`: none, intentional,
  unintentional, both), `fenceGapWidth_m` and `fenceGapHeight_m` (size of the largest gap)
  and `fenceGapComments`; rule D41.
- **Help text:** example values in field descriptions are in double quotes.
  `sampling_location_groups` describes clusters of spatially dependent sampling locations,
  with an example.
- **Rules:** an optional `explanation:` gives a rule in plain language for data-entry teams
  (shown on the workbook's Rules sheet); a rule has exactly one severity.
- **For REWI Camera Trap:** vocabularies `capture-methods`, `camera-feature-types`
  (Camtrap DP's feature types plus `fenceGap`), `observation-levels`, `camera-label-types`,
  `camera-software`, `camera-score-types`; `behaviors` gains `vigilant` and
  `crossingFence`; unit suffix `_deg` (degrees of angle). `review-outcomes` and
  `classification-methods` definitions cover camera images as well as sound.
- **`classification_runs` moved to core** (2026-12-15) from REWI Passive Acoustic and
  REWI Camera Trap, which had the same table. Help text covers sound and images; it keeps
  `sensitivity`. Vocabularies `acoustic-software` and `camera-software` are merged into
  `classification-software`. New core rules D42 (review runs are manual and give
  `reviewScope`), D43 (manual runs name the analyst, was AC12) and D44 (manual runs are
  never primary, was part of AC10).
- **Dataset tags** from REWI's metadata dictionary v2 (docs/tags.md):
  vocabularies `taxa-groups` (hierarchical through `broader`),
  `special-interest-taxa`, `technology-types`, `fws-regions`, `continents`,
  `us-states` (FWS region and continent per state) and the filled
  `keyword-themes` (hot topics, solar and wind interaction summaries); member
  taxa of each taxa tag in `taxa-tag-members.csv`, replacing the empty
  `species-groups` and `species-group-members`. Optional package properties
  `taxaGroups`, `specialInterestTaxa` and `technologyTypes`; `themes` now has
  an enum.
