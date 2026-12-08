# REWI portal standards

Frictionless Data Package profiles for wildlife data collected around renewable energy
facilities. This directory is portal-neutral: it describes the shape of the data and the
rules it must follow, and names no portal, plugin or setting.

| Component | Version | What it covers |
| --- | --- | --- |
| REWI core (`core/`) | 1.0.0 | Package metadata every REWI package carries; the `sites`, `site_facilities` and `taxa` tables |
| SolSource Established Plot (`profiles/solsource-plot/`) | 1.0.0 | Field observation surveys at established plots, transects and points: locations, surveys, observations, opportunistic sightings |

## Using a profile

A package names its profile in `$schema` and follows Data Package v2:

```json
{"$schema": "https://standards.rewi.org/profiles/solsource-plot/1.0.0/solsource-plot-profile.json", ...}
```

Start from `profiles/solsource-plot/examples/example-tortoise/` and read
`profiles/solsource-plot/docs/user-guide.md`.

Validate with the pinned tools:

```
pip install -r requirements.txt
python scripts/check.py
```

Plain `frictionless validate` checks types, constraints and foreign keys, but not
`uniqueKeys` or strict positivity (`rewi:exclusiveMinimum`). Those two need the REWI
checks in `scripts/checks.py` (see `docs/architecture.md`).

## Layout

| Path | Contents |
| --- | --- |
| `config.yaml` | `BASE_URL` and component versions (set nowhere else) |
| `core/`, `profiles/solsource-plot/` | definitions, table schemas, vocabularies, rules, generated profiles |
| `scripts/` | build and check scripts |
| `vendor/datapackage-v2/` | offline copies of the Data Package v2 profiles |
| `docs/` | architecture, versioning, open items |
| `BUILD_PLAN.md` | the build plan this directory was built from |

Generated files (profiles, `enum`s written from vocabularies, the bundled profile) are
committed. `python scripts/build_all.py` rebuilds them; `check.py` fails if they are stale.

## Licences

Schemas, vocabularies, rules and documentation: CC-BY-4.0 (`LICENSE`).
Scripts: MIT (`LICENSE-CODE`).

## CI

`ci/standards-check.yml` runs `build_all.py --check` and `check.py` on every pull request
that touches `standards/`, with frictionless 5.18.0 (required) and 5.21.0 (informational).
To switch it on, move it to `.github/workflows/` at the repository root.
