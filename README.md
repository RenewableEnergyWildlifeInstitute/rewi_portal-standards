# ckanext-rewi_schemas

[ckanext-scheming](https://github.com/ckan/ckanext-scheming) metadata schemas for the
**REWI Research Database** CKAN instance.

This package ships schema definitions only. It deliberately registers no CKAN plugin of
its own — `scheming_datasets` reads the files directly, so there is nothing to add to
`ckan.plugins`.

## Layout

```
ckanext/rewi_schemas/schemas/
└── rewi_dataset.json     # dataset_type: "dataset"
```

`rewi_dataset.json` starts from CKAN's default dataset fields and adds the four
`ckanext-validation` resource fields (`schema`, `validation_options`,
`validation_status`, `validation_timestamp`). Attaching a Frictionless Table Schema to a
resource is what causes it to be validated at all — `ckanext-validation` skips any
resource with no schema, in both sync and async mode.

Because `dataset_type` is `dataset`, this schema **replaces** the stock dataset form
rather than adding a new type alongside it.

## Format

Scheming's loader dispatches on file extension: `.yaml`/`.yml` are parsed as YAML,
anything else as JSON. JSON is used here to stay consistent with per-resource Table
Schemas, which are JSON-only (`resource_schema_validator` calls `json.loads` and has no
YAML path).

## Installing

```
pip install -e 'git+https://github.com/rewi/ckanext-rewi_schemas.git@<SHA>#egg=ckanext-rewi_schemas'
```

Then point CKAN at the schema and register ckanext-validation's presets. Both settings
need the `CKAN___` prefix, because they live under `scheming.`, not `ckan.` — the plain
`CKAN__` form would silently produce dead `ckan.scheming.*` keys:

```
CKAN___SCHEMING__DATASET_SCHEMAS=ckanext.rewi_schemas:schemas/rewi_dataset.json
CKAN___SCHEMING__PRESETS=ckanext.scheming:presets.json ckanext.validation:presets.json
```

`scheming.presets` **overrides** rather than appends, so scheming's own presets must stay
in the list; the validation entry supplies `resource_schema`, `validation_options` and
`hidden_in_form`.

> **Do not set `scheming.dataset_schemas` before this package is installed.** Schemas load
> during `update_config()`, i.e. at plugin init. An unresolvable path raises
> `SchemingException: Could not load ...` and *every* container that loads
> `scheming_datasets` — including the background workers — fails to start.

## Editing schemas

Field and preset reference:
<https://github.com/ckan/ckanext-scheming#field-options>

After changing a schema, restart the CKAN containers; schemas are read once at startup.
