# Contributing

- **New vocabulary value:** open a "Vocabulary value" issue with the value, label, definition
  and the profile it belongs to. Values are never deleted: they are marked `deprecated` and,
  where one exists, point at their replacement in `replacedBy`.
- **Schema change:** open a "Schema change" issue. Follow `docs/versioning.md` to decide
  whether it is a patch, minor or major change.
- **Pull requests:** edit only source files (definitions, table schemas, vocabularies,
  rules, manifest). Run `python scripts/build_all.py` and commit the regenerated files, then
  `python scripts/check.py`. CI runs the same check.
- **Examples and tests** use fictional values only: no real names, no email outside
  `example.org`, no EIA plant codes, no coordinates of real study sites.
- Profiles and definitions describe shape only: no `if`, `then`, `else`, `dependencies` or
  `not`. Conditions go in a rules file.
