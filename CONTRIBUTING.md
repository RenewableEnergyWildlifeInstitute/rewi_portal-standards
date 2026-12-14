# Contributing

## Proposing a change

Open an issue on
[the GitHub repository](https://github.com/RenewableEnergyWildlifeInstitute/rewi_portal-standards/issues/new/choose)
using one of its templates:

- **Vocabulary value:** give the value, label, definition and the vocabulary file it
  belongs to.
- **Schema change:** say which component and file, the change, and whether it is a patch,
  minor or major change under [versioning](docs/versioning.md).
- **Bug:** something in the standards or their checks is wrong.

## Making a change

1. Branch from `main`.
2. Edit only source files: definitions, table schemas, vocabularies, rules, manifests
   (`core/manifest.yaml`, `profiles/<id>/manifest.yaml`, which also hold the versions),
   `config.yaml`. The list of sources and generated files is in
   [architecture](docs/architecture.md#sources-and-generated-files).
3. Run `python scripts/build_all.py` and commit the regenerated files. These include the
   Excel workbooks in `profiles/*/templates/`: they are built from the table schemas,
   vocabularies and rules, so never edit them in Excel. To change a workbook, change its
   sources (or `scripts/build_templates.py`) and rebuild. A schema or vocabulary change
   always changes the workbooks; commit them with it.
4. Run `python scripts/check.py`. CI is not active yet (see [README](README.md#ci)), so
   this local run is the only check.
5. Add a line to the component's `CHANGELOG.md` under the next version.

## Adding a profile

Make `profiles/<id>/` with a `manifest.yaml` (see
[architecture](docs/architecture.md#manifests)), its definitions, table schemas, rules,
at least one example package and invalid test packages. Use the core tables where they
fit: a column one profile needs goes in a profile table linked to the core table, not in
the core schema. Then run `build_all.py` and `check.py`; no script needs changing.

## Rules for content

- Vocabulary values are never deleted. They are marked `deprecated` and, where one
  exists, point at their replacement in `replacedBy`.
- Profiles and definitions describe shape only: no `if`, `then`, `else`, `dependencies`
  or `not`. Conditions go in a rules file.
- Examples and tests use fictional values only: no real names, no email outside
  `example.org`, no EIA plant codes, no coordinates of real study sites.
