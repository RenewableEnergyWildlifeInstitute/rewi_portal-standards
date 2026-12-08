# ckanext-rewi_schemas

This repository holds two unrelated things. The name comes from the first one.

| Part | Path | What it is | Status |
| --- | --- | --- | --- |
| REWI portal standards | [`standards/`](standards/README.md) | Frictionless Data Package profiles for wildlife data collected around renewable energy facilities: the REWI core profile and the SolSource Established Plot profile 1.0.0, with table schemas, vocabularies, rules, an example, tests and build and check scripts | Active. Version 1.0.0, not yet released |
| Legacy CKAN plugin | [`ckanext/rewi_schemas/`](ckanext/rewi_schemas/README.md), `setup.py`, `MANIFEST.in` | Scheming schemas and a "validation template" dropdown for a CKAN site | Not in use. Kept for reference |

The two parts share nothing. No code under `ckanext/` reads `standards/`, and the Python
package built by `setup.py` does not include it.

## Which branch

- `solsource-plot-profile` holds `standards/`. It has not been merged into `main` yet.
- `main` holds only the legacy plugin.

Work on the standards on a branch from `solsource-plot-profile` until it is merged.

## Where to go next

| You want to | Read |
| --- | --- |
| Prepare a SolSource Established Plot data package | [user guide](standards/profiles/solsource-plot/docs/user-guide.md) |
| Run the checks, or find your way around `standards/` | [`standards/README.md`](standards/README.md) |
| Propose or make a change to a schema or vocabulary | [`standards/CONTRIBUTING.md`](standards/CONTRIBUTING.md) |
| Understand how the standards are built and why | [`standards/docs/architecture.md`](standards/docs/architecture.md) |
| Decide on a version number, or pin a version | [`standards/docs/versioning.md`](standards/docs/versioning.md) |
| See what is unfinished | [`standards/docs/open-items.md`](standards/docs/open-items.md) |
| Read the original build plan | [`standards/BUILD_PLAN.md`](standards/BUILD_PLAN.md) (historical) |
| Understand the old CKAN plugin | [`ckanext/rewi_schemas/README.md`](ckanext/rewi_schemas/README.md) |

## How the REWI data portal uses this repository

The REWI data portal (the `rewi-data-portal` repository) does not install anything from
here as a Python package. Its CKAN extension lives in its own repository, at
`ckan/extensions/ckanext-rewi_schemas`. Despite the shared name, that extension is not
this repository's plugin.

The portal copies files from `standards/` instead:

1. `ckan/tools/vendor_rewi_standards.py` in the portal copies, byte for byte, the files
   the SolSource plot package type needs from one commit of this repository. It reads
   them with `git show <commit>:standards/...`, so the state of your working tree does
   not matter.

   ```
   python ckan/tools/vendor_rewi_standards.py --from ~/dev/ckanext-rewi_schemas --ref <commit>
   ```

2. They land in the portal's package type `solsource_plot_1_0_0`, together with a
   `VENDORED_FROM` file that records the repository and commit, and `SHA256SUMS`.
   `standards/scripts/checks.py` is copied to the portal's `packages/standard_checks.py`.
3. The portal's tests check the vendored files against `SHA256SUMS`.

To update the portal after a change here: commit and push the change, then run the
vendoring script in the portal with the new commit and run its tests.

Pin a full commit SHA. There are no release tags yet; when there are, pin a tag (see
[versioning](standards/docs/versioning.md)). The portal currently pins `42319f6` on
`solsource-plot-profile`. When that branch is merged into `main`, use a merge commit
rather than a squash or rebase, so the pinned commit stays reachable.

## Licences

| Content | Licence |
| --- | --- |
| `standards/`: schemas, vocabularies, rules, examples and documentation | CC-BY-4.0 ([`standards/LICENSE`](standards/LICENSE)) |
| `standards/scripts/` | MIT ([`standards/LICENSE-CODE`](standards/LICENSE-CODE)) |
| Legacy CKAN plugin | `setup.py` declares AGPL; there is no licence file for it |

How to cite the standards: [`standards/CITATION.cff`](standards/CITATION.cff).

## Repository layout

```
.
├── README.md                 this file
├── .github/ISSUE_TEMPLATE/   issue forms for the standards (vocabulary value, schema change, bug)
├── standards/                the REWI portal standards (own README, licences, scripts)
├── ckanext/rewi_schemas/     legacy CKAN plugin (own README)
├── setup.py, MANIFEST.in     packaging for the legacy plugin only
└── .gitignore
```

Continuous integration for the standards is written but not switched on. See
[`standards/README.md`](standards/README.md#ci).
