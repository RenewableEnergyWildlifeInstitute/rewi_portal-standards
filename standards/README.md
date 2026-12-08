# REWI portal standards

Frictionless Data Package profiles for wildlife data collected around renewable energy
facilities. They describe the shape of the data and the rules it must follow. They do not
depend on any portal; a portal uses them by copying files from a pinned commit (see the
[root README](../README.md#how-the-rewi-data-portal-uses-this-repository)).

| Component | Version | What it covers |
| --- | --- | --- |
| REWI core (`core/`) | 1.0.0 (unreleased) | Package metadata every REWI package carries; the `sites`, `site_facilities` and `taxa` tables |
| SolSource Established Plot (`profiles/solsource-plot/`) | 1.0.0 (unreleased) | Field observation surveys at established plots, transects and points: locations, surveys, observations, opportunistic sightings |

## Quick start

Needs Python 3.10 or later and git.

```
cd standards
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

python scripts/check.py              # all checks; prints "all checks passed"
python scripts/build_all.py --check  # fails if a generated file is stale
python scripts/build_all.py          # rebuild generated files after editing sources
```

The scripts find their files from their own location, so they also run from the
repository root (`python standards/scripts/check.py`). `check.py` never uses the network.

## Using a profile

A package names its profile in `$schema` and follows Data Package v2:

```json
{"$schema": "https://standards.rewi.org/profiles/solsource-plot/1.0.0/solsource-plot-profile.json", ...}
```

`https://standards.rewi.org/` is an identifier for now; nothing is served there yet
([open items](docs/open-items.md), `release-hosting`).

To prepare a package, start from `profiles/solsource-plot/examples/example-tortoise/` and
read the [user guide](profiles/solsource-plot/docs/user-guide.md).

Plain `frictionless validate` does not check everything: `uniqueKeys` and "greater than
zero" need the REWI checks in `scripts/checks.py`. Why, and how to apply them, is in
[architecture](docs/architecture.md#portal-compatibility). `check.py` validates only the
example and test packages in this directory; it takes no package path.

## Layout

| Path | Contents |
| --- | --- |
| `config.yaml` | `BASE_URL` and component versions (set nowhere else) |
| `requirements.txt` | pinned Python dependencies |
| `core/` | core definitions, table schemas, vocabularies, rules, generated core profile, `CHANGELOG.md` |
| `profiles/solsource-plot/` | plot definitions, `manifest.yaml`, table schemas, vocabularies, rules, generated profiles, example, tests, user guide, `CHANGELOG.md` |
| `scripts/` | `build_all.py` (runs `build_enums.py` and `build_profiles.py`), `check.py`, `checks.py` (REWI frictionless checks), `paths.py` (URL mapping) |
| `vendor/datapackage-v2/` | offline copies of the Data Package v2 profiles |
| `ci/standards-check.yml` | the CI workflow, not yet active (see [CI](#ci)) |
| `docs/` | [architecture](docs/architecture.md), [versioning](docs/versioning.md), [open items](docs/open-items.md) |
| `CONTRIBUTING.md` | [how to propose and make changes](CONTRIBUTING.md) |
| `CITATION.cff` | how to cite the standards |
| `LICENSE`, `LICENSE-CODE` | licences (below) |
| `BUILD_PLAN.md` | the original build plan; historical |

The issue templates for the standards are in `.github/ISSUE_TEMPLATE/` at the repository
root.

Which files are sources and which are generated is in
[architecture](docs/architecture.md#sources-and-generated-files). Generated files are
committed.

## Licences

Schemas, vocabularies, rules, examples and documentation: CC-BY-4.0 (`LICENSE`).
Scripts: MIT (`LICENSE-CODE`).

## CI

`ci/standards-check.yml` runs `build_all.py --check` and `check.py` on every pull request
that touches `standards/`, with frictionless 5.18.0 (must pass) and 5.21.0
(informational). It is not active: GitHub only runs workflows from
`.github/workflows/`, and pushing a file there needs a token with the `workflow` scope.
To switch it on, move it to `.github/workflows/standards-check.yml`. Until then, run the
two commands from the quick start before every push.
