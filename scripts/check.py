"""Every check from build plan 9.2, offline. Exit status 1 on any failure.

    python scripts/check.py

1. JSON parses; profiles and definitions are valid draft-07; table schemas
   validate against the Data Package v2 Table Schema profile (vendored) and
   frictionless.
2. Generated files equal a fresh build.
3. Lint: no if/then/else/dependencies/not in profiles or definitions;
   ``contains`` only to require a named resource; nothing beside a ``$ref``;
   no native ``exclusiveMinimum`` in table schemas; self-references use
   ``"resource": ""``; no required table has a foreign key to an optional
   one, and every foreign-key target is in the manifest; every number field, and every field whose name ends in
   a unit suffix or is a unit-bearing name (core/vocabularies/unit-suffixes.csv),
   has the matching ``"rewi:unit"``; the bundled copies equal their sources.
4. Every ``$ref`` and schema URL resolves to a file in this repository.
5. Vocabulary CSVs have the required columns and no duplicate values; no value
   of the last release has gone (once a release exists).
6. Examples and tests/valid pass frictionless (with the REWI checks) and the
   profile.
7. Each tests/invalid package fails with the error in its expected.yaml.
8. Examples and tests: emails only at example.org; no eiaPlantCode other than
   the reserved fictional 999999.
9. Released version folders are unchanged (once a release exists).
10. Excel workbooks: each example workbook, turned back into a package by
    xlsx_to_package.py, passes step 6, reads the same rows as its source
    example and has the same CSV text (up to trailing zeros in decimals),
    also after typical Excel edits (real dates, TRUE/FALSE, padded text);
    the blank template gives every required table's full header; Excel cell
    values (1.0, dates, booleans) convert to the text the schemas expect.
11. Rules files: required keys, allowed layer/severity/status, ids unique
    across core and each profile, applies_to names a resource or package
    target, every active rule has a unique check name (and every check in
    checks.py is named by a rule), and an invalid test's ``rule`` is an active
    rule of its profile.
12. Importers: each case of scripts/importers/tests/camtrap-dp converts to a
    package that passes step 6, with the counts and report entries of its
    expected.yaml.
Also: the canonical profile (resolved from this repository) and the bundled
profile (no REWI URL resolvable) report the same issues for every package.

The network is refused for the whole run.
"""
import csv
import glob
import json
import os
import re
import shutil
import socket
import sys
import tempfile

import jsonschema
import yaml

import build_all
import build_profiles
import build_templates
import checks as rewi_checks
import paths
import xlsx_to_package

FAILURES = []


def fail(message):
    FAILURES.append(message)
    print('FAIL ' + message)


def rel(path):
    return os.path.relpath(path, paths.ROOT)


def _refuse_network(*args, **kwargs):
    raise OSError('check.py runs offline; refused a network connection')


# -- inventory ----------------------------------------------------------------

def table_schemas():
    return [path for comp in paths.components() for path in comp.table_schemas()]


def profiles_and_definitions():
    out = [comp.definitions_path for comp in paths.components() if comp.definitions_path]
    out.append(paths.core().profile_path)
    for comp in paths.profiles():
        out += [comp.profile_path, comp.bundle_path]
    return out


def owned_packages(kind):
    """[(profile component, package directory)] for 'valid' or 'invalid'."""
    return [(comp, d) for comp in paths.profiles() for d in comp.package_dirs(kind)]


def packages(kind):
    return [d for comp, d in owned_packages(kind)]


def walk(node, path=()):
    yield path, node
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk(value, path + (key,))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, path + (index,))


# -- 1 ------------------------------------------------------------------------

def check_parse_and_meta():
    for path in sorted(glob.glob(os.path.join(paths.ROOT, '**', '*.json'), recursive=True)):
        if '/build/' in path:
            continue
        try:
            paths.load_json(path)
        except ValueError as exc:
            fail('{}: not JSON ({})'.format(rel(path), exc))
    for path in profiles_and_definitions():
        try:
            jsonschema.Draft7Validator.check_schema(paths.load_json(path))
        except jsonschema.SchemaError as exc:
            fail('{}: not valid draft-07: {}'.format(rel(path), exc.message))
    from frictionless import Schema
    meta = jsonschema.Draft7Validator(
        paths.load_json(os.path.join(paths.VENDOR_DP2, 'tableschema.json')))
    for path in table_schemas():
        doc = paths.load_json(path)
        for err in meta.iter_errors(doc):
            fail('{}: Table Schema v2: {}'.format(rel(path), err.message[:200]))
        report = Schema.validate_descriptor(doc)
        if not report.valid:
            for err in report.flatten(['message']):
                fail('{}: frictionless: {}'.format(rel(path), err[0]))
        try:  # what ckanext-validation runs on a resource schema
            import tableschema
        except ImportError:
            continue
        try:
            tableschema.validate(doc)
        except Exception as exc:  # tableschema raises its own exceptions
            fail('{}: tableschema: {}'.format(rel(path), exc))


# -- 2 ------------------------------------------------------------------------

def check_generated():
    for path in build_all.stale(build_all.build()):
        fail('stale generated file (run scripts/build_all.py): ' + path)


# -- 3 ------------------------------------------------------------------------

FORBIDDEN = {'if', 'then', 'else', 'dependencies', 'not'}
SCHEMA_MAPS = {'properties', 'definitions', 'patternProperties'}


def _schema_keys(path):
    """True if the last key of ``path`` is a JSON Schema keyword, not a
    property name inside ``properties``/``definitions``."""
    return not (len(path) >= 2 and path[-2] in SCHEMA_MAPS)


#: Units fixed by a field-name suffix or by the whole name, from
#: core/vocabularies/unit-suffixes.csv. A field matching one must carry
#: exactly this "rewi:unit", so a name and its documented unit cannot drift
#: apart. The longest matching suffix wins (``_m2`` before ``_m``).
UNIT_SUFFIXES_CSV = os.path.join(paths.VOCABULARIES, 'unit-suffixes.csv')


def unit_table():
    """({whole name: unit}, [(suffix, unit)] longest first)."""
    names, suffixes = {}, []
    with open(UNIT_SUFFIXES_CSV, encoding='utf-8', newline='') as fh:
        for row in csv.DictReader(fh):
            if row['kind'] == 'name':
                names[row['match']] = row['unit']
            else:
                suffixes.append((row['match'], row['unit']))
    suffixes.sort(key=lambda item: -len(item[0]))
    return names, suffixes


UNIT_NAMES, UNIT_SUFFIXES = unit_table()


def expected_unit(name):
    if name in UNIT_NAMES:
        return UNIT_NAMES[name]
    for suffix, text in UNIT_SUFFIXES:
        if name.endswith(suffix):
            return text
    return None


def _lint_unit(path, field):
    """Every number field, and every field whose name implies a unit, states
    its unit in "rewi:unit" (a non-empty string); only numeric fields have one."""
    name, unit = field['name'], field.get(build_templates.UNIT)
    where = '{}: field {}'.format(rel(path), name)
    if 'unit' in field:
        fail('{} has a "unit" property; use "{}"'.format(where, build_templates.UNIT))
    if unit is not None and (not isinstance(unit, str) or not unit.strip()):
        fail('{}: "{}" must be a non-empty string'.format(where, build_templates.UNIT))
        return
    if unit is not None and field.get('type') not in ('number', 'integer'):
        fail('{} is not a number but has "{}"'.format(where, build_templates.UNIT))
    want = expected_unit(name)
    if want is not None and unit != want:
        fail('{}: its name needs "{}": {!r}, found {!r}'.format(
            where, build_templates.UNIT, want, unit))
    elif unit is None and field.get('type') == 'number':
        fail('{} is a number without "{}"'.format(where, build_templates.UNIT))


def check_lint():
    for path in profiles_and_definitions():
        doc = paths.load_json(path)
        for where, node in walk(doc):
            if not isinstance(node, dict):
                continue
            for key in node:
                if key in FORBIDDEN and _schema_keys(where + (key,)):
                    fail('{}: condition keyword "{}" at {}'.format(rel(path), key, '/'.join(map(str, where))))
            if '$ref' in node and len(node) > 1:
                fail('{}: keywords beside $ref at {}'.format(rel(path), '/'.join(map(str, where))))
            if 'contains' in node and _schema_keys(where + ('contains',)):
                inner = node['contains']
                name = (inner.get('properties') or {}).get('name') or {}
                if set(inner) != {'type', 'required', 'properties'} or set(name) != {'const'}:
                    fail('{}: contains used for something other than a required resource at {}'.format(
                        rel(path), '/'.join(map(str, where))))
    for path in table_schemas():
        doc = paths.load_json(path)
        for field in doc.get('fields', []):
            _lint_unit(path, field)
            if 'exclusiveMinimum' in field.get('constraints', {}):
                fail('{}: field {} uses native exclusiveMinimum; use "rewi:exclusiveMinimum"'.format(
                    rel(path), field['name']))
        for fk in doc.get('foreignKeys', []):
            if 'resource' not in fk.get('reference', {}):
                fail('{}: self-referencing foreign key must say "resource": ""'.format(rel(path)))
    for comp in paths.profiles():
        # frictionless fails a foreign key to a resource the package does not
        # contain, even when every cell is blank: so a required table must not
        # point at an optional one, and every target must be in the manifest.
        required = {res['name']: res['required'] for res in comp.resources}
        for res in comp.resources:
            schema_path = comp.resource_schema_path(res)
            if not schema_path:
                continue
            for fk in paths.load_json(schema_path).get('foreignKeys', []):
                target = fk.get('reference', {}).get('resource') or res['name']
                if target not in required:
                    fail('{}: {} has a foreign key to {}, which the profile does not list'.format(
                        comp.id, res['name'], target))
                elif res['required'] and not required[target]:
                    fail('{}: required table {} has a foreign key to optional table {}; '
                         'put the link in an optional table'.format(comp.id, res['name'], target))
        bundle = paths.load_json(comp.bundle_path)
        for key, source in build_profiles.bundle_sources(comp):
            if bundle.get('definitions', {}).get(key) != paths.load_json(source):
                fail('{}: embedded {} differs from {}'.format(rel(comp.bundle_path), key, rel(source)))


# -- 4 ------------------------------------------------------------------------

def check_urls():
    def resolvable(url, where):
        if paths.repo_path_for(url) is None:
            fail('{}: {} does not resolve to a file in this repository'.format(where, url))
            return
        fragment = url.split('#', 1)[1] if '#' in url else ''
        if fragment:
            target = paths.load_json(paths.repo_path_for(url))
            for part in fragment.strip('/').split('/'):
                if not isinstance(target, dict) or part not in target:
                    fail('{}: {} points at nothing'.format(where, url))
                    return
                target = target[part]

    for path in profiles_and_definitions():
        for where, node in walk(paths.load_json(path)):
            if isinstance(node, dict) and isinstance(node.get('$ref'), str) \
                    and node['$ref'].startswith('http'):
                resolvable(node['$ref'], rel(path))
            if where[-2:] == ('schema', 'const') and isinstance(node, str):
                resolvable(node, rel(path))
    for directory in packages('valid') + packages('invalid'):
        doc = paths.load_json(os.path.join(directory, 'datapackage.json'))
        for res in doc.get('resources', []):
            if isinstance(res.get('schema'), str):
                resolvable(res['schema'], rel(directory))


# -- 5 ------------------------------------------------------------------------

VOCAB_COLUMNS = ['value', 'label', 'definition', 'status', 'addedInVersion', 'replacedBy', 'uri']
SPECIAL_VOCABS = {# Which taxa each taxa-groups or special-interest-taxa tag covers
                  # (docs/tags.md).
                  'taxa-tag-members': ['tag', 'relation', 'taxonRank', 'scientificName',
                                       'comments'],
                  # Taxa whose exact locations must not be published; a
                  # portal coarsens study areas that name one.
                  'sensitive-taxa': ['scientificName', 'taxonRank', 'reason', 'status',
                                     'addedInVersion'],
                  # Units fixed by a field name or name suffix (step 3 lint).
                  'unit-suffixes': ['kind', 'match', 'unit', 'ucum', 'definition', 'status',
                                    'addedInVersion']}


def _vocab_rows(name):
    with open(os.path.join(paths.VOCABULARIES, name + '.csv'), encoding='utf-8',
              newline='') as fh:
        return list(csv.DictReader(fh))


def _check_tag_vocabularies():
    """The tag vocabularies of docs/tags.md agree with each other."""
    groups = {r['value']: r['broader'] for r in _vocab_rows('taxa-groups')}
    for value, broader in groups.items():
        if broader and broader not in groups:
            fail('taxa-groups: {} has broader {!r}, not a taxa group'.format(value, broader))
        seen, node = set(), value
        while node and node not in seen:
            seen.add(node)
            node = groups.get(node)
        if node:
            fail('taxa-groups: {} is in a broader cycle'.format(value))
    special = {r['value'] for r in _vocab_rows('special-interest-taxa')}
    if set(groups) & special:
        fail('taxa-groups and special-interest-taxa share values {}'.format(
            sorted(set(groups) & special)))
    tags = set(groups) | special
    ranks = {r['value'] for r in _vocab_rows('taxon-ranks')} | {'tag'}
    covered = set()
    for row in _vocab_rows('taxa-tag-members'):
        where = 'taxa-tag-members: {} {} {}'.format(row['tag'], row['relation'],
                                                     row['scientificName'])
        if row['tag'] not in tags:
            fail('{}: {!r} is not a taxa-groups or special-interest-taxa value'.format(
                where, row['tag']))
        if row['relation'] not in ('include', 'exclude'):
            fail('{}: relation must be include or exclude'.format(where))
        if row['taxonRank'] not in ranks:
            fail('{}: taxonRank {!r} is not a taxon rank or "tag"'.format(where, row['taxonRank']))
        if row['taxonRank'] == 'tag' and row['scientificName'] not in tags:
            fail('{}: names no tag'.format(where))
        if row['relation'] == 'include':
            covered.add(row['tag'])
    for tag in sorted(tags - covered):
        if tag not in ('soilsAndBiocrust', 'microclimates'):   # tagged by hand only
            fail('taxa-tag-members: {} has no include row'.format(tag))
    regions = {r['value'] for r in _vocab_rows('fws-regions')}
    continents = {r['value'] for r in _vocab_rows('continents')}
    for row in _vocab_rows('us-states'):
        if row['fwsRegion'] not in regions:
            fail('us-states: {} fwsRegion {!r} unknown'.format(row['value'], row['fwsRegion']))
        if row['continent'] not in continents:
            fail('us-states: {} continent {!r} unknown'.format(row['value'], row['continent']))
    site_types = {r['value'] for r in _vocab_rows('site-types')}
    for row in _vocab_rows('technology-types'):
        if row['fromSiteType'] and row['fromSiteType'] not in site_types:
            fail('technology-types: {} fromSiteType {!r} unknown'.format(
                row['value'], row['fromSiteType']))


def check_vocabularies():
    for path in sorted(glob.glob(os.path.join(paths.ROOT, '*', '**', 'vocabularies', '*.csv'), recursive=True)):
        name = os.path.splitext(os.path.basename(path))[0]
        with open(path, encoding='utf-8', newline='') as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
            header = reader.fieldnames or []
        want = SPECIAL_VOCABS.get(name, VOCAB_COLUMNS)
        if header[:len(want)] != want:
            fail('{}: columns {} must start with {}'.format(rel(path), header, want))
            continue
        if name in SPECIAL_VOCABS:
            continue
        values = [row['value'] for row in rows]
        dupes = sorted({v for v in values if values.count(v) > 1})
        if dupes:
            fail('{}: duplicate values {}'.format(rel(path), dupes))
        for row in rows:
            if row['status'] not in ('active', 'deprecated'):
                fail('{}: {} has status {!r}'.format(rel(path), row['value'], row['status']))
    _check_tag_vocabularies()
    released = os.path.join(paths.ROOT, 'released.yaml')
    if os.path.isfile(released):  # written by the release workflow (TODO(release-hosting))
        with open(released, encoding='utf-8') as fh:
            for entry in yaml.safe_load(fh) or []:
                for vocab, values in (entry.get('vocabularies') or {}).items():
                    path = os.path.join(paths.ROOT, vocab)
                    with open(path, encoding='utf-8', newline='') as vfh:
                        now = {row['value'] for row in csv.DictReader(vfh)}
                    for value in set(values) - now:
                        fail('{}: value {!r} from release {} is gone'.format(vocab, value, entry.get('tag')))


# -- 6, 7 and the bundle equivalence ------------------------------------------

def frictionless_errors(directory):
    """frictionless validation of a package with the REWI checks, resource
    by resource (frictionless 5.18 Package.validate drops its checklist).
    Returns a list of (type, resource, field, note, message)."""
    from frictionless import Checklist, FrictionlessException, Package, system
    out = []
    with system.use_context(http_session=paths.offline_session(), trusted=True):
        try:
            package = Package(os.path.join(directory, 'datapackage.json'))
            package.to_descriptor(validate=True)
        except FrictionlessException as exc:
            return [(e.type, None, None, getattr(e, 'note', ''), e.message) for e in exc.to_errors()]
        for resource in package.resources:
            report = resource.validate(checklist=Checklist(checks=rewi_checks.rewi_checks()))
            for task in report.tasks:
                for err in task.errors:
                    out.append((err.type, resource.name, getattr(err, 'field_name', None),
                                getattr(err, 'note', ''), err.message))
            for err in report.errors:
                out.append((err.type, resource.name, None, getattr(err, 'note', ''), err.message))
    return out


def profile_errors(document, profile_path, registry):
    """(path, validator, message) for every profile violation."""
    validator = jsonschema.Draft7Validator(
        paths.load_json(profile_path), registry=registry,
        format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER)
    out = set()
    for err in validator.iter_errors(document):
        out.add(('/'.join(map(str, err.absolute_path)), err.validator, err.message))
    return out


def _dp2_only_registry():
    """Serves only the Data Package v2 profile; every REWI URL is refused,
    which proves the bundle needs none of them."""
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT7

    def retrieve(uri):
        if not uri.startswith(paths.DP2_BASE):
            raise paths.OfflineError('bundle must not need ' + uri)
        return Resource.from_contents(paths.load_json(paths.repo_path_for(uri)),
                                      default_specification=DRAFT7)
    return Registry(retrieve=retrieve)


def profile_for(document):
    url = document.get('$schema') or document.get('profile')
    path = paths.repo_path_for(url) if isinstance(url, str) else None
    return path


def check_packages():
    for comp, directory in owned_packages('valid') + owned_packages('invalid'):
        doc = paths.load_json(os.path.join(directory, 'datapackage.json'))
        canonical = profile_errors(doc, comp.profile_path, paths.offline_registry())
        bundled = profile_errors(doc, comp.bundle_path, _dp2_only_registry())
        if canonical != bundled:
            fail('{}: canonical and bundled profiles disagree: {}'.format(
                rel(directory), sorted(canonical ^ bundled)[:3]))

    for comp, directory in owned_packages('valid'):
        doc = paths.load_json(os.path.join(directory, 'datapackage.json'))
        if profile_for(doc) != comp.profile_path:
            fail('{}: $schema must be the {} profile URL'.format(rel(directory), comp.id))
        for path, validator, message in sorted(profile_errors(doc, comp.profile_path, paths.offline_registry())):
            fail('{}: profile: {} ({})'.format(rel(directory), message[:200], path or 'package'))
        for kind, resource, field, note, message in frictionless_errors(directory):
            fail('{}: {} {}'.format(rel(directory), kind, message[:200]))

    for comp, directory in owned_packages('invalid'):
        expected_path = os.path.join(directory, 'expected.yaml')
        if not os.path.isfile(expected_path):
            fail('{}: no expected.yaml'.format(rel(directory)))
            continue
        with open(expected_path, encoding='utf-8') as fh:
            expected = yaml.safe_load(fh)
        doc = paths.load_json(os.path.join(directory, 'datapackage.json'))
        if expected['error'] == 'profile-error':
            found = [(p, v, m) for p, v, m in profile_errors(doc, comp.profile_path, paths.offline_registry())
                     if p == expected['path'] and v == expected['validator']]
        else:
            found = [e for e in frictionless_errors(directory)
                     if e[0] == expected['error']
                     and e[1] == expected.get('resource', e[1])
                     and (expected.get('field') is None or expected['field'] in (e[2], ) or expected['field'] in e[4])
                     and expected.get('note', '') in (e[3] or '') + e[4]]
        if not found:
            fail('{}: expected {} was not reported'.format(rel(directory), expected))


# -- 8, 9 ---------------------------------------------------------------------

EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})')
FICTIONAL_PLANT_CODES = {'999999'}


def check_privacy():
    for directory in packages('valid') + packages('invalid'):
        for path in glob.glob(os.path.join(directory, '*')):
            with open(path, encoding='utf-8') as fh:
                text = fh.read()
            for match in EMAIL.finditer(text):
                if match.group(1).lower() != 'example.org':
                    fail('{}: email outside example.org: {}'.format(rel(path), match.group(0)))
            if os.path.basename(path) == 'site_facilities.csv':
                with open(path, encoding='utf-8', newline='') as fh:
                    for row in csv.DictReader(fh):
                        code = (row.get('eiaPlantCode') or '').strip()
                        if code and code not in FICTIONAL_PLANT_CODES:
                            fail('{}: eiaPlantCode {} (use the fictional 999999)'.format(rel(path), code))


def check_released():
    released = os.path.join(paths.ROOT, 'released.yaml')
    if not os.path.isfile(released):
        return  # no release yet: nothing can have changed
    with open(released, encoding='utf-8') as fh:
        for entry in yaml.safe_load(fh) or []:
            for file_path, digest in (entry.get('sha256') or {}).items():
                import hashlib
                path = os.path.join(paths.ROOT, file_path)
                with open(path, 'rb') as dfh:
                    if hashlib.sha256(dfh.read()).hexdigest() != digest:
                        fail('{}: changed since release {}'.format(file_path, entry.get('tag')))


# -- 10 -----------------------------------------------------------------------

def _rows(directory):
    """{resource: [row dicts]} as frictionless reads them (typed values)."""
    from frictionless import Package, system
    with system.use_context(http_session=paths.offline_session(), trusted=True):
        package = Package(os.path.join(directory, 'datapackage.json'))
        return {r.name: [row.to_dict() for row in r.read_rows()] for r in package.resources}


def _trimmed_number(text):
    """``-115.0040`` -> ``-115.004``; other text unchanged."""
    if re.fullmatch(r'-?[0-9]+[.][0-9]+', text):
        return text.rstrip('0').rstrip('.')
    return text


def _csv_differences(example, out):
    """Cells whose CSV text differs from the example's, beyond trailing
    zeros after a decimal point (``1.0`` for ``1`` is a difference)."""
    diffs = []
    for name in sorted(os.listdir(example)):
        if not name.endswith('.csv'):
            continue
        want = list(csv.reader(open(os.path.join(example, name), encoding='utf-8', newline='')))
        path = os.path.join(out, name)
        have = list(csv.reader(open(path, encoding='utf-8', newline=''))) if os.path.isfile(path) else []
        if len(want) != len(have):
            diffs.append('{}: {} rows, expected {}'.format(name, len(have), len(want)))
            continue
        for r, (w_row, h_row) in enumerate(zip(want, have), 1):
            for w, h in zip(w_row, h_row):
                if h != w and h != _trimmed_number(w):
                    diffs.append('{} row {}: {!r}, expected {!r}'.format(name, r, h, w))
            if len(w_row) != len(h_row):
                diffs.append('{} row {}: {} columns, expected {}'.format(name, r, len(h_row), len(w_row)))
    return diffs


def _excel_edits(source, target, tables):
    """Copy of workbook ``source`` with the values Excel typically leaves
    behind: real dates, booleans, padded text."""
    import datetime
    from openpyxl import load_workbook
    wb = load_workbook(source)
    for ws in wb.worksheets:
        if ws.title not in tables:
            continue
        header = [c.value for c in ws[1]]
        for row in ws.iter_rows(min_row=2):
            for name, cell in zip(header, row):
                value = cell.value
                if value in ('true', 'false'):
                    cell.value = value == 'true'
                elif isinstance(value, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
                    cell.value = datetime.datetime.strptime(value, '%Y-%m-%d')
                elif isinstance(value, str) and value:
                    cell.value = '  {} '.format(value)
    wb.save(target)


def _cell_cases():
    """xlsx_to_package.text on the values openpyxl hands back from Excel."""
    import datetime
    cases = [(None, 'string', ''), ('  TECH-01 ', 'string', 'TECH-01'), ('06071', 'string', '06071'),
             (2.0, 'integer', '2'), (14.0, 'number', '14'), (0.1, 'number', '0.1'),
             (1e-05, 'number', '0.00001'), (35.0021, 'number', '35.0021'), (True, 'boolean', 'true'),
             (' FALSE', 'boolean', 'false'), (datetime.datetime(2023, 3, 2), 'date', '2023-03-02'),
             (datetime.date(2023, 3, 2), 'date', '2023-03-02'),
             (datetime.time(7, 30), 'string', '07:30:00'),
             (datetime.datetime(2023, 3, 2, 7, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=-8))),
              'datetime', '2023-03-02T07:30:00-08:00')]
    for value, kind, want in cases:
        have = xlsx_to_package.text(value, {'type': kind}, 'case', [])
        if have != want:
            fail('xlsx_to_package.text({!r}, {}) is {!r}, expected {!r}'.format(value, kind, have, want))
    warnings = []
    xlsx_to_package.text(6071, {'type': 'string'}, 'case', warnings)
    if not warnings:
        fail('xlsx_to_package.text: a number in a text column must warn')
    try:
        xlsx_to_package.text(datetime.datetime(2023, 3, 2, 7, 30), {'type': 'datetime'}, 'case', [])
        fail('xlsx_to_package.text: a date-time without offset must fail')
    except xlsx_to_package.ConversionError:
        pass


def check_workbooks():
    _cell_cases()
    for directory in build_templates.profile_dirs():
        profile = build_templates.Profile(directory)
        tmp = tempfile.mkdtemp(prefix='rewi-xlsx-')
        try:
            blank = os.path.join(tmp, 'blank')
            try:
                xlsx_to_package.convert(build_templates.template_path(profile), blank)
            except xlsx_to_package.ConversionError as exc:
                fail('{}: {}'.format(rel(build_templates.template_path(profile)), exc))
            else:
                for table in profile.tables:
                    if not table.required:
                        continue
                    with open(os.path.join(blank, table.path), encoding='utf-8') as fh:
                        if next(csv.reader(fh)) != [f['name'] for f in table.fields]:
                            fail('{}: blank {} header differs from its schema'.format(
                                rel(directory), table.name))
            for example in profile.examples:
                workbook = build_templates.example_path(profile, example)
                edited = os.path.join(tmp, 'edited.xlsx')
                _excel_edits(workbook, edited, {t.name for t in profile.tables})
                want = _rows(example)
                for label, source in (('as built', workbook), ('after Excel edits', edited)):
                    out = os.path.join(tmp, label.replace(' ', '-'))
                    try:
                        xlsx_to_package.convert(source, out,
                                                os.path.join(example, 'datapackage.json'))
                    except xlsx_to_package.ConversionError as exc:
                        fail('{} ({}): {}'.format(rel(workbook), label, exc))
                        continue
                    doc = paths.load_json(os.path.join(out, 'datapackage.json'))
                    for path, validator, message in sorted(profile_errors(
                            doc, profile_for(doc) or profile.component.profile_path, paths.offline_registry())):
                        fail('{} ({}): profile: {}'.format(rel(workbook), label, message[:200]))
                    for kind, resource, field, note, message in frictionless_errors(out):
                        fail('{} ({}): {} {}'.format(rel(workbook), label, kind, message[:200]))
                    for diff in _csv_differences(example, out)[:5]:
                        fail('{} ({}): {}'.format(rel(workbook), label, diff))
                    if _rows(out) != want:
                        fail('{} ({}): rows differ from {}'.format(rel(workbook), label, rel(example)))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# -- 11 -----------------------------------------------------------------------

RULE_KEYS = ('id', 'title', 'layer', 'severity', 'applies_to', 'description', 'message',
             'source', 'status')
RULE_LAYERS = {'row', 'dataset', 'package', 'portal'}
RULE_SEVERITIES = {'error', 'warning', 'behavior'}
RULE_STATUSES = {'active', 'removed'}
#: applies_to targets that are parts of the descriptor, not tables.
#: Every active rule names its check; the rules engine (or scripts/checks.py)
#: implements the check under that name.
CHECK_NAME = re.compile(r'^rewi-[a-z0-9]+(-[a-z0-9]+)*$')
PACKAGE_TARGETS = {'package', 'contributors', 'project', '$schema', 'profile',
                   'rewi:generalize', 'rewi:sensitive'}


def load_rules(path):
    with open(path, encoding='utf-8') as fh:
        return yaml.safe_load(fh) or []


def rules_for(comp):
    """{rule id: rule} of core plus one profile (what applies to its packages)."""
    out = {}
    for path in paths.core().rules_files() + comp.rules_files():
        for rule in load_rules(path):
            out[rule.get('id')] = rule
    return out


def check_rules():
    """Rules files are the rules engine's input: required keys and allowed
    values; ids unique across core and each profile; applies_to names a
    resource (of its own profile, or of any profile for core rules) or a
    package-level target; every active rule names its check (``check``, unique,
    ``rewi-…``), and every check in checks.py is named by a rule; each invalid test's ``rule`` is an active rule."""
    all_resources = {res['name'] for comp in paths.profiles() for res in comp.resources}
    check_types = {cls.type for cls in (rewi_checks.unique_keys, rewi_checks.exclusive_minimum)}
    checked = set()
    check_names = {}
    for comp in paths.components():
        own = ({res['name'] for res in comp.resources} if comp.kind == 'profile' else all_resources)
        for path in comp.rules_files():
            for rule in load_rules(path):
                where = '{}: rule {}'.format(rel(path), rule.get('id'))
                missing = [k for k in RULE_KEYS if k not in rule]
                if missing:
                    fail('{} lacks {}'.format(where, missing))
                    continue
                if rule['layer'] not in RULE_LAYERS:
                    fail('{}: layer {!r}'.format(where, rule['layer']))
                if rule['severity'] not in RULE_SEVERITIES:
                    fail('{}: severity {!r}'.format(where, rule['severity']))
                if rule['status'] not in RULE_STATUSES:
                    fail('{}: status {!r}'.format(where, rule['status']))
                for target in rule['applies_to']:
                    if target != '*' and target not in own and target not in PACKAGE_TARGETS:
                        fail('{}: applies_to {!r} is no resource of {}'.format(where, target, comp.id))
                if 'explanation' in rule and not isinstance(rule['explanation'], str):
                    fail('{}: explanation must be text'.format(where))
                name = rule.get('check')
                if rule['status'] == 'active' and not name:
                    fail('{}: an active rule needs a check name ("check:")'.format(where))
                if name is not None:
                    if not isinstance(name, str) or not CHECK_NAME.match(name):
                        fail('{}: check {!r} must match {}'.format(where, name, CHECK_NAME.pattern))
                    elif name in check_names:
                        fail('{}: check {} is also the check of rule {}'.format(where, name, check_names[name]))
                    else:
                        check_names[name] = rule['id']
                    checked.add(name)
    for name in sorted(check_types - checked):
        fail('scripts/checks.py: check {} has no rule naming it'.format(name))
    for comp in paths.profiles():
        ids = []
        for path in paths.core().rules_files() + comp.rules_files():
            ids += [rule.get('id') for rule in load_rules(path)]
        for dup in sorted({i for i in ids if ids.count(i) > 1}):
            fail('{}: rule id {} appears more than once (core plus profile)'.format(comp.id, dup))
        rules = rules_for(comp)
        for directory in comp.package_dirs('invalid'):
            expected_path = os.path.join(directory, 'expected.yaml')
            if not os.path.isfile(expected_path):
                continue
            with open(expected_path, encoding='utf-8') as fh:
                rid = (yaml.safe_load(fh) or {}).get('rule')
            if rid is not None and rules.get(rid, {}).get('status') != 'active':
                fail('{}: expected.yaml names rule {}, which is not an active rule of {}'.format(
                    rel(directory), rid, comp.id))


# -- 12 -----------------------------------------------------------------------

IMPORTER_TESTS = os.path.join(paths.ROOT, 'scripts', 'importers', 'tests')


def check_importers():
    """Each case in scripts/importers/tests/camtrap-dp/ is converted with its
    sites.csv; the result passes the REWI Camera Trap profile and frictionless,
    and its row counts and report entries are those in expected.yaml. Sources
    follow the step 8 privacy rule."""
    import tempfile
    sys.path.insert(0, os.path.join(paths.ROOT, 'scripts'))
    from importers import camtrap_dp
    comp = next(c for c in paths.profiles() if c.id == 'rewi-camera-trap')
    cases = sorted(glob.glob(os.path.join(IMPORTER_TESTS, 'camtrap-dp', '*', 'expected.yaml')))
    if not cases:
        fail('no importer tests in {}'.format(rel(IMPORTER_TESTS)))
    for expected_path in cases:
        case = os.path.dirname(expected_path)
        with open(expected_path, encoding='utf-8') as fh:
            expected = yaml.safe_load(fh)
        for root, _dirs, names in os.walk(os.path.join(case, 'source')):
            for name in names:
                with open(os.path.join(root, name), encoding='utf-8') as fh:
                    for domain in EMAIL.findall(fh.read()):
                        if domain != 'example.org':
                            fail('{}: email at {}'.format(rel(os.path.join(root, name)), domain))
        with tempfile.TemporaryDirectory() as out:
            try:
                report = camtrap_dp.convert(os.path.join(case, 'source'), out,
                                            camtrap_dp.read_csv(os.path.join(case, 'sites.csv')))
            except camtrap_dp.ConversionError as err:
                fail('{}: {}'.format(rel(case), err))
                continue
            doc = paths.load_json(os.path.join(out, 'datapackage.json'))
            for path, validator, message in sorted(profile_errors(doc, comp.profile_path,
                                                                  paths.offline_registry())):
                fail('{}: output: profile: {} ({})'.format(rel(case), message[:200],
                                                         path or 'package'))
            for kind, resource, field, note, message in frictionless_errors(out):
                fail('{}: output: {} {}'.format(rel(case), kind, message[:200]))
        if report['target']['counts'] != expected.get('counts', {}):
            fail('{}: counts {} != expected {}'.format(rel(case), report['target']['counts'],
                                                      expected.get('counts')))
        for kind in ('guessed', 'derived', 'changed'):
            have = {(e['table'], e['field'], str(e['row'])) for e in report[kind]}
            for entry in expected.get(kind, []):
                if tuple(str(x) for x in entry) not in have:
                    fail('{}: report has no {} entry {}'.format(rel(case), kind, entry))
        have = {(e['table'], e['field']) for e in report['dropped']}
        for entry in expected.get('dropped', []):
            if tuple(entry) not in have:
                fail('{}: report has no dropped entry {}'.format(rel(case), entry))


def main():
    socket.socket.connect = _refuse_network
    steps = [('1 parse and meta-validate', check_parse_and_meta),
             ('2 generated files current', check_generated),
             ('3 lint', check_lint),
             ('4 URLs resolve', check_urls),
             ('5 vocabularies', check_vocabularies),
             ('6/7 packages', check_packages),
             ('8 privacy', check_privacy),
             ('9 released files', check_released),
             ('10 workbook round trip', check_workbooks),
             ('11 rules files', check_rules),
             ('12 importers', check_importers)]
    for title, step in steps:
        before = len(FAILURES)
        step()
        print('{:<28} {}'.format(title, 'ok' if len(FAILURES) == before else 'FAILED'))
    if FAILURES:
        print('{} failure(s)'.format(len(FAILURES)))
        return 1
    print('all checks passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
