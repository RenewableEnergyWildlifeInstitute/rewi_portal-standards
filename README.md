# REWI portal standards

Frictionless Data Package profiles for wildlife data collected around renewable energy
facilities. They describe the shape of the data and the rules it must follow. They do not
depend on any portal; a portal uses them by copying files from a pinned commit (see
[How the REWI data portal uses this repository](#how-the-rewi-data-portal-uses-this-repository)).

| Component | Version | What it covers |
| --- | --- | --- |
| REWI core (`core/`) | 1.0.0 (unreleased) | Package metadata every REWI package carries (including `protocol`); tables shared by profiles: sites with their infrastructure (solar and wind facilities, transmission lines, turbines) and reference sites, `taxa`, `sampling_locations` and the sampling location tables; `classification_runs` (software runs and manual reviews); every vocabulary |
| REWI Observational (`profiles/rewi-observational/`) | 1.0.0 (unreleased) | Field observation surveys at established plots, transects and points, at solar, wind and transmission sites and their reference sites: plot dimensions, surveys, observations, opportunistic sightings |
| REWI Passive Acoustic (`profiles/rewi-passive-acoustic/`) | 1.0.0 (unreleased) | Autonomous acoustic detectors at fixed stations: deployments, recordings, classification runs, identifications, nightly presence |
| REWI Camera Trap (`profiles/rewi-camera-trap/`) | 1.0.0 (unreleased) | Camera traps at fixed sampling locations, based on Camtrap DP 1.0.2 with REWI names: deployments, media, classification runs, identifications (media- or event-level) |

**Use the REWI method profiles.** They share the core tables (sites, infrastructure,
reference sites, sampling locations, taxa), so biodiversity questions can draw on
observational surveys, acoustic detectors and cameras together. Plain Camtrap DP is an
exchange format: import it into REWI Camera Trap, and export to it when a partner needs it
([crosswalk](docs/crosswalks/camtrap-dp.md)).

Each component's version is set in its `manifest.yaml`.

This repository was called `ckanext-rewi_schemas` and used to hold a small CKAN plugin.
The plugin was unused and has been removed; it is in the git history before the merge of
the standards into `main`.

## Where to go next

| You want to | Read |
| --- | --- |
| Prepare a REWI Observational data package | [user guide](profiles/rewi-observational/docs/user-guide.md) |
| Enter data in Excel | the workbooks in `profiles/rewi-observational/templates/` and [filling in the Excel workbook](profiles/rewi-observational/docs/data-entry-workbook.md) |
| Propose or make a change to a schema or vocabulary | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| Understand how the standards are built and why | [architecture](docs/architecture.md) |
| Add a profile, or share a table between profiles | [architecture: manifests and reusing tables](docs/architecture.md#manifests) |
| Map REWI data to Camtrap DP | [Camtrap DP crosswalk](docs/crosswalks/camtrap-dp.md) |
| Decide on a version number, or pin a version | [versioning](docs/versioning.md) |
| See how datasets are tagged (taxa groups, special interest taxa, technology, region, themes) | [dataset tags](docs/tags.md) |
| See what is unfinished | [open items](docs/open-items.md) |
| Read the original build plan | [`BUILD_PLAN.md`](BUILD_PLAN.md) (historical) |

## Quick start

Needs Python 3.10 or later and git.

```
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

python scripts/check.py              # all checks; prints "all checks passed"
python scripts/build_all.py --check  # fails if a generated file is stale
python scripts/build_all.py          # rebuild generated files after editing sources

# turn a filled Excel template into a package folder
python scripts/xlsx_to_package.py my-data.xlsx my-package/ --descriptor my-datapackage.json
```

The scripts find their files from their own sampling location, so they run from any directory.
`check.py` never uses the network.

## Using a profile

A package names its profile in `$schema` and follows Data Package v2:

```json
{"$schema": "https://standards.rewi.org/profiles/rewi-observational/1.0.0/rewi-observational-profile.json", ...}
```

`https://standards.rewi.org/` is an identifier for now; nothing is served there yet
([open items](docs/open-items.md), `release-hosting`).

To prepare a package, start from `profiles/rewi-observational/examples/example-tortoise/` and
read the [user guide](profiles/rewi-observational/docs/user-guide.md). Teams that enter data in
Excel start from `profiles/rewi-observational/templates/rewi-observational-template.xlsx` (a filled
example is next to it) and export it with `scripts/xlsx_to_package.py`, as
[filling in the Excel workbook](profiles/rewi-observational/docs/data-entry-workbook.md)
explains step by step.

Plain `frictionless validate` does not check everything: `uniqueKeys` and "greater than
zero" need the REWI checks in `scripts/checks.py`. Why, and how to apply them, is in
[architecture](docs/architecture.md#portal-compatibility). `check.py` validates only the
example and test packages in this repository; it takes no package path.

## How the REWI data portal uses this repository

The REWI data portal (the `rewi-data-portal` repository) does not install anything from
here. It copies files instead:

1. `ckan/tools/vendor_rewi_standards.py` in the portal copies, byte for byte, the files
   the REWI Observational package type needs from one commit of this repository. It reads
   them with `git show <commit>:<path>`, so the state of your working tree does not
   matter.

   ```
   python ckan/tools/vendor_rewi_standards.py --from ~/dev/rewi_portal-standards --ref <commit>
   ```

2. They land in the portal's package type `rewi_observational_1_0_0`, together with a
   `VENDORED_FROM` file that records the repository and commit, and `SHA256SUMS`.
   `scripts/checks.py` is copied to the portal's `packages/standard_checks.py`.
3. The portal's tests check the vendored files against `SHA256SUMS`.

To update the portal after a change here: commit and push the change to `main`, then run
the vendoring script in the portal with the new commit and run its tests.

Pin a full commit SHA. There are no release tags yet; when there are, pin a tag (see
[versioning](docs/versioning.md)).

## Layout

| Path | Contents |
| --- | --- |
| `config.yaml` | `BASE_URL` (set nowhere else) |
| `requirements.txt` | pinned Python dependencies |
| `core/` | `manifest.yaml` (version, package shape), core definitions, shared table schemas, every vocabulary (shared by all profiles), rules, generated core profile, `CHANGELOG.md` |
| `profiles/<id>/` | one profile: `manifest.yaml` (version, package shape, tables), definitions, table schemas, rules, generated profiles, examples, tests, `docs/`, `CHANGELOG.md` |
| `profiles/<id>/templates/` | generated Excel data-entry workbooks: a blank template and one filled example per example package |
| `scripts/` | `build_all.py` (runs `build_enums.py`, `build_profiles.py` and `build_templates.py`), `check.py`, `checks.py` (REWI frictionless checks), `paths.py` (components from manifests, URL mapping), `xlsx_to_package.py` (filled workbook to package), `importers/camtrap_dp.py` (Camtrap DP 1.0.2 to REWI Camera Trap; see the [crosswalk](docs/crosswalks/camtrap-dp.md#importing-camtrap-dp)) |
| `vendor/datapackage-v2/` | offline copies of the Data Package v2 profiles |
| `ci/standards-check.yml` | the CI workflow, not yet active (see [CI](#ci)) |
| `docs/` | [architecture](docs/architecture.md), [versioning](docs/versioning.md), [open items](docs/open-items.md), `design/` (profile designs), `crosswalks/` (mappings to other standards) |
| `.github/ISSUE_TEMPLATE/` | issue forms (vocabulary value, schema change, bug) |
| `CONTRIBUTING.md` | [how to propose and make changes](CONTRIBUTING.md) |
| `CITATION.cff` | how to cite the standards |
| `LICENSE`, `LICENSE-CODE` | licences (below) |
| `BUILD_PLAN.md` | the original build plan; historical |

Which files are sources and which are generated is in
[architecture](docs/architecture.md#sources-and-generated-files). Generated files are
committed.

## Licences

Schemas, vocabularies, rules, examples and documentation: CC-BY-4.0 ([`LICENSE`](LICENSE)).
Scripts: MIT ([`LICENSE-CODE`](LICENSE-CODE)).

## CI

`ci/standards-check.yml` runs `build_all.py --check` and `check.py` on every pull request,
with frictionless 5.18.0 (must pass) and 5.21.0 (informational). It is not active: GitHub
only runs workflows from `.github/workflows/`, and pushing a file there needs a token with
the `workflow` scope. To switch it on, move it to `.github/workflows/standards-check.yml`.
Until then, run the two commands from the quick start before every push.
