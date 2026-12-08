"""Turn a filled REWI data-entry workbook into a data package folder.

    python scripts/xlsx_to_package.py WORKBOOK.xlsx OUTPUT_DIR [--descriptor datapackage.json]

Writes one CSV per table (every schema column, in schema order, even when
empty) and a ``datapackage.json``. A table is written when it is required by
the profile or has at least one row. Package metadata (title, contributors,
licences, project, protocol, ...) comes from ``--descriptor``; without it,
the metadata of the profile's first example is copied and a warning says to
replace it. The resources list is always rebuilt from the profile.

Cell values are written the way the table schemas expect:

- empty cells (and cells holding only spaces) are empty; text is trimmed;
- whole numbers are written without a decimal point (``1``, not ``1.0``);
- Excel dates are written ``YYYY-MM-DD``; Excel times ``hh:mm:ss``; a
  date-time column needs text with a UTC offset, because Excel stores none;
- true/false cells are written ``true``/``false``;
- text cells keep leading zeros; a number in a text column is reported, since
  Excel may already have dropped a leading zero.

The workbook names its profile in the custom document property
``rewi:profile`` (set by scripts/build_templates.py); ``--profile`` overrides.
Exit status 1 on errors; nothing is written then. Validate the result with
``frictionless validate OUTPUT_DIR/datapackage.json`` (and the REWI checks).
"""
import argparse
import csv
import datetime
import decimal
import io
import os
import sys

from openpyxl import load_workbook

import build_templates
import paths

ERROR_STRINGS = {'#N/A', '#VALUE!', '#REF!', '#DIV/0!', '#NUM!', '#NAME?', '#NULL!'}


class ConversionError(Exception):
    pass


def text(value, field, where, warnings):
    """CSV text for one cell value."""
    kind = field['type']
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, datetime.datetime):
        if kind == 'date' or (value.time() == datetime.time(0) and kind != 'datetime'):
            return value.date().isoformat()
        if kind == 'datetime':
            if value.tzinfo is None:
                raise ConversionError('{}: Excel stored a date-time without a UTC offset; '
                                      'type it as text, e.g. 2023-03-02T07:30:00-08:00'.format(where))
            stamp = value.strftime('%Y-%m-%dT%H:%M:%S%z')
            return stamp[:-2] + ':' + stamp[-2:]
        return value.isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, datetime.time):
        return value.replace(microsecond=0).isoformat()
    if isinstance(value, datetime.timedelta):
        raise ConversionError('{}: Excel stored a duration; type the value as a number '
                              'or text'.format(where))
    if isinstance(value, (int, float)):
        if kind == 'string':
            warnings.append('{}: stored as a number in Excel; check no leading zeros were '
                            'lost (format the column as Text)'.format(where))
        if isinstance(value, float):
            if value.is_integer() and abs(value) < 1e15:
                return str(int(value))
            out = repr(value)
            return format(decimal.Decimal(out), 'f') if 'e' in out or 'E' in out else out
        return str(value)
    out = str(value).strip()
    if out in ERROR_STRINGS:
        raise ConversionError('{}: the cell holds the Excel error {}'.format(where, out))
    if kind == 'boolean' and out.lower() in ('true', 'false'):
        return out.lower()
    return out


def read_table(ws, table, warnings):
    """[(row number, {field: text})] for the rows with any value."""
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ConversionError('sheet {}: the header row is missing'.format(ws.title))
    header = [str(h).strip() if h is not None else '' for h in rows[0]]
    names = [f['name'] for f in table.fields]
    columns = {}
    for index, name in enumerate(header):
        if not name:
            continue
        if name not in names:
            raise ConversionError('sheet {}: column {!r} is not a field of {}'.format(
                ws.title, name, table.name))
        if name in columns:
            raise ConversionError('sheet {}: column {!r} appears twice'.format(ws.title, name))
        columns[name] = index
    missing = [n for n in names if n not in columns]
    if missing:
        warnings.append('sheet {}: columns {} are missing; written empty'.format(
            ws.title, ', '.join(missing)))
    out = []
    for number, values in enumerate(rows[1:], 2):
        for index, value in enumerate(values):
            headerless = index >= len(header) or not header[index]
            if headerless and value is not None and str(value).strip():
                raise ConversionError('{} row {}: a value in column {} has no header'.format(
                    ws.title, number, index + 1))
        record = {}
        for field in table.fields:
            index = columns.get(field['name'])
            value = values[index] if index is not None and index < len(values) else None
            where = '{} row {}, {}'.format(ws.title, number, field['name'])
            record[field['name']] = text(value, field, where, warnings)
        if any(record.values()):
            out.append((number, record))
    return out


def workbook_profile(wb):
    for prop in wb.custom_doc_props.props:
        if prop.name == build_templates.PROP_PROFILE:
            return prop.value
    return None


def convert(workbook, out_dir, descriptor=None, profile_name=None):
    """Write the package; return a list of warnings. Raises ConversionError."""
    wb = load_workbook(workbook, data_only=True)
    profile_name = profile_name or workbook_profile(wb)
    if not profile_name:
        raise ConversionError('the workbook does not name its profile; pass --profile')
    directory = os.path.join(build_templates.PROFILES, profile_name)
    if not os.path.isfile(os.path.join(directory, 'manifest.yaml')):
        raise ConversionError('unknown profile {!r}'.format(profile_name))
    profile = build_templates.Profile(directory)
    warnings = []
    if descriptor is None:
        if not profile.examples:
            raise ConversionError('no --descriptor and no example to copy metadata from')
        descriptor = os.path.join(profile.examples[0], 'datapackage.json')
        warnings.append('package metadata copied from {}; replace it with your own '
                        '(--descriptor)'.format(os.path.relpath(descriptor, paths.ROOT)))
    package = paths.load_json(descriptor)

    tables = {}
    for table in profile.tables:
        sheet = table.name[:31]
        if sheet not in wb.sheetnames:
            if table.required:
                raise ConversionError('required table {} has no sheet'.format(table.name))
            continue
        rows = read_table(wb[sheet], table, warnings)
        if rows or table.required:
            tables[table.name] = (table, rows)

    files = {}
    for name, (table, rows) in tables.items():
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator='\n')
        writer.writerow([f['name'] for f in table.fields])
        for _, record in rows:
            writer.writerow([record[f['name']] for f in table.fields])
        files[table.path] = buf.getvalue()

    resources = [{'name': t.name, 'path': t.path, 'schema': t.schema_url}
                 for t in profile.tables if t.name in tables]
    table_names = {t.name for t in profile.tables}
    for res in package.get('resources', []):
        if res.get('name') not in table_names:
            if os.path.isfile(os.path.join(out_dir, res.get('path', ''))):
                resources.append(res)
            else:
                warnings.append('resource {} dropped: {} is not in {}'.format(
                    res.get('name'), res.get('path'), out_dir))
    package['resources'] = resources

    os.makedirs(out_dir, exist_ok=True)
    for path, content in files.items():
        with open(os.path.join(out_dir, path), 'w', encoding='utf-8', newline='') as fh:
            fh.write(content)
    paths.dump_json(os.path.join(out_dir, 'datapackage.json'), package)
    return warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('workbook')
    parser.add_argument('out_dir')
    parser.add_argument('--descriptor', help='datapackage.json to take package metadata from')
    parser.add_argument('--profile', help='profile name, if the workbook does not say')
    args = parser.parse_args(argv)
    try:
        warnings = convert(args.workbook, args.out_dir, args.descriptor, args.profile)
    except ConversionError as exc:
        print('error: {}'.format(exc), file=sys.stderr)
        return 1
    for warning in warnings:
        print('warning: ' + warning, file=sys.stderr)
    print('wrote {}'.format(os.path.join(args.out_dir, 'datapackage.json')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
