# Open items

Every `TODO(<topic>)` in this directory, and the plan items deferred from the first build.
Other differences from the build plan are listed in
[architecture](architecture.md#differences-from-the-build-plan).

| Topic | What is open | Where |
| --- | --- | --- |
| themes | The keyword-theme list. Until it exists, `keyword-themes.csv` has headers only and `themes` has no enum. | `core/vocabularies/keyword-themes.csv` |
| species-groups | Species groups and their members; SKOS output for them. | `core/vocabularies/species-group*.csv` |
| sensitive-taxa | The list of taxa whose exact locations must not be published. REWI scientists maintain it; until it has rows, nothing is coarsened for being sensitive. One row per taxon: `scientificName`, `taxonRank` (`species`, `subspecies` or `genus`; a genus covers every species in it), `reason`, `status` (`active` or `deprecated`), `addedInVersion`. | `core/vocabularies/sensitive-taxa.csv` |
| behaviors | The behaviors list is a starter list; confirm it. | `core/vocabularies/behaviors.csv` |
| release-hosting | Publish releases at `BASE_URL` (GitHub Pages or other); `release.yml`; `build_site.py`; dry-run release. `BASE_URL` is an identifier until then. | `config.yaml` |
| zenodo | Archive releases and add the DOI to `CITATION.cff`. | `CITATION.cff` |
| templates | One workbook per profile is built. Not done from plan 9.1: per-area-type-group workbooks with the columns rules D06, D14 and D19 forbid hidden. (The workbooks were confirmed to open in Excel on 2026-12-10.) | `scripts/build_templates.py` |
| data-dictionary | `build_docs.py`: `data-dictionary.md` per profile. | |
| r-smoke-test | Read each example with the R frictionless package. | |
| frictionless-upgrade | Move to frictionless 5.21+ together with the REWI portal. CI already runs 5.21 as a non-blocking job. | `requirements.txt` |
| frictionless-exclusiveMinimum | Switch `rewi:exclusiveMinimum` to the native keyword once per-resource validation runs in a v2 context. Checked 2026-12-11: frictionless 5.18 rejects the keyword in any schema; 5.21 enforces it only when the resource is validated inside a package whose `$schema` is Data Package v2, and a resource validated on its own (as the portal's per-file upload check does) fails with "requires datapackage v2", even with a v2 Table Schema `$schema`. Needs frictionless-upgrade first, then per-file validation run in a v2 package context; until then the portal's `exclusive_minimum` package check enforces it. | table schemas |
| frictionless | Confirm frictionless-py validates a package that contains the non-tabular `location_geometries` resource without error (plan 6.6); no test package includes it yet. | |
| rules-engine | A validator that executes the rules files, to live in ckanext-validation. D02 and R14 are enforced by `scripts/checks.py` (their rules name the check in `check:`); everything else is documentation only. The engine reads core rules plus the profile's, applies a rule to the `applies_to` tables the package has, and its conformance suite is the invalid test packages (`rule:` in `expected.yaml`). Still to settle: a machine form for each condition (a `check:` name per rule, or declarative expressions); R04 and one other rule have severity `error / warning`, which the engine needs split into two rules. Note R02: the `%z` datetime format accepts `Z`, so only the rule rejects it. | `rules/*.yaml` |
| project-sampling-design | Where the portal gets `project.samplingDesign` (rule P07). | `core/rules/core-rules.yaml` |
| source | Rules carry `source: build plan 8.x`; replace with review references where they exist. | `rules/*.yaml` |
| later profiles | Camera-trap (see the [Camtrap DP crosswalk](crosswalks/camtrap-dp.md)), movement and fatality profiles. | |
| nabat-vocabularies | `clutter-types` and `water-types` (Passive Acoustic) have headers only: fill them from the NABat appendix. | `core/vocabularies/` |
| acoustic-taxon-codes | The code lookup of design 4.9 (bat 6- and 4-letter codes, couplets, frequency groups, bird alpha codes to `scientificName`). | `core/vocabularies/` |
| acoustic-importers | Kaleidoscope, then BirdNET, then SonoBat importers under `scripts/importers/` (design section 7); a BirdNET example package. | |
| acoustic-docs | Passive Acoustic user guide and data-entry workbook guide, like REWI Observational's. | `profiles/rewi-passive-acoustic/docs/` |
| acoustic-final-answer | Compute the final answer per recording (rule AC14) in `scripts/checks.py` and report it, as design 4.10 says. | `scripts/checks.py` |
| camtrap-export | A Camtrap DP exporter per the [crosswalk](crosswalks/camtrap-dp.md); media and observations mapping. | |
| portal-acoustic | Vendor `rewi-passive-acoustic` into the portal as `rewi_passive_acoustic_1_0_0`; its vendoring script names the REWI Observational paths. | `rewi-data-portal` |
| curtailment | Wind-turbine curtailment, as decided 2026-12-14. **Design:** a `curtailment_regimes` table with one row per regime: start and end dates; daily start and end times relative to a reference point (dawn, dusk, sunrise, sunset) with an offset; cut-in speed; whether blades are feathered below cut-in. A many-to-many table links regimes to `turbines`. Not built yet. Open: the exact time-reference vocabulary and units (offset in minutes; cut-in speed in m/s needs a unit suffix). | `core/table-schemas/` |
| infrastructure-ids | Confirm the identifiers the crosswalks use: the HIFLD Electric Power Transmission Lines ID field (`hifldLineID`) and the USWTDB `case_id` (`uswtdbCaseID`); rules that check them against pinned copies, like D05 does for EIA. | `core/table-schemas/` |
| infrastructure-rules | D34–D38 (reference sites, transmission lines, turbines, solar arrays) are documentation until the rules engine. | `core/rules/core-rules.yaml` |
| portal-rename | The portal vendors `rewi-solar-observational` as `rewi_solar_observational_1_0_0`; after the rename to `rewi-observational`, its vendoring paths, package-type key, warehouse mapping and seed need updating. | `rewi-data-portal` |
| location-comparisons | `location_groups` cannot express group-to-group comparisons. A location belongs to at most one group per `groupType`, and `pair` means exactly two locations (rule D33). So a cluster of points on a facility cannot be recorded as compared with a cluster on a reference site (e.g. restored habitat), nor matched cluster to cluster when a site has several clusters, nor compared with several references. `site_references` covers only whole sites, and only when the reference is a separate site. Proposed: a `groups` table (groupID, groupType), `location_groups` as membership only, and a `group_comparisons` table (infrastructureGroupID, referenceGroupID, comparisonType) mirroring `site_references`. | `core/table-schemas/location_groups-table-schema.json` |
