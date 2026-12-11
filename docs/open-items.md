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
| rules-engine | A validator that executes the rules files. D02 and R14 are already enforced by `scripts/checks.py`; everything else (R01–R13, R15, R16, D03–D33, M01–M03, P01–P08) is documentation only. Note R02: the `%z` datetime format accepts `Z`, so only the rule rejects it. | `rules/*.yaml` |
| project-sampling-design | Where the portal gets `project.samplingDesign` (rule P07). | `core/rules/core-rules.yaml` |
| source | Rules carry `source: build plan 8.x`; replace with review references where they exist. | `rules/*.yaml` |
| later profiles | Camtrap DP supplement, movement and fatality profiles. | |
