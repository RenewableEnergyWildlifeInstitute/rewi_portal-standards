# Architecture

## Components

Each component is a directory with a `manifest.yaml` that sets its `id`, `version`,
`title` and the package-level shape. The scripts find components by their manifests, so
adding a profile means adding a directory; no script names a profile.

- **REWI core** (`core/`, `core/manifest.yaml`): what every REWI package shares.
  - The core profile requires the package metadata every package carries, including
    `protocol` and `targetTaxonomic`.
  - The definitions (`contributor`, `license`, `project`, `protocol`, `taxon`, …).
  - A library of table schemas that profiles pick from:
    - sites and what is on them: `sites`, `site_facilities` (solar and wind),
      `transmission_lines`, `turbines`, and `site_references` (which infrastructure site a
      reference site is compared with);
    - `taxa`;
    - sampling locations: `sampling_locations`, `sampling_location_groups`, `sampling_location_habitats`,
      `sampling_location_facilities`, `sampling_location_solar_arrays`, `sampling_location_turbines`,
      `sampling_location_powerlines`, `sampling_location_management`.
    - classification: `classification_runs` (software runs and manual reviews), for the
      profiles that label files (Passive Acoustic, Camera Trap).
  - Every vocabulary, `unit-suffixes.csv`, and the rules for those tables and for the
    package.
- **REWI Observational** (`profiles/rewi-observational/`): field observation surveys at
  established plots, transects and points, at solar, wind and transmission sites and
  their reference sites.
  - A protocol definition and the profile's own tables: `sampling_location_dimensions`, `surveys`,
    `survey_covariates`, `observations`, `opportunistic_observations`.
  - The `sampling_location_geometries` GeoJSON resource and its rules.
- **REWI Passive Acoustic** (`profiles/rewi-passive-acoustic/`): autonomous acoustic
  detectors at fixed stations.
  - A protocol definition and the profile's own tables: `deployments`,
    `deployment_covariates`, `recordings`, `identifications`,
    `presence`.
  - Its rules. Design and rationale: [design](design/rewi-passive-acoustic.md).
- **REWI Camera Trap** (`profiles/rewi-camera-trap/`): camera traps at fixed sampling
  locations, based on Camtrap DP 1.0.2 with REWI names.
  - A protocol definition (requires `baitType`) and the profile's own tables:
    `deployments`, `media`, `identifications`, with the core `classification_runs`. Runs
    and reviews work as in REWI Passive Acoustic; identifications are media- or event-level.
  - Its rules (CT01–CT16). Design: [design](design/rewi-camera-trap.md); field-by-field
    record: [Camtrap DP crosswalk](crosswalks/camtrap-dp.md#rewi-camera-trap-fields).

A profile is `allOf` three schemas: the Data Package v2 profile, the core profile, and the
profile's own shape.

### Manifests

```yaml
id: rewi-observational        # equals the directory name; in every URL
version: "1.0.0"                    # the only place the version is set
title: ...
description: ...
definitions: plot-definitions.json  # in definitions/; optional
package:                            # JSON Schema fragment for datapackage.json
  required: [...]                   #   (core: everything every package needs)
  properties:
    protocol: protocol              #   a string = $ref to that definition here
    contributors: {type: array, items: {$ref: 'core:contributor'}}
resources:                          # profiles only
  - {name: sampling_locations, path: sampling_locations.csv, schema_from: core, required: true}
  - {name: surveys,   path: surveys.csv,   schema_from: profile, required: true}
```

- **`$ref` shorthands in `package`.** `defs:<name>` refers to this component's
  definitions and `core:<name>` to the core definitions. The build turns each into a
  versioned URL.
- **What a profile's `package` does.** It only adds to the core profile, which applies
  anyway. A profile tightens a core definition by pointing a property at its own
  definition. For example, REWI Observational's `protocol` requires `observationSource`
  and the other fields of its method.
- **What `resources` becomes.** It is turned into the `oneOf` of resource entries (fixed
  `name`, `path` and table schema URL) and into a `contains` clause for each required
  resource. `schema_from: core` takes the table schema from `core/table-schemas/`,
  `profile` from the profile's own `table-schemas/`, and `none` means a non-tabular
  resource (`format` fixed).

### Reusing tables across profiles

A table that more than one profile needs lives in `core/table-schemas/`, with one schema
and one URL, so the same table pools across profiles in a warehouse. A profile that needs
more columns on a shared table does not change the shared schema. It adds a table of its
own that links one-to-one to the shared table. For example, REWI Observational's plot
dimensions are in `sampling_location_dimensions`, which links to core `sampling_locations`. Rules for a
shared table go in the core rules.

**Profiles split by method, not by the kind of site.** REWI Observational and REWI
Passive Acoustic each serve solar, wind and transmission sites and reference sites. What
differs between kinds of site is described by core tables (`site_facilities`,
`transmission_lines`, `turbines`, `sampling_location_solar_arrays`, …) and by rules keyed on
`siteType`, not by separate profiles.

**A required table never has a foreign key to an optional one.** frictionless rejects a
foreign key to a resource that the package does not contain, even when every cell is
blank. So a link to an optional table, such as a sampling location to its turbine, goes in an
optional link table (`sampling_location_turbines`), not in the required table. `check.py` enforces
this. Moving a table into core changes its URL, so it is a
major change for a released profile (see [versioning](versioning.md)).

Every table-schema field has a `description` written for the people who enter data:
what the value is, how to record it, when to leave it blank, and the rules that tie it to
other columns. Every measured field carries its unit in the field property
`"rewi:unit"` (words a field crew reads, e.g. `m`, `m²`, `minutes`, `MW AC`,
`decimal degrees (WGS84)`, `proportion 0–1`, `percent 0–100`). frictionless and the Table
Schema profile accept extra field properties, as they do `rewi:exclusiveMinimum`.
`check.py` requires `rewi:unit` on every `number` field. It also requires it on every
field whose name ends in a unit suffix or is a unit-bearing name, with exactly the unit
that `core/vocabularies/unit-suffixes.csv` gives: `_m` → `m`, `_m2` → `m²`,
`_s` → `seconds`, `_min` → `minutes`, `_acres` → `acres`, `MW_AC` → `MW AC`, `_Hz` → `Hz`,
`_dB` → `dB`, `_dBVPa` → `dBV/Pa`, and `latitude`/`longitude` → decimal degrees. So a
name and its unit cannot drift apart. The suffix puts the unit in the column header
itself, where it survives when a CSV is separated from its schema. The same name then
means the same unit in every profile, which makes pooled tables safe to union. The
file also gives UCUM codes for machine use. The check is on the schemas, not on the
data: a value typed in feet into an `_m` column is caught only by its range.

Profiles and definitions describe shape only. Every condition ("required when", "must
match", "sums to") lives in a rules file, which documents it for people and for a future
rules engine.

## Sources and generated files

| Source (edit these) | Generated (never edit) |
| --- | --- |
| `definitions/*.json` (except `$id` and `enum`) | `$id` and `enum` in definitions |
| `table-schemas/*.json` (except `constraints.enum` and the `constraints.pattern` of `rewi:separator` fields) | those constraints |
| `vocabularies/*.csv` | (the enums above) |
| `core/manifest.yaml`, `config.yaml` | `core/profile/rewi-core-profile.json` |
| `profiles/<id>/manifest.yaml` | `profiles/<id>/profile/<id>-profile.json` and `.bundled.json` |
| all of the above, `rules/*.yaml`, `examples/` | `templates/*.xlsx` (Excel data-entry workbooks) |

`scripts/build_all.py` regenerates everything; `scripts/check.py` fails when a generated
file is stale.

## Excel templates

`scripts/build_templates.py` writes, for every profile directory with a `manifest.yaml`,
`templates/<profile>-template.xlsx` and one filled `templates/<profile>-<example>.xlsx`
per package in `examples/`. It reads only the bundled profile (resource names, paths and
schema URLs), the manifest (required tables), the table schemas, `core/vocabularies/` and
the rules files, so a new profile gets workbooks with no code change.

- **Sheets:** `Start here`; one sheet per table, parents before children (from the foreign
  keys), header row = the exact field names; `Field guide`; `Vocabularies`; `Rules`; and a
  hidden, protected `Lists` sheet holding the dropdown values as named ranges.
- **What Excel enforces** (as you type, not on paste): vocabulary dropdowns (active values
  only; for a `rewi:separator` field the dropdown only informs, so a typed `;` list goes
  through unchecked); a dropdown of identifiers already entered in the parent table for single-column
  foreign keys (warning only); whole/decimal number ranges including minimum, maximum and
  "greater than" for `rewi:exclusiveMinimum`; `true`/`false`; the shape of dates
  (`YYYY-MM-DD`) and date-times (`YYYY-MM-DDThh:mm:ss±hh:mm`, so no `Z`). Text, date,
  date-time and boolean columns are formatted as Text, so Excel keeps leading zeros and
  does not convert dates.
- **Header notes** (hover over a column name) show, in order: the name, the description,
  the unit (`rewi:unit`), the type, required or optional, the allowed range or pattern, the
  vocabulary values (listed when short) and its name, primary/unique keys and links, and
  an example. Each comment box is sized from its wrapped text so nothing is clipped.
  The crew-facing guide to the workbook is
  `profiles/<profile>/docs/data-entry-workbook.md`; keep it in step when the layout or
  the validations change.
- **What is only documented** (header notes, Field guide, Rules): required columns
  (marked by colour; Excel cannot require a cell), patterns, uniqueness and primary or
  unique keys, every rule in the rules files.
- **Reproducible output.** openpyxl stamps the current time; the build writes fixed
  document dates and fixed zip entry times instead, so a rebuild gives identical bytes
  with the same openpyxl and zlib. The standards commit is not written into the workbook
  (a committed file cannot name its own commit): `Start here` shows the component
  versions and a fingerprint of the sources. `build_all.py --check` compares workbooks
  by the content of their zip entries, not by bytes, so a different zlib build does not
  make a current workbook look stale.
- **Back to a package.** `scripts/xlsx_to_package.py` writes one CSV per table with every
  schema column (frictionless matches fields exactly), whole numbers without `.0`, Excel
  dates as ISO text, trimmed text, and a `datapackage.json` whose metadata comes from
  `--descriptor` and whose resources are rebuilt from the profile. `check.py` (step 10)
  turns each example workbook back into a package and validates it like the examples.

## Published paths

Every URL is `BASE_URL` (from `config.yaml`) followed by one of these paths. `{v}` is the
component's version from its manifest, and `<id>` is the profile id. `scripts/paths.py`
builds this table from the manifests it finds; no other file hardcodes a URL.

| Repository path | Published path |
| --- | --- |
| `core/profile/rewi-core-profile.json` | `core/{v}/rewi-core-profile.json` |
| `core/definitions/rewi-definitions.json` | `core/{v}/rewi-definitions.json` |
| `core/table-schemas/<resource>-table-schema.json` | `core/{v}/table-schemas/<resource>-table-schema.json` |
| `core/vocabularies/<name>.csv` | `core/{v}/vocabularies/<name>.csv` |
| `core/rules/core-rules.yaml` | `core/{v}/rules/core-rules.yaml` |
| `profiles/<id>/profile/<id>-profile.json` | `profiles/<id>/{v}/<id>-profile.json` |
| `profiles/<id>/definitions/<file>.json` | `profiles/<id>/{v}/<file>.json` |
| `profiles/<id>/table-schemas/<resource>-table-schema.json` | `profiles/<id>/{v}/table-schemas/<resource>-table-schema.json` |
| `profiles/<id>/rules/<file>.yaml` | `profiles/<id>/{v}/rules/<file>.yaml` |

`BASE_URL` is not served yet (TODO(release-hosting)). The checks never fetch it: they map
these URLs to the repository files.

## Portal compatibility

The standards are portal-neutral, but they must validate the same way in the tools a
portal actually runs. The REWI portal runs frictionless-py 5.18.0 (pinned by the
ckanext-validation fork it uses), so this repository pins the same version.

- **`rewi:exclusiveMinimum`.** frictionless 5.18 rejects a native `exclusiveMinimum`
  constraint in a Table Schema, and 5.21 accepts it only inside a Data Package v2 package,
  not when a resource is validated on its own. So a field that must be greater than zero
  carries `constraints.minimum: 0` plus the field property `"rewi:exclusiveMinimum": 0`,
  and the REWI `exclusive_minimum` check rejects a value equal to 0. No integer field
  needs it (they use `minimum: 1`). TODO(frictionless-exclusiveMinimum).
- **`uniqueKeys`.** frictionless keeps but does not enforce Table Schema v2 `uniqueKeys`;
  the REWI `unique_keys` check does (rule D02). A combination with an empty cell is skipped.
- **Several values in one cell (`rewi:separator`).** A vocabulary field that may hold more
  than one value (e.g. `observations.behavior`, `flying;nectaring`) stays a `string` and
  carries `"rewi:separator": ";"`. `build_enums.py` then writes a `constraints.pattern`
  that accepts one or more vocabulary values joined by `;` with no spaces, instead of an
  `enum`. The Table Schema `list` type is not used: frictionless 5.18 cannot check its
  items against a vocabulary. The workbook keeps the dropdown but lets typed lists through.
- **The checks** live in `scripts/checks.py`, which imports only frictionless and attrs, so
  a portal vendors it verbatim. frictionless 5.18 `Package.validate()` ignores its
  `checklist` argument, so apply the checks resource by resource, as `check.py` does.
- **Self-referencing foreign keys** say `"resource": ""` (`sampling_locations.parentSamplingLocationID`):
  the older tableschema library that ckanext-validation uses rejects a reference with no
  `resource` key.
- **Bundled profile.** Each profile's `<id>-profile.bundled.json` is its canonical profile
  plus verbatim copies of the core profile and the definitions files under
  `definitions` (`_rewi_core_profile`, `_rewi_definitions`, `_profile_definitions`),
  each keeping its `$id`. A draft-07 validator resolves the absolute REWI
  refs to those copies, so a portal validates offline with no URL mapping. Only the Data
  Package v2 ref stays external. `check.py` proves the canonical and bundled profiles
  report identical issues on every test package. The bundle is not published.
- **Resources in the profile** are fixed by `name`, `path` and `schema` (the table schema
  URL). A portal that assembles `datapackage.json` from uploaded files writes those
  canonical values, not its storage paths.
- **`sampling_location_geometries`** is part of the standard, but only its shape is checked here
  (rule D30 is deferred); a portal may store it as a supplementary file until then.

## Rules and the rules engine

The rules files are the input of the rules engine, which will live in ckanext-validation
(TODO(rules-engine)). This repository holds the rules; the engine executes them.

- For a package of profile P, the engine loads `core/rules/core-rules.yaml` plus P's
  rules files. Rule IDs are unique across that set.
- A rule applies to the `applies_to` tables the package actually has. `'*'` means every
  table; `package`, `contributors` and the like mean parts of the descriptor.
- Every active rule names its check in `check:` (`rewi-…`, unique across all rules files),
  for example `rewi-deployment-times-are-in-order`. The engine implements each check
  under that name; `scripts/checks.py` already implements two of them,
  `rewi-unique-keys` (D02) and `rewi-exclusive-minimum` (R14).
- An optional `explanation:` says what the rule means for the person entering data, in
  plain language with no rule IDs; the workbook's Rules sheet shows it instead of the
  description.
- A rule has one severity. A condition that is partly an error and partly a warning is
  two rules (R04 and R17, D30 and D40).
- Message placeholders: `{file}`, `{row}`, `{column}`, `{value}` and any column name are
  filled in by the validator. Any other placeholder is a value the rule computes.
- Each invalid test package's `expected.yaml` may name its `rule:`. The invalid packages
  are the engine's conformance suite.
- `check.py` step 11 lints all of this.

## Tests

`check.py` runs every check in build plan 9.2 except the optional R smoke test, with the
network refused, for every profile it finds. It also runs a workbook round trip (step 10,
see [Excel templates](#excel-templates)) and a rules-file lint (step 11). The invalid test
packages each fail for one reason, named in `expected.yaml`. `eiaPlantCode` values are not
allowed in examples or tests, except the reserved fictional code `999999` used by the
duplicate-key test.

## Differences from the build plan

[`BUILD_PLAN.md`](../BUILD_PLAN.md) is the plan this repository was built from. It is kept
as a record and is not updated. Where the build differs from it, this list and
[open items](open-items.md) are current.

| Plan | What was built | Why |
| --- | --- | --- |
| A separate repository, `rewi-portal-standards` | This repository, `rewi_portal-standards` (first built in `standards/` of the former ckanext-rewi_schemas repository, then moved to the root when the old CKAN plugin was removed) | Decided at build time |
| Python 3.11+, frictionless-py 5.21.x | frictionless-py 5.18.0; CI runs Python 3.10 | Match the portal (see "Portal compatibility") |
| `exclusiveMinimum: 0` in table schemas | `minimum: 0` plus `"rewi:exclusiveMinimum": 0`, enforced by `checks.py` | frictionless 5.18 rejects the native keyword |
| D02 removed, `uniqueKeys` left to frictionless | D02 kept and enforced by the `unique_keys` check | frictionless does not enforce `uniqueKeys` |
| Check 4 serves `build/` over a local HTTP session | `scripts/paths.py` maps every URL to a repository file; no server, no network | The checks run with the network refused |
| No bundled profile | `rewi-observational-profile.bundled.json`, for portals | Lets a portal validate offline with no URL mapping |
| `.github/workflows/check.yml` and `release.yml` | `ci/standards-check.yml`, not active; no release workflow | Pushing workflows needs the `workflow` token scope; release hosting is open |
| `build_docs.py`, `build_site.py`, `build/`, R smoke test | Not built | Deferred; see [open items](open-items.md) |
| Three workbooks, one per area-type group, with forbidden columns hidden; a `Lookups` sheet; no package metadata in the workbook | One workbook per profile with every column; a hidden `Lists` sheet; plus a filled example workbook and `xlsx_to_package.py`. Metadata still comes from outside the workbook (`--descriptor`, or the portal form) | Asked for per profile; per-group variants are open (see [open items](open-items.md), `templates`) |
| Section 2 decisions left open | The defaults: `$schema` and draft-07; `proportionSearched` (D15 removed); species groups and keyword themes as header-only TODOs; `BASE_URL` `https://standards.rewi.org/`; CC-BY-4.0 and MIT | Answers given at build time |
