# Open items

Every `TODO(<topic>)` in this directory, and the plan items deferred from the first build.
Other differences from the build plan are listed in
[architecture](architecture.md#differences-from-the-build-plan).

| Topic | What is open | Where |
| --- | --- | --- |
| sensitive-taxa | The list of taxa whose exact sampling locations must not be published. REWI scientists maintain it; until it has rows, nothing is coarsened for being sensitive. One row per taxon: `scientificName`, `taxonRank` (`species`, `subspecies` or `genus`; a genus covers every species in it), `reason`, `status` (`active` or `deprecated`), `addedInVersion`. | `core/vocabularies/sensitive-taxa.csv` |
| behaviors | The behaviors list is a starter list; confirm it. | `core/vocabularies/behaviors.csv` |
| release-hosting | Publish releases at `BASE_URL` (GitHub Pages or other); `release.yml`; `build_site.py`; dry-run release. `BASE_URL` is an identifier until then. | `config.yaml` |
| zenodo | Archive releases and add the DOI to `CITATION.cff`. | `CITATION.cff` |
| templates | One workbook per profile is built. Not done from plan 9.1: per-area-type-group workbooks with the columns rules D06, D14 and D19 forbid hidden. (The workbooks were confirmed to open in Excel on 2026-12-10.) | `scripts/build_templates.py` |
| data-dictionary | `build_docs.py`: `data-dictionary.md` per profile. | |
| r-smoke-test | Read each example with the R frictionless package. | |
| frictionless-upgrade | Move to frictionless 5.21+ together with the REWI portal. CI already runs 5.21 as a non-blocking job. | `requirements.txt` |
| frictionless-exclusiveMinimum | Switch `rewi:exclusiveMinimum` to the native keyword once per-resource validation runs in a v2 context. Checked 2026-12-11: frictionless 5.18 rejects the keyword in any schema; 5.21 enforces it only when the resource is validated inside a package whose `$schema` is Data Package v2, and a resource validated on its own (as the portal's per-file upload check does) fails with "requires datapackage v2", even with a v2 Table Schema `$schema`. Needs frictionless-upgrade first, then per-file validation run in a v2 package context; until then the portal's `exclusive_minimum` package check enforces it. | table schemas |
| frictionless | Confirm frictionless-py validates a package that contains the non-tabular `sampling_location_geometries` resource without error (plan 6.6); no test package includes it yet. | |
| rules-engine | A validator that executes the rules files, to live in ckanext-validation. Every active rule names its check (`check:`); the engine implements each by name. `scripts/checks.py` already implements `rewi-unique-keys` (D02) and `rewi-exclusive-minimum` (R14). The engine reads core rules plus the profile's, and applies a rule to the `applies_to` tables the package has. Its conformance suite is the invalid test packages (`rule:` in `expected.yaml`). Note R02: the `%z` datetime format accepts `Z`, so only the rule rejects it. | `rules/*.yaml` |
| project-sampling-design | Where the portal gets `project.samplingDesign` (rule P07). | `core/rules/core-rules.yaml` |
| source | Rules carry `source: build plan 8.x`; replace with review references where they exist. | `rules/*.yaml` |
| later profiles | Camera-trap (see the [Camtrap DP crosswalk](crosswalks/camtrap-dp.md)), movement and fatality profiles. | |
| nabat-vocabularies | `clutter-types` and `water-types` (Passive Acoustic) have headers only: fill them from the NABat appendix. | `core/vocabularies/` |
| acoustic-taxon-codes | The code lookup of design 4.9 (bat 6- and 4-letter codes, couplets, frequency groups, bird alpha codes to `scientificName`). | `core/vocabularies/` |
| acoustic-docs | Passive Acoustic user guide and data-entry workbook guide, like REWI Observational's. | `profiles/rewi-passive-acoustic/docs/` |
| acoustic-final-answer | Compute the final answer per recording (rule AC14) in `scripts/checks.py` and report it, as design 4.10 says. | `scripts/checks.py` |
| camtrap-export | A Camtrap DP exporter per the [crosswalk](crosswalks/camtrap-dp.md); media and observations mapping. | |
| portal-acoustic | Vendor `rewi-passive-acoustic` into the portal as `rewi_passive_acoustic_1_0_0`; its vendoring script names the REWI Observational paths. | `rewi-data-portal` |
| infrastructure-ids | Confirm the identifiers the crosswalks use: the HIFLD Electric Power Transmission Lines ID field (`hifldLineID`) and the USWTDB `case_id` (`uswtdbCaseID`); rules that check them against pinned copies, like D05 does for EIA. | `core/table-schemas/` |
| infrastructure-rules | D34–D39 (reference sites, transmission lines, turbines, solar arrays, curtailment) are documentation until the rules engine. | `core/rules/core-rules.yaml` |
| portal-rename | The portal vendors `rewi-solar-observational` as `rewi_solar_observational_1_0_0`; after the rename to `rewi-observational`, its vendoring paths, package-type key, warehouse mapping and seed need updating. | `rewi-data-portal` |
| curtailment-conditions | Curtailment regimes record dates, daily times, cut-in speed and feathering. Other conditions (e.g. only above a temperature, only in some months of a multi-year regime) are free text in `regimeComments` for now. | `core/table-schemas/curtailment_regimes-table-schema.json` |
| acoustic-importers | On hold until the REWI Passive Acoustic profile is settled. Draft outlines for Kaleidoscope, BirdNET and SonoBat are in `docs/design/importers/`, with the 2026-12-15 decisions; real sample files are needed before building. | `docs/design/importers/` |
| portal-sampling-location-rename | The portal's warehouse mapping, fixtures and tests use `locations`, `locationID`, `location_*` and `length_m` on locations; they need the new names (`sampling_locations`, `samplingLocationID`, `sampling_location_*`, `sampling_location_dimensions`) when the portal vendors this version. | `rewi-data-portal` |
| camera-portal | Portal package type `rewi_camera_trap_1_0_0`: vendoring, the `camtrap` Warehouse schema extended with sampling location, site and facility links (decision 8.5 of the camera design), and an upload flow that steers camera-trap data to REWI Camera Trap rather than plain Camtrap DP. | `rewi-data-portal` |
| camera-export | An exporter from REWI Camera Trap to Camtrap DP 1.0.2 (the final answer only, rule CT14), following the crosswalk. The importer is done: `scripts/importers/camtrap_dp.py`. | `scripts/importers/`, `docs/crosswalks/camtrap-dp.md` |
| shared-identification-reviews | `classification_runs` moved to core (2026-12-15) with rules D42–D44. The review fields of `identifications` (`reviewOfIdentificationID`, `reviewOutcome`, scores) and rules AC07–AC14 / CT09–CT14 are still per profile, because identifications point at recordings in one and at media or events in the other. A core review definition could share them. | `profiles/rewi-*/table-schemas/identifications-table-schema.json` |
| camera-docs | REWI Camera Trap user guide and data-entry workbook guide. | `profiles/rewi-camera-trap/docs/` |
| tag-review | Review the dataset tags built from the metadata dictionary v2 (docs/tags.md): the member taxa of each taxa group and special interest tag (`taxa-tag-members.csv`, especially Migratory Big Game, Meso-carnivores, Pollinators, Aquatic Mammals and Fish); the inferred parents `animals`, `vertebrates` and `mammals`; the Hot Topics definitions (the dictionary has none); Connecticut in FWS Region 5. | `core/vocabularies/` |
| tag-skos | SKOS (Turtle) output of `taxa-groups` and `special-interest-taxa`, generated from the CSVs. | `scripts/` |
| portal-tags | The portal derives the tags of docs/tags.md from each dataset's data, shows them as facets (taxa groups as a tree), and offers the package properties `taxaGroups`, `specialInterestTaxa`, `technologyTypes` and `themes` on the form. | `rewi-data-portal` |
