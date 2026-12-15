"""Excel data-entry workbooks for every profile, from its sources.

For each profile under ``profiles/`` (a directory with a ``manifest.yaml``)
this writes, under ``<profile>/templates/``:

- ``<profile>-template.xlsx``: a blank workbook, one sheet per table;
- ``<profile>-<example>.xlsx``: the same workbook filled from each package
  in ``<profile>/examples/``, as a worked example.

Everything comes from the profile's bundled profile (resource names, paths
and table schema URLs), its manifest (required tables, order), the table
schemas, ``core/vocabularies/`` and the rules files, so a new profile gets a
workbook without code changes.

Sheets: ``Start here``, one sheet per table (in dependency order),
``Field guide``, ``Vocabularies``, ``Rules`` and a hidden, protected ``Lists``
sheet that holds the dropdown values as named ranges.

The output is reproducible: fixed document dates, fixed zip entry times,
no random ids. ``scripts/build_all.py --check`` still compares workbooks by
the content of their zip entries (``same_workbook``), not by bytes, so a
different zlib cannot make a current workbook look stale.

``scripts/xlsx_to_package.py`` turns a filled workbook back into a package.
"""
import csv
import datetime
import glob
import hashlib
import io
import json
import os
import re
import sys
import textwrap
import zipfile

import yaml
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.packaging.custom import StringProperty
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.writer.excel import ExcelWriter

import paths

VOCABULARIES = paths.VOCABULARIES

#: Fixed document and zip-entry time, so a rebuild gives the same bytes.
FIXED_TIME = datetime.datetime(2024, 1, 1, 0, 0, 0)
LAST_ROW = 1048576  # Excel's last row; validations cover the whole column

START, GUIDE, VOCABS, RULES, LISTS = ('Start here', 'Field guide', 'Vocabularies',
                                      'Rules', 'Lists')
#: Custom document properties xlsx_to_package.py reads.
PROP_PROFILE = 'rewi:profile'
PROP_VERSION = 'rewi:profileVersion'

#: Rules a computer checks today (scripts/checks.py). Every other rule is
#: documentation until the rules engine exists (docs/open-items.md,
#: TODO(rules-engine)); keep this in step with checks.py.
CHECKED_RULES = {'D02', 'R14'}

#: The field property that holds a measured field's unit, in words a field
#: crew reads (e.g. "m", "proportion 0–1"). ``scripts/check.py`` requires it
#: on every number field and on every field whose name ends in a unit suffix.
UNIT = 'rewi:unit'

#: Header notes: wrap width in characters, and the comment box size in pixels.
NOTE_WRAP = 60
NOTE_WIDTH = 420
NOTE_LINE_HEIGHT = 15
#: A vocabulary's values are listed in the note when they fit in this many
#: characters; longer lists point at the Vocabularies sheet only.
NOTE_VALUES_MAX = 110

TYPE_NAMES = {
    'string': 'text',
    'number': 'number',
    'integer': 'whole number',
    'boolean': 'true or false',
    'date': 'date, YYYY-MM-DD',
    'datetime': 'date and time with UTC offset, YYYY-MM-DDThh:mm:ss±hh:mm',
    'time': 'time, hh:mm:ss',
    'year': 'year, YYYY',
}

PATTERN_TEXT = {
    '^[A-Za-z0-9_.-]+$': 'letters, digits, underscore, dot or hyphen only; no spaces',
    '^[A-Za-z0-9_.-]+(;[A-Za-z0-9_.-]+)*$':
        'codes of letters, digits, underscore, dot or hyphen, separated by ; with no spaces',
    '^[A-Z]{2}$': 'two capital letters',
    '^[0-9]{5}$': 'five digits (keep leading zeros)',
    '^[0-9]{1,2}[.][0-9]$': 'one or two digits, a dot, one digit (e.g. 10.2)',
}

# -- style ----------------------------------------------------------------------

REQUIRED_FILL = PatternFill('solid', fgColor='1F4E79')
OPTIONAL_FILL = PatternFill('solid', fgColor='D9E1F2')
REQUIRED_FONT = Font(bold=True, color='FFFFFF')
OPTIONAL_FONT = Font(bold=True, color='000000')
#: Header of a column with a defined vocabulary: the same colours, in italics.
REQUIRED_VOCAB_FONT = Font(bold=True, italic=True, color='FFFFFF')
OPTIONAL_VOCAB_FONT = Font(bold=True, italic=True, color='000000')
KEY_BORDER = Border(bottom=Side(style='thick', color='C00000'))
HEADING_FONT = Font(bold=True, size=14)
SUBHEADING_FONT = Font(bold=True, size=12)
TITLE_FONT = Font(bold=True, size=18)
BOLD = Font(bold=True)
WRAP = Alignment(wrap_text=True, vertical='top')
TEXT_FORMAT = '@'


# -- loading a profile ----------------------------------------------------------

class Table:
    def __init__(self, name, path, schema_url, schema, required):
        self.name = name
        self.path = path
        self.schema_url = schema_url
        self.schema = schema
        self.required = required
        self.fields = schema['fields']

    def field(self, name):
        for field in self.fields:
            if field['name'] == name:
                return field
        return None

    def references(self):
        """[(field names, table, field names)], self-references included."""
        out = []
        for fk in self.schema.get('foreignKeys', []):
            ref = fk['reference']
            fields = fk['fields'] if isinstance(fk['fields'], list) else [fk['fields']]
            target = ref['fields'] if isinstance(ref['fields'], list) else [ref['fields']]
            out.append((fields, ref.get('resource') or self.name, target))
        return out


class Profile:
    """A profile read from its directory (and from in-memory build results)."""

    def __init__(self, directory, docs=None):
        docs = docs or {}

        def load(path):
            return docs[path] if path in docs else paths.load_json(path)

        self.dir = directory
        self.name = os.path.basename(directory)
        comp = paths.component_of(directory)
        self.component = comp
        self.profile = load(comp.bundle_path)
        self.title = self.profile.get('title', self.name)
        self.description = self.profile.get('description', '')
        self.url = self.profile.get('$id', '')
        self.version = comp.version

        entries = {}
        for node in _walk(self.profile):
            props = node.get('properties') if isinstance(node, dict) else None
            if isinstance(props, dict) and 'const' in props.get('name', {}) \
                    and 'const' in props.get('schema', {}) and 'const' in props.get('path', {}):
                entries[props['name']['const']] = (props['path']['const'], props['schema']['const'])
        self.tables = []
        self.other_resources = []
        for res in comp.resources:
            if res['name'] not in entries:
                self.other_resources.append(res)
                continue
            path, url = entries[res['name']]
            schema_path = paths.repo_path_for(url)
            if schema_path is None:
                raise SystemExit('{}: cannot resolve {}'.format(self.name, url))
            self.tables.append(Table(res['name'], path, url, load(schema_path),
                                     bool(res.get('required'))))
        self.tables = _dependency_order(self.tables)
        self.rules = []
        for path in paths.core().rules_files() + paths.component_of(directory).rules_files():
            with open(path, encoding='utf-8') as fh:
                self.rules.extend(r for r in yaml.safe_load(fh) or [] if r.get('status') != 'removed')
        self.examples = sorted(d for d in glob.glob(os.path.join(directory, 'examples', '*'))
                               if os.path.isfile(os.path.join(d, 'datapackage.json')))
        self.samples = self._samples()

    def table(self, name):
        for table in self.tables:
            if table.name == name:
                return table
        return None

    def vocabularies(self):
        """{vocabulary name: [(table, field)]} in first-use order."""
        out = {}
        for table in self.tables:
            for field in table.fields:
                name = field.get('rewi:vocabulary')
                if name:
                    out.setdefault(name, []).append((table.name, field['name']))
        return out

    def _samples(self):
        """First non-empty value of every table.field in the examples and
        valid test packages, for the "Example" in notes."""
        out = {}
        dirs = self.examples + sorted(glob.glob(os.path.join(self.dir, 'tests', 'valid', '*')))
        for directory in dirs:
            for table in self.tables:
                for row in read_csv(os.path.join(directory, table.path)):
                    for key, value in row.items():
                        if value not in (None, '') and (table.name, key) not in out:
                            out[(table.name, key)] = value
        return out

    def fingerprint(self):
        """Short hash of every source the workbook is built from."""
        digest = hashlib.sha256()
        digest.update(json.dumps(self.profile, sort_keys=True).encode())
        for table in self.tables:
            digest.update(json.dumps(table.schema, sort_keys=True).encode())
        for name in sorted(self.vocabularies()):
            with open(vocabulary_path(name), 'rb') as fh:
                digest.update(fh.read())
        digest.update(json.dumps(self.rules, sort_keys=True, default=str).encode())
        return digest.hexdigest()[:12]


def _walk(node):
    yield node
    if isinstance(node, dict):
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _dependency_order(tables):
    """Parents before children; manifest order otherwise."""
    names = [t.name for t in tables]
    deps = {t.name: {res for _, res, _ in t.references() if res != t.name and res in names}
            for t in tables}
    out, done = [], set()
    while len(out) < len(tables):
        for table in tables:
            if table.name not in done and deps[table.name] <= done:
                out.append(table)
                done.add(table.name)
                break
        else:
            raise SystemExit('foreign keys form a cycle: ' + ', '.join(sorted(set(names) - done)))
    return out


def profile_dirs():
    return [comp.dir for comp in paths.profiles()]


def read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh))


def vocabulary_path(name):
    return os.path.join(VOCABULARIES, name + '.csv')


def vocabulary_rows(name):
    """Rows of a value/label/definition vocabulary. Vocabularies with
    other columns (e.g. sensitive-taxa) have no ``value`` and give []."""
    rows = read_csv(vocabulary_path(name))
    return [r for r in rows if 'value' in r]


def range_name(prefix, name):
    return prefix + re.sub(r'[^A-Za-z0-9]', '_', name)


# -- describing a field ---------------------------------------------------------

#: Rule references in help text, e.g. "(rule D39)" or "(rules AC07, AC09)".
#: The template's help describes what to enter; the rules are on the Rules sheet.
RULE_REF = re.compile(r'\s*\((?:see )?rules? [A-Z]+[0-9]+[a-z]?(?:(?:, | and | or )[A-Z]+[0-9]+[a-z]?)*\)')


RULE_IDS = r'rules? [A-Z]+[0-9]+[a-z]?(?:(?:, | and | or )[A-Z]+[0-9]+[a-z]?)*'
RULE_IN_PARENS = re.compile(r'\((?:see )?' + RULE_IDS + r'; |; (?:see )?' + RULE_IDS + r'(?=\))')


def help_text(text):
    """``text`` without references to rule IDs."""
    return RULE_REF.sub('', RULE_IN_PARENS.sub(lambda m: '(' if m.group(0).startswith('(') else '',
                                               text or ''))


def header_font(field):
    vocab = bool(field.get('rewi:vocabulary'))
    if is_required(field):
        return REQUIRED_VOCAB_FONT if vocab else REQUIRED_FONT
    return OPTIONAL_VOCAB_FONT if vocab else OPTIONAL_FONT


def unit(field):
    return field.get(UNIT) or ''


def is_required(field):
    return bool(field.get('constraints', {}).get('required'))


def key_text(table, field):
    name = field['name']
    parts = []
    pk = table.schema.get('primaryKey') or []
    pk = pk if isinstance(pk, list) else [pk]
    if name in pk:
        parts.append('primary key' if len(pk) == 1 else
                     'primary key together with ' + ', '.join(p for p in pk if p != name))
    if field.get('constraints', {}).get('unique') and pk != [name]:
        parts.append('unique')
    for key in table.schema.get('uniqueKeys') or []:
        if name in key and len(key) > 1:
            parts.append('unique together with ' + ', '.join(k for k in key if k != name))
    for fields, res, target in table.references():
        if name in fields:
            parts.append('links to {}.{}'.format(res, target[fields.index(name)]))
    return '; '.join(parts)


def constraint_text(field):
    c = field.get('constraints', {})
    parts = []
    excl = field.get('rewi:exclusiveMinimum')
    if excl is not None:
        parts.append('greater than {}'.format(_num(excl)))
    elif 'minimum' in c:
        parts.append('at least {}'.format(_num(c['minimum'])))
    if 'maximum' in c:
        parts.append('at most {}'.format(_num(c['maximum'])))
    for key, word in (('minLength', 'at least {} characters'), ('maxLength', 'at most {} characters')):
        if key in c:
            parts.append(word.format(c[key]))
    if field.get('rewi:separator') and field.get('rewi:vocabulary'):
        parts.append('one or more values from the list, separated by {} with no spaces'.format(
            field['rewi:separator']))
    elif 'pattern' in c:
        parts.append(PATTERN_TEXT.get(c['pattern'], 'must match the pattern ' + c['pattern']))
    if 'enum' in c and not field.get('rewi:vocabulary'):
        parts.append('one of: ' + ', '.join(map(str, c['enum'])))
    if field.get('rewi:sensitive'):
        parts.append('sensitive: withheld from public outputs')
    if field.get('rewi:generalize'):
        parts.append('coarsened in public outputs')
    return '; '.join(parts)


def _num(value):
    return str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)


def type_text(field):
    return TYPE_NAMES.get(field['type'], field['type'])


def example_for(profile, table, field):
    value = profile.samples.get((table.name, field['name']))
    if value is None and field.get('rewi:vocabulary'):
        active = [r['value'] for r in vocabulary_rows(field['rewi:vocabulary']) if r['status'] == 'active']
        value = active[0] if active else None
    return value or ''


def vocabulary_text(field):
    """The note's lines on a column's vocabulary: which one, and its values."""
    name = field.get('rewi:vocabulary')
    if not name:
        return []
    active = [r['value'] for r in vocabulary_rows(name) if r['status'] == 'active']
    lines = ['Vocabulary: "{}". Use only its values; the Vocabularies sheet gives each '
             'value\'s meaning.'.format(name)]
    listed = ', '.join('"{}"'.format(v) for v in active)
    if not active:
        lines.append('Values: none yet; leave blank or ask for a value')
    elif len(listed) <= NOTE_VALUES_MAX:
        lines.append('Values: {} (dropdown)'.format(listed))
    else:
        lines.append('Values: {} (dropdown; all are on the Vocabularies sheet)'.format(len(active)))
    return lines


def note_text(profile, table, field):
    """The header note: title, description, unit, type, required, allowed
    values, vocabulary, key and links, example."""
    lines = [field['name'] + (' (' + field['title'] + ')' if field.get('title') else '')]
    if field.get('description'):
        lines.append(help_text(field['description']))
    lines.append('')
    if unit(field):
        lines.append('Unit: ' + unit(field))
    lines.append('Type: ' + type_text(field))
    lines.append('Required: fill in on every row' if is_required(field) else
                 'Optional: leave blank if not recorded, unless the description above '
                 'says when it is needed')
    lines.extend(vocabulary_text(field))
    for label, text in (('Allowed', constraint_text(field)),
                        ('Key', key_text(table, field)),
                        ('Example', example_for(profile, table, field))):
        if text:
            lines.append('{}: {}'.format(label, text))
    return '\n'.join(lines)


def note_size(note):
    """(width, height) in pixels of a comment box that shows ``note`` unclipped."""
    lines = sum(max(1, len(textwrap.wrap(line, NOTE_WRAP))) for line in note.split('\n'))
    return NOTE_WIDTH, 24 + NOTE_LINE_HEIGHT * lines


# -- validation -----------------------------------------------------------------

DATE_RULE = ('AND(LEN({c})=10,MID({c},5,1)="-",MID({c},8,1)="-",ISNUMBER(--LEFT({c},4)),'
             '--MID({c},6,2)>=1,--MID({c},6,2)<=12,--RIGHT({c},2)>=1,--RIGHT({c},2)<=31)')
DATETIME_RULE = ('AND(LEN({c})=25,MID({c},5,1)="-",MID({c},8,1)="-",MID({c},11,1)="T",'
                 'MID({c},14,1)=":",MID({c},17,1)=":",OR(MID({c},20,1)="+",MID({c},20,1)="-"),'
                 'MID({c},23,1)=":",--LEFT({c},4)>0,--MID({c},6,2)<=12,--MID({c},9,2)<=31,'
                 '--MID({c},12,2)<=23)')
#: Excel refuses a data validation formula longer than this.
MAX_FORMULA = 255


def _validation(kind, message, style='stop', **kwargs):
    for key in ('formula1', 'formula2'):
        if len(str(kwargs.get(key) or '')) > MAX_FORMULA:
            raise SystemExit('validation formula longer than {}: {}'.format(MAX_FORMULA, kwargs[key]))
    dv = DataValidation(type=kind, allow_blank=True, showErrorMessage=True,
                        errorStyle=style, **kwargs)
    dv.errorTitle = 'Not allowed here'
    dv.error = message[:255]
    return dv


def number_validation(field):
    c = field.get('constraints', {})
    kind = 'whole' if field['type'] == 'integer' else 'decimal'
    excl = field.get('rewi:exclusiveMinimum')
    low = c.get('minimum')
    high = c.get('maximum')
    word = 'a whole number' if kind == 'whole' else 'a number'
    if excl is not None and high is not None:
        # Excel has no "greater than and at most"; the note says "greater than".
        return _validation(kind, 'Enter {} from {} to {}.'.format(word, _num(excl), _num(high)),
                           operator='between', formula1=_num(excl), formula2=_num(high))
    if excl is not None:
        return _validation(kind, 'Enter {} greater than {}.'.format(word, _num(excl)),
                           operator='greaterThan', formula1=_num(excl))
    if low is not None and high is not None:
        return _validation(kind, 'Enter {} from {} to {}.'.format(word, _num(low), _num(high)),
                           operator='between', formula1=_num(low), formula2=_num(high))
    if low is not None:
        return _validation(kind, 'Enter {} of at least {}.'.format(word, _num(low)),
                           operator='greaterThanOrEqual', formula1=_num(low))
    if high is not None:
        return _validation(kind, 'Enter {} of at most {}.'.format(word, _num(high)),
                           operator='lessThanOrEqual', formula1=_num(high))
    return _validation(kind, 'Enter {}.'.format(word), operator='between',
                       formula1='-1000000000000', formula2='1000000000000')


def field_validation(table, field, cell, list_names, key_names):
    """A DataValidation for one column, or None. ``cell`` is the column's
    first data cell (custom formulas are relative to it)."""
    name = field['name']
    vocab = field.get('rewi:vocabulary')
    enum = field.get('constraints', {}).get('enum')
    if vocab and vocab in list_names and field.get('rewi:separator'):
        # Several values are allowed, which a list validation would reject:
        # offer the dropdown, but only inform when the typed text is not one item.
        sep = field['rewi:separator']
        active = [r['value'] for r in vocabulary_rows(vocab) if r['status'] == 'active']
        return _validation('list', 'Choose a value from the list, or type several separated by '
                           '{} with no spaces, e.g. {} (see the Vocabularies sheet).'.format(
                               sep, sep.join(active[:2])),
                           style='information', formula1=list_names[vocab])
    if vocab and vocab in list_names:
        return _validation('list', 'Choose a value from the list (see the Vocabularies sheet).',
                           formula1=list_names[vocab])
    if enum and not vocab and ('enum', table.name, name) in list_names:
        return _validation('list', 'Choose a value from the list.',
                           formula1=list_names[('enum', table.name, name)])
    for fields, res, target in table.references():
        if fields == [name] and (res, target[0]) in key_names:
            return _validation('list', 'This value is not in {}.{} yet. Fill in {} first, or '
                               'check the spelling.'.format(res, target[0], res),
                               style='warning', formula1=key_names[(res, target[0])])
    kind = field['type']
    if kind == 'boolean':
        return _validation('list', 'Enter true or false.', formula1='"true,false"')
    if kind in ('integer', 'number'):
        return number_validation(field)
    if kind == 'date':
        return _validation('custom', 'Enter a date as YYYY-MM-DD, e.g. 2023-03-02.',
                           formula1=DATE_RULE.format(c=cell))
    if kind == 'datetime':
        return _validation('custom', 'Enter local time with its UTC offset, '
                           'e.g. 2023-03-02T07:30:00-08:00 (not Z).',
                           formula1=DATETIME_RULE.format(c=cell))
    return None


# -- cell values ------------------------------------------------------------------

def cell_value(field, text):
    """The value to put in a cell for CSV text ``text``: numbers as numbers,
    everything else as text (the column is formatted as Text)."""
    if text in (None, ''):
        return None
    if field['type'] == 'integer':
        try:
            return int(text)
        except ValueError:
            return text
    if field['type'] == 'number':
        try:
            return int(text) if re.fullmatch(r'-?[0-9]+', text) else float(text)
        except ValueError:
            return text
    return text


def number_format(field):
    if field['type'] == 'integer':
        return '0'
    if field['type'] == 'number':
        return 'General'
    return TEXT_FORMAT


# -- sheets ---------------------------------------------------------------------

def _write_rows(ws, rows, start=1, bold_first=False):
    for offset, row in enumerate(rows):
        for col, value in enumerate(row, 1):
            cell = ws.cell(row=start + offset, column=col, value=value)
            cell.alignment = WRAP
            if bold_first and offset == 0:
                cell.font = BOLD
    return start + len(rows)


def _table_sheet(wb, profile, table, data, list_names, key_names):
    ws = wb.create_sheet(table.name[:31])
    pk = table.schema.get('primaryKey') or []
    pk = pk if isinstance(pk, list) else [pk]
    for col, field in enumerate(table.fields, 1):
        letter = get_column_letter(col)
        cell = ws.cell(row=1, column=col, value=field['name'])
        required = is_required(field)
        cell.fill = REQUIRED_FILL if required else OPTIONAL_FILL
        cell.font = header_font(field)
        if field['name'] in pk:
            cell.border = KEY_BORDER
        note = note_text(profile, table, field)
        comment = Comment(note, 'REWI standards')
        comment.width, comment.height = note_size(note)
        cell.comment = comment
        column = ws.column_dimensions[letter]
        column.number_format = number_format(field)
        values = [field['name'], example_for(profile, table, field)] + \
            [row.get(field['name']) or '' for row in data]
        column.width = min(max(12, max(len(str(v)) for v in values) + 3), 45)
        dv = field_validation(table, field, letter + '2', list_names, key_names)
        if dv is not None:
            dv.add('{0}2:{0}{1}'.format(letter, LAST_ROW))
            ws.add_data_validation(dv)
    for r, row in enumerate(data, 2):
        for col, field in enumerate(table.fields, 1):
            value = cell_value(field, row.get(field['name']))
            if value is not None:
                cell = ws.cell(row=r, column=col, value=value)
                cell.number_format = number_format(field)
    ws.freeze_panes = 'B2'
    return ws


def _lists_sheet(wb, profile):
    """Hidden, protected sheet of dropdown values; returns
    {vocabulary or ('enum', table, field): defined name}."""
    ws = wb.create_sheet(LISTS)
    names = {}
    col = 0
    sources = [(v, v, [r['value'] for r in vocabulary_rows(v) if r['status'] == 'active'])
               for v in profile.vocabularies()]
    for table in profile.tables:
        for field in table.fields:
            enum = field.get('constraints', {}).get('enum')
            if enum and not field.get('rewi:vocabulary'):
                sources.append((('enum', table.name, field['name']),
                                table.name + '.' + field['name'], [str(v) for v in enum]))
    for key, label, values in sources:
        if not values:
            continue  # no values yet (a TODO vocabulary): no dropdown
        col += 1
        letter = get_column_letter(col)
        ws.cell(row=1, column=col, value=label).font = BOLD
        for r, value in enumerate(values, 2):
            ws.cell(row=r, column=col, value=value).number_format = TEXT_FORMAT
        name = range_name('list_', label)
        wb.defined_names[name] = DefinedName(
            name, attr_text="'{}'!${}$2:${}${}".format(LISTS, letter, letter, len(values) + 1))
        names[key] = name
        ws.column_dimensions[letter].width = max(14, len(label) + 2)
    ws.sheet_state = 'hidden'
    ws.protection.sheet = True
    return names


def _key_names(wb, profile):
    """A growing named range over every referenced key column, for
    foreign-key dropdowns: {(table, field): defined name}."""
    out = {}
    for table in profile.tables:
        for fields, res, target in table.references():
            parent = profile.table(res)
            if parent is None or len(fields) != 1:
                continue
            key = (res, target[0])
            if key in out:
                continue
            index = [f['name'] for f in parent.fields].index(target[0]) + 1
            letter = get_column_letter(index)
            name = range_name('key_', res + '_' + target[0])
            wb.defined_names[name] = DefinedName(name, attr_text=(
                "OFFSET('{t}'!${c}$2,0,0,MAX(1,COUNTA('{t}'!${c}:${c})-1),1)".format(
                    t=res[:31], c=letter)))
            out[key] = name
    return out


def _start_sheet(ws, profile, example):
    ws.column_dimensions['A'].width = 26
    for letter in 'BCDE':
        ws.column_dimensions[letter].width = 30
    ws.column_dimensions['F'].width = 50
    r = 1
    ws.cell(row=r, column=1, value=profile.title).font = TITLE_FONT
    r += 1
    if example:
        ws.cell(row=r, column=1, value='Worked example, filled from examples/{}. Fictional data.'.format(
            os.path.basename(example))).font = Font(bold=True, color='C00000')
    else:
        ws.cell(row=r, column=1, value='Blank data-entry template')
    r += 2
    facts = [
        ('Profile', profile.name),
        ('Profile version', profile.version),
        ('REWI core version', paths.core().version),
        ('Profile URL ($schema)', profile.url),
        ('Source fingerprint', profile.fingerprint()),
        ('Generated by', 'scripts/build_templates.py in the REWI portal standards '
                         'repository. Do not edit this workbook\'s layout; it is rebuilt '
                         'from the table schemas.'),
    ]
    for label, value in facts:
        ws.cell(row=r, column=1, value=label).font = BOLD
        ws.cell(row=r, column=2, value=value)
        r += 1
    ws.cell(row=r, column=2, value=(
        'The standards commit cannot be written into a file that is itself committed. '
        'The versions above and the fingerprint identify the source; the commit is in the '
        'repository history (or the portal\'s VENDORED_FROM).')).alignment = WRAP
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    ws.row_dimensions[r].height = 32
    r += 2

    def heading(text):
        nonlocal r
        ws.cell(row=r, column=1, value=text).font = HEADING_FONT
        r += 1

    def para(text, height=None):
        nonlocal r
        cell = ws.cell(row=r, column=1, value=text)
        cell.alignment = WRAP
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
        ws.row_dimensions[r].height = height or 15 * (1 + len(text) // 150)
        r += 1

    heading('What this is')
    para('A data package is one CSV file per table plus a datapackage.json that describes the '
         'study. Each table has its own sheet in this workbook, named exactly as the table. '
         'Fill in the sheets, then export them (below) and validate before you submit.')
    para('Profile: ' + profile.description.split(' Generated by')[0])
    r += 1
    heading('Fill the tables in this order')
    rows = [('Order', 'Sheet (table)', 'Required?', 'Identifier (key)', 'Links to', 'What one row is')]
    for i, table in enumerate(profile.tables, 1):
        pk = table.schema.get('primaryKey') or []
        pk = pk if isinstance(pk, list) else [pk]
        links = '; '.join('{} → {}.{}'.format(', '.join(f), res, ', '.join(t))
                          for f, res, t in table.references())
        rows.append((i, table.name, 'required' if table.required else 'optional',
                     ' + '.join(pk), links, help_text(table.schema.get('description', ''))))
    r = _write_rows(ws, rows, start=r, bold_first=True)
    for res in profile.other_resources:
        para('{} ({}) is not a table and is not in this workbook; see the user guide.'.format(
            res['name'], res['path']))
    r += 1
    heading('How tables link')
    para('Each table has an identifier column (the key, underlined in red in the header). '
         'Other tables refer to a row by copying its identifier exactly, for example every '
         'survey names its samplingLocationID, and every observation names its surveyID and its '
         'scientificName from taxa. Fill a table before the tables that point at it: the '
         'link columns then offer a dropdown of the identifiers already entered. Identifiers '
         'are case-sensitive and must match exactly.', height=60)
    r += 1
    heading('Filling in the sheets')
    for text in [
        'Do not rename, reorder or delete the header row, and do not add rows above it. '
        'Every column must stay, even if you leave it empty.',
        'Hover over a column header to see its description, type, units, allowed values and '
        'an example. The Field guide sheet lists the same for every column.',
        'Some columns have a defined vocabulary: a fixed list of allowed values. Their '
        'headers are in italics, their note names the vocabulary, and they have a dropdown. '
        'Refer to the Vocabularies sheet for every allowed value and what it means. A value '
        'that is not on the list will be rejected.',
        'Leave a cell empty when the value was not recorded. Do not write NA, null, - or 0 '
        'for "missing".',
        'Dates are text as YYYY-MM-DD. Date-times are local time with the UTC offset in '
        'force that day, e.g. 2023-03-02T07:30:00-08:00, never Z. These columns are '
        'formatted as Text; keep them that way.',
        'true/false columns take the words true or false.',
        'Excel checks some things as you type (dropdowns, number ranges, date shapes), but '
        'not values you paste, and not how columns and tables fit together. Validation '
        'after export is the real check.',
        'Optional tables can be left with the header row only.',
    ]:
        para('• ' + text, height=30)
    r += 1
    heading('Export and submit')
    para('Option 1 (recommended): run, with the standards repository\'s Python environment, '
         'python scripts/xlsx_to_package.py THIS-WORKBOOK.xlsx OUTPUT-FOLDER '
         '--descriptor YOUR-datapackage.json. It writes one CSV per table with every column, '
         'dates and numbers written the way the schemas expect, and a datapackage.json. '
         'Without --descriptor it copies the example\'s package metadata, which you must '
         'then replace.', height=60)
    para('Option 2 (Excel only): for each table sheet with data (and each required table), '
         'File → Save As → "CSV UTF-8 (Comma delimited)", named exactly as the sheet plus '
         '.csv (e.g. surveys.csv). Excel saves only the active sheet. Keep every column. '
         'Then add the CSVs to your package with its datapackage.json, or upload them '
         'where your portal asks for them.', height=60)
    # Validating datapackage.json does not work until BASE_URL is served, so
    # describe what works today: table by table against the repository's
    # schemas, or the portal (as docs/data-entry-workbook.md section 9 does).
    def rel(table):
        return os.path.relpath(paths.repo_path_for(table.schema_url),
                               paths.ROOT).replace(os.sep, '/')
    own = [t for t in profile.tables if not rel(t).startswith('core/')]
    core = [t.name for t in profile.tables if rel(t).startswith('core/')]
    sample = profile.table('surveys') if profile.table('surveys') in own else (own or profile.tables)[0]
    para('Then check the package before you submit. Plain "frictionless validate '
         'datapackage.json" does not work yet: the schema addresses in it ('
         + paths.BASE_URL + '…) are identifiers that are not served yet. Until they are, '
         'either upload to the REWI data portal, which checks each file and then the whole '
         'package, or check each table against its schema in the standards repository, '
         'for example: frictionless validate my-package/{} --schema {} --trusted'.format(
             sample.path, rel(sample)), height=60)
    core = ', '.join(core[:-1]) + ' and ' + core[-1] if len(core) > 1 else ''.join(core)
    para(('{} {} their schemas in core/table-schemas/. '.format(
        core, 'have' if ',' in core or ' and ' in core else 'has') if core else '')
         + 'A table-by-table check covers columns, types, required values, codes, patterns '
         'and ranges, but not the links between tables, unique combinations or "greater '
         'than 0"; the portal checks those. The portal rejects a CSV that is missing any '
         'column.', height=45)
    r += 1
    heading('Colour legend')
    legend = ws.cell(row=r, column=1, value='fieldName')
    legend.fill, legend.font = REQUIRED_FILL, REQUIRED_FONT
    ws.cell(row=r, column=2, value='Required column: every row needs a value')
    r += 1
    legend = ws.cell(row=r, column=1, value='fieldName')
    legend.fill, legend.font = OPTIONAL_FILL, OPTIONAL_FONT
    ws.cell(row=r, column=2, value='Optional column (the note says when it is needed)')
    r += 1
    legend = ws.cell(row=r, column=1, value='fieldName')
    legend.fill, legend.font = OPTIONAL_FILL, OPTIONAL_VOCAB_FONT
    ws.cell(row=r, column=2, value='Italics: the column has a defined vocabulary; '
                                   'see the Vocabularies sheet')
    r += 1
    legend = ws.cell(row=r, column=1, value='fieldName')
    legend.fill, legend.font, legend.border = OPTIONAL_FILL, OPTIONAL_FONT, KEY_BORDER
    ws.cell(row=r, column=2, value='Red underline: the table\'s identifier (primary key)')
    r += 2
    heading('Other sheets')
    for sheet, text in ((GUIDE, 'every column of every table'),
                        (VOCABS, 'every allowed value with its meaning'),
                        (RULES, 'the checks run on your data after export, in plain language')):
        ws.cell(row=r, column=1, value=sheet).font = BOLD
        ws.cell(row=r, column=2, value=text)
        r += 1


def _guide_sheet(ws, profile):
    header = ['Table', 'Field', 'Description', 'Unit', 'Type', 'Required',
              'Allowed values / constraints', 'Vocabulary', 'Key', 'Example']
    rows = [header]
    for table in profile.tables:
        for field in table.fields:
            rows.append([table.name, field['name'] + (' (' + field['title'] + ')' if field.get('title') else ''),
                         help_text(field.get('description', '')), unit(field), type_text(field),
                         'required' if is_required(field) else 'optional',
                         constraint_text(field), field.get('rewi:vocabulary', ''),
                         key_text(table, field), example_for(profile, table, field)])
    _write_rows(ws, rows, bold_first=True)
    widths = [22, 26, 60, 18, 22, 10, 40, 24, 32, 26]
    _sheet_tail(ws, widths, len(rows))


def _vocab_sheet(ws, profile):
    rows = [['Vocabulary', 'Value', 'Label', 'Definition', 'Status', 'Replaced by', 'Used in']]
    for name, uses in profile.vocabularies().items():
        used = ', '.join('{}.{}'.format(t, f) for t, f in uses)
        entries = vocabulary_rows(name)
        if not entries:
            rows.append([name, '', '', '(no values yet; leave blank or ask for a value)', '', '', used])
        for row in entries:
            definition = row.get('definition', '')
            if definition.startswith('TODO'):
                definition = '(definition to be added)'
            rows.append([name, row['value'], row.get('label', ''), definition,
                         row.get('status', ''), row.get('replacedBy', ''), used])
    _write_rows(ws, rows, bold_first=True)
    for r in range(2, len(rows) + 1):
        ws.cell(row=r, column=2).number_format = TEXT_FORMAT
    _sheet_tail(ws, [26, 26, 30, 60, 11, 14, 34], len(rows))


#: Names of the core tables. A core rule that names only core tables, none of which
#: a profile uses (e.g. classification_runs in REWI Observational), is left off
#: that profile's Rules sheet.
CORE_TABLES = {f[:-len('-table-schema.json')]
               for f in os.listdir(os.path.join(paths.CORE, 'table-schemas'))
               if f.endswith('-table-schema.json')}


def _rules_sheet(ws, profile):
    rows = [['Rule', 'Title', 'Applies to', 'Severity', 'What it means',
             'Checked by software today?']]
    have = {t.name for t in profile.tables}
    for rule in profile.rules:
        applies = rule.get('applies_to') or []
        if (isinstance(applies, list) and applies and all(a in CORE_TABLES for a in applies)
                and not have.intersection(applies)):
            continue  # a core rule for core tables this profile does not use
        applies = ', '.join(applies) if isinstance(applies, list) else str(applies)
        rows.append([rule['id'], rule.get('title', ''), applies, rule.get('severity', ''),
                     help_text(rule.get('explanation') or rule.get('description', '')),
                     'yes' if rule['id'] in CHECKED_RULES else 'not yet: check by hand'])
    _write_rows(ws, rows, bold_first=True)
    _sheet_tail(ws, [8, 34, 30, 14, 80, 22], len(rows))


def _sheet_tail(ws, widths, nrows):
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = 'A1:{}{}'.format(get_column_letter(len(widths)), nrows)


# -- workbook -------------------------------------------------------------------

def workbook(profile, example=None):
    """An openpyxl Workbook for ``profile``, filled from the package in
    directory ``example`` if given."""
    wb = Workbook()
    start = wb.active
    start.title = START
    data = {t.name: read_csv(os.path.join(example, t.path)) if example else []
            for t in profile.tables}
    key_names = _key_names(wb, profile)
    list_names = _lists_sheet(wb, profile)  # moved to the end below
    for table in profile.tables:
        _table_sheet(wb, profile, table, data[table.name], list_names, key_names)
    _guide_sheet(wb.create_sheet(GUIDE), profile)
    _vocab_sheet(wb.create_sheet(VOCABS), profile)
    _rules_sheet(wb.create_sheet(RULES), profile)
    _start_sheet(start, profile, example)
    lists = wb[LISTS]
    wb.move_sheet(lists, offset=len(wb.sheetnames) - 1 - wb.sheetnames.index(LISTS))
    wb.active = 0
    props = wb.properties
    props.title = profile.title + (' (example)' if example else ' data-entry template')
    props.creator = 'REWI portal standards'
    props.lastModifiedBy = 'REWI portal standards'
    props.created = props.modified = FIXED_TIME
    wb.custom_doc_props.append(StringProperty(name=PROP_PROFILE, value=profile.name))
    wb.custom_doc_props.append(StringProperty(name=PROP_VERSION, value=profile.version))
    return wb


def to_bytes(wb):
    """Serialise reproducibly: openpyxl's save_workbook stamps the current
    time, so write with ExcelWriter, then rewrite the zip with fixed entry
    times."""
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        ExcelWriter(wb, archive).save()
    out = io.BytesIO()
    with zipfile.ZipFile(raw) as src, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            entry = zipfile.ZipInfo(info.filename, date_time=FIXED_TIME.timetuple()[:6])
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            dst.writestr(entry, src.read(info.filename), compresslevel=9)
    return out.getvalue()


def same_workbook(a, b):
    """True if two xlsx files have the same entries with the same content."""
    try:
        with zipfile.ZipFile(io.BytesIO(a)) as za, zipfile.ZipFile(io.BytesIO(b)) as zb:
            if za.namelist() != zb.namelist():
                return False
            return all(za.read(n) == zb.read(n) for n in za.namelist())
    except zipfile.BadZipFile:
        return False


def template_path(profile):
    return os.path.join(profile.dir, 'templates', profile.name + '-template.xlsx')


def example_path(profile, example):
    return os.path.join(profile.dir, 'templates', '{}-{}.xlsx'.format(
        profile.name, os.path.basename(example)))


def build(docs=None):
    """Return {path: xlsx bytes} for every profile. ``docs`` holds in-memory
    build results (table schemas with their enums, profiles)."""
    out = {}
    for directory in profile_dirs():
        profile = Profile(directory, docs)
        out[template_path(profile)] = to_bytes(workbook(profile))
        for example in profile.examples:
            out[example_path(profile, example)] = to_bytes(workbook(profile, example))
    return out


if __name__ == '__main__':
    import build_all
    sys.exit(build_all.main(sys.argv[1:]))
