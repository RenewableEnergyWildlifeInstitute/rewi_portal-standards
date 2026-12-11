"""Write code lists from the vocabulary CSVs into the schemas, in place.

A field or definition with ``"rewi:vocabulary": "<name>"`` gets
``constraints.enum`` (table schemas) or ``enum`` (definitions) listing every
value of ``<name>.csv``, active and deprecated, in file order. A table-schema
field that also has ``"rewi:separator": ";"`` holds one or more values joined
by that separator, so it gets an equivalent ``constraints.pattern`` instead of
an enum. A vocabulary
with no values gets no ``enum`` at all, because an empty enum would reject
every value (docs/open-items.md lists those TODOs).

Every vocabulary lives in ``core/vocabularies/``, shared by all profiles.
"""
import csv
import glob
import os
import re
import sys

import paths

VOCAB = 'rewi:vocabulary'
SEPARATOR = 'rewi:separator'


def list_pattern(values, separator):
    """Regex for one or more ``values`` joined by ``separator``, no spaces."""
    one = '(' + '|'.join(re.escape(v) for v in values) + ')'
    return '^{0}({1}{0})*$'.format(one, re.escape(separator))


def vocabulary(name, dirs):
    for directory in dirs:
        path = os.path.join(directory, name + '.csv')
        if os.path.isfile(path):
            with open(path, encoding='utf-8', newline='') as fh:
                return [row['value'] for row in csv.DictReader(fh)]
    raise SystemExit('unknown vocabulary {!r} (looked in {})'.format(name, dirs))


def _definitions(node, dirs):
    if isinstance(node, dict):
        if VOCAB in node:
            values = vocabulary(node[VOCAB], dirs)
            node.pop('enum', None)
            if values:
                node['enum'] = values
        for value in node.values():
            _definitions(value, dirs)
    elif isinstance(node, list):
        for value in node:
            _definitions(value, dirs)


def _table_schema(schema, dirs):
    for field in schema.get('fields', []):
        if VOCAB not in field:
            continue
        values = vocabulary(field[VOCAB], dirs)
        constraints = field.get('constraints', {})
        constraints.pop('enum', None)
        separator = field.get(SEPARATOR)
        if separator:
            constraints.pop('pattern', None)
            if values:
                constraints['pattern'] = list_pattern(values, separator)
        elif values:
            constraints['enum'] = values
        if constraints:
            field['constraints'] = constraints
        else:
            field.pop('constraints', None)


def targets():
    core_dirs = plot_dirs = [os.path.join(paths.CORE, 'vocabularies')]
    out = [(paths.CORE_DEFINITIONS, _definitions, core_dirs),
           (paths.PLOT_DEFINITIONS, _definitions, plot_dirs)]
    for path in sorted(glob.glob(os.path.join(paths.CORE, 'table-schemas', '*.json'))):
        out.append((path, _table_schema, core_dirs))
    for path in sorted(glob.glob(os.path.join(paths.PLOT, 'table-schemas', '*.json'))):
        out.append((path, _table_schema, plot_dirs))
    return out


def build():
    """Return {path: new document} without writing."""
    result = {}
    for path, apply, dirs in targets():
        doc = paths.load_json(path)
        apply(doc, dirs)
        result[path] = doc
    return result


if __name__ == '__main__':
    for path, doc in build().items():
        paths.dump_json(path, doc)
    print('enums written', file=sys.stderr)
