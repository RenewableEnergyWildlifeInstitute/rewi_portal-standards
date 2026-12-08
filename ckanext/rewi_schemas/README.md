# CKAN plugin `rewi_schemas` (legacy)

> **Status: not in use.** No deployment installs this plugin. The REWI data portal
> (`rewi-data-portal`) has its own, much larger `ckanext-rewi_schemas` extension in
> `ckan/extensions/ckanext-rewi_schemas`. That extension started from this code and has
> since diverged: the `validation_template` field now holds `<type_key>/<role>`, and the
> two templates below survive there only as the `legacy_table_v1` package type. Changes
> made here do not reach the portal. The code is kept for reference until a decision is
> made to delete it.

This page documents the plugin as it is. For the repository as a whole, see the
[root README](../../README.md).

## What it does

[ckanext-scheming](https://github.com/ckan/ckanext-scheming) metadata schemas for the
REWI Research Database, plus a small plugin that lets each resource pick an approved
Frictionless Table Schema from a dropdown instead of uploading its own.

`ckanext-validation` validates a resource against the Table Schema held in the
resource's `schema` field, and skips any resource whose `schema` is empty, in both sync
and async mode. This plugin turns that free-form field into a governed choice:

1. The resource form shows a **Validation template** dropdown listing the JSON files in
   `validation_templates/`.
2. On save, `before_resource_create` and `before_resource_update` resolve the chosen key
   to that file's contents and write it into `schema`.
3. `ckanext-validation` then proceeds as it normally would.

The upload, URL and paste-JSON widget is removed from the form, so the UI offers only
approved templates. The API still accepts a raw `schema`, which is what admin tooling and
harvesters use.

## Layout

```
ckanext/rewi_schemas/
├── plugin.py                          # template helper + IResourceController hooks
├── schemas/
│   ├── rewi_dataset.json              # dataset_type "dataset"
│   └── research_project_group.json    # group_type "research_project" (needs scheming_groups)
└── validation_templates/
    ├── site_metadata_v1.json          # starter: replace with real columns
    └── water_quality_sample_v1.json   # starter
```

`setup.py` and `MANIFEST.in` at the repository root package this directory. They do not
include `standards/`.

## Adding a template

Drop a Table Schema JSON file into `validation_templates/` and restart CKAN. The dropdown
is built from disk at request time, so no schema edit is needed. The filename stem is the
stored key; the descriptor's optional top-level `title` is the label shown to users.

Templates are themselves validated: `resource_schema_validator` runs
`tableschema.validate()` over whatever gets written into `schema`, so a malformed template
fails at save time rather than silently mis-validating data.

## Divergence from upstream

Kept small, so upstream changes are easy to absorb:

- `schemas/rewi_dataset.json` is `ckanext-validation`'s own
  `examples/ckan_default_schema.json` (itself a reimplementation of CKAN's stock dataset
  form) with these changes:
  - one resource field added (`validation_template`);
  - the `schema` field keeps `"preset": "resource_schema"` and overrides only
    `form_snippet`. Scheming merges as `dict(preset, **field)`, so validators, output
    validators and the display snippet are still inherited from upstream's preset;
  - REWI example text in four `form_placeholder` values (tags, author, author email,
    resource name).
- The fields themselves are upstream's. No core CKAN or plugin code is patched.

## Installing

```
pip install -e 'git+https://github.com/RenewableEnergyWildlifeInstitute/ckanext-rewi_schemas.git@<SHA>#egg=ckanext-rewi_schemas'
```

Add `rewi_schemas` to `ckan.plugins`, before `validation`: its `before_resource_create`
must populate `schema` before validation looks at it.

Then point scheming at the schema. These settings must be written into `ckan.ini`, not
supplied as `CKAN___SCHEMING__*` environment variables:

```
ckan config-tool /srv/app/ckan.ini \
  "scheming.dataset_schemas=ckanext.rewi_schemas:schemas/rewi_dataset.json" \
  "scheming.presets=ckanext.scheming:presets.json ckanext.validation:presets.json"
```

Scheming reads both inside its own `update_config()`, which runs before ckanext-envvars
has copied environment variables into the config. Set through environment variables they
resolve to nothing: `package_types()` returns `[]`, CKAN falls back to the stock dataset
form, and no error is logged. Scheming's source flags this itself (`FIXME: need to read
configuration in update_config`).

`scheming.presets` overrides rather than appends, so scheming's own presets must stay
listed; the validation entry supplies `resource_schema`, `validation_options` and
`hidden_in_form`.

To use the research project group schema, also enable the `scheming_groups` plugin and
set `scheming.group_schemas=ckanext.rewi_schemas:schemas/research_project_group.json`.

> Do not enable `scheming.dataset_schemas` before this package is installed. An
> unresolvable path raises `SchemingException` during plugin init, and every container
> loading `scheming_datasets`, including background workers, fails to start.

## Notes

- Dataset schemas are read at startup and templates at request time. Restart CKAN after
  changing a dataset schema.
- Clearing the dropdown clears `schema`, which switches validation off for that resource.
- An unknown template key is rejected with a `ValidationError` rather than silently
  ignored, and keys cannot traverse outside `validation_templates/`.

## Licence

`setup.py` declares AGPL, but the repository has no licence file for this code. The
`standards/` licences do not cover it.
