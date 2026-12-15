#!/usr/bin/env python3
"""Convert a Camtrap DP 1.0.2 package into a REWI Camera Trap 1.0.0 package.

This follows docs/crosswalks/camtrap-dp.md ("REWI Camera Trap fields") in
reverse. Camtrap DP has no sites, no facility details and no classification
runs, so the caller supplies the sites, and the converter derives or guesses
everything else. Every guessed, derived, changed or dropped value is listed in
the conversion report, so data owners can confirm it.

Standard library only, so the portal can vendor this file byte for byte (as
it vendors scripts/checks.py).

Command line::

    python scripts/importers/camtrap_dp.py SOURCE_DIR OUT_DIR \\
        --sites sites.csv [--report report.json] [--vocabularies DIR]
    python scripts/importers/camtrap_dp.py SOURCE_DIR OUT_DIR \\
        --site-id SITE-1 --site-type solarFacility --state CA --ecoregion 10.2 \\
        [--time-zone America/Los_Angeles] [--eia-plant-code N]

``--sites`` is a CSV with one row per Camtrap deployment (column
``deploymentID``) or per Camtrap location (column ``locationID``), and the
columns ``siteID``, ``siteType``, ``stateCode``, ``ecoregionL2``; optional
``countyFIPS``, ``latitude``, ``longitude``, ``timeZone`` (IANA),
``eiaPlantCode``, ``facilityElement`` and ``guessed`` (the names of the
columns of that row the caller guessed, separated by ``;``). The site options
instead put every deployment on one site.

From Python::

    from importers import camtrap_dp
    report = camtrap_dp.convert(source_dir, out_dir, sites=[{...}, ...])

``sites`` is a list of dicts with the CSV's columns. ``vocabularies`` and
``schemas`` (a list of directories) default to this repository's; the portal
passes its vendored copies. ``convert`` writes the
package (CSVs and datapackage.json) to ``out_dir`` and returns the report.
The command line also writes the report, by default to
``OUT_DIR/conversion-report.json`` (not a resource of the package).

The report (a dict, written as JSON)::

    {"importer": "camtrap_dp", "importerVersion": "1.0.0",
     "source": {"name", "profile", "counts": {table: rows}},
     "target": {"profile", "counts": {table: rows}},
     "guessed":  [{"table", "field", "row", "value", "reason"}],  # owners confirm
     "derived":  [... same keys ...],   # computed from the data, not a guess
     "changed":  [... same keys, plus "from" ...],  # e.g. names -> codes
     "dropped":  [{"table", "field", "rows", "reason"}],
     "warnings": [text]}

``row`` is the row's identifier, or ``"*"`` for every row of the table or for
package metadata.
"""
import argparse
import csv
import datetime
import json
import os
import re
import sys
from collections import Counter, OrderedDict

VERSION = '1.0.0'
PROFILE_URL = ('https://standards.rewi.org/profiles/rewi-camera-trap/1.0.0/'
               'rewi-camera-trap-profile.json')
CORE_SCHEMAS = 'https://standards.rewi.org/core/1.0.0/table-schemas/'
PROFILE_SCHEMAS = 'https://standards.rewi.org/profiles/rewi-camera-trap/1.0.0/table-schemas/'
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_VOCABULARIES = os.path.join(HERE, '..', '..', 'core', 'vocabularies')

ID = re.compile(r'^[A-Za-z0-9_.-]+$')
INFRASTRUCTURE = {'solarFacility', 'windFacility', 'transmission'}
FACILITY_SITES = {'solarFacility', 'windFacility'}

#: Tables written, in package order. Their columns come from the table
#: schemas (see ``columns``), so they cannot drift from the standard.
TABLES = ['sites', 'site_facilities', 'taxa', 'sampling_locations', 'deployments', 'media',
          'classification_runs', 'identifications']
DEFAULT_SCHEMAS = [os.path.join(HERE, '..', '..', 'core', 'table-schemas'),
                   os.path.join(HERE, '..', '..', 'profiles', 'rewi-camera-trap',
                                'table-schemas')]
CORE_TABLES = {'sites', 'site_facilities', 'taxa', 'sampling_locations', 'classification_runs'}
#: Tables every REWI Camera Trap package has, even header-only.
REQUIRED = ['sites', 'taxa', 'sampling_locations', 'deployments', 'media',
            'classification_runs', 'identifications']

#: classifiedBy text -> camera-software value, first match wins.
SOFTWARE = [('megadetector', 'megaDetector'), ('speciesnet', 'speciesNet'),
            ('wildlife insights', 'wildlifeInsights'), ('wildlifeinsights', 'wildlifeInsights'),
            ('zamba', 'zamba'), ('agouti', 'agouti'), ('trapper', 'trapper'),
            ('timelapse', 'timelapse')]
SCORE_TYPES = {'megaDetector': 'megadetectorConfidence', 'speciesNet': 'speciesnetScore',
               'wildlifeInsights': 'wildlifeInsightsConfidence'}


class ConversionError(Exception):
    """The source cannot be converted (missing sites, unreadable files)."""


# -- helpers -----------------------------------------------------------------

def read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return [{k: (v or '').strip() for k, v in row.items() if k is not None}
                for row in csv.DictReader(fh)]


def columns(schema_dirs):
    """{table: [field names]} from the first of ``schema_dirs`` holding each
    table's ``<table>-table-schema.json`` (the portal passes its vendored
    ``schemas/``)."""
    result = OrderedDict()
    for table in TABLES:
        for directory in schema_dirs:
            path = os.path.join(directory, table + '-table-schema.json')
            if os.path.isfile(path):
                with open(path, encoding='utf-8') as fh:
                    result[table] = [f['name'] for f in json.load(fh)['fields']]
                break
        else:
            raise ConversionError('no table schema for {} in {}'.format(
                table, ', '.join(schema_dirs)))
    return result


def vocabulary(directory, name):
    rows = read_csv(os.path.join(directory, name + '.csv'))
    if not rows:
        raise ConversionError('vocabulary {} not found in {}'.format(name, directory))
    return {r['value'] for r in rows if r.get('status', 'active') == 'active'}


def parse_time(text):
    """A datetime with its offset, or None (Camtrap DP requires offsets)."""
    if not text:
        return None
    try:
        value = datetime.datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        return None
    return value if value.tzinfo else None


def format_time(value):
    spec = 'microseconds' if value.microsecond else 'seconds'
    return value.isoformat(timespec=spec)


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def tidy(value):
    """A number as the shortest text (3.0 -> "3")."""
    return ('%f' % value).rstrip('0').rstrip('.') if value is not None else ''


class Report:
    def __init__(self):
        self.data = OrderedDict([('importer', 'camtrap_dp'), ('importerVersion', VERSION),
                                 ('source', {}), ('target', {}), ('guessed', []),
                                 ('derived', []), ('changed', []), ('dropped', []),
                                 ('warnings', [])])
        self._dropped = Counter()
        self._drop_reason = {}

    def note(self, kind, table, field, row, value, reason, **extra):
        entry = OrderedDict([('table', table), ('field', field), ('row', row),
                             ('value', value), ('reason', reason)])
        entry.update(extra)
        self.data[kind].append(entry)

    def drop(self, table, field, reason):
        self._dropped[(table, field)] += 1
        self._drop_reason[(table, field)] = reason

    def warn(self, text):
        if text not in self.data['warnings']:
            self.data['warnings'].append(text)

    def finish(self):
        self.data['dropped'] = [OrderedDict([('table', t), ('field', f), ('rows', n),
                                             ('reason', self._drop_reason[(t, f)])])
                                for (t, f), n in sorted(self._dropped.items())]
        return self.data


class Codes:
    """Identifiers for REWI: values that fit the identifier pattern stay;
    others (such as people's names) get a code, once per distinct value."""

    def __init__(self, report, prefix, table, field):
        self.report, self.prefix, self.table, self.field = report, prefix, table, field
        self.codes = OrderedDict()

    def __call__(self, value):
        if not value:
            return ''
        if ID.match(value):
            return value
        if value not in self.codes:
            code = '{}-{:02d}'.format(self.prefix, len(self.codes) + 1)
            self.codes[value] = code
            self.report.note('changed', self.table, self.field, code, code,
                             'not a code (REWI keeps codes, not names or free text)',
                             **{'from': value})
        return self.codes[value]


class SafeIDs:
    """Identifiers with characters outside [A-Za-z0-9_.-] replaced by '-', the
    same way wherever a value appears (so links between tables still hold)."""

    def __init__(self, report):
        self.report, self.seen = report, {}

    def __call__(self, value, table, field):
        if not value:
            return ''
        key = (field, value)
        if key not in self.seen:
            new = re.sub(r'[^A-Za-z0-9_.-]+', '-', value).strip('-') or 'ID'
            if new != value:
                self.report.note('changed', table, field, new, new,
                                 'characters not allowed in an identifier', **{'from': value})
            self.seen[key] = new
        return self.seen[key]


# -- sites -------------------------------------------------------------------

def site_rows_by_key(sites, deployments, report):
    """{deploymentID: site row} from the caller's site rows."""
    by_deployment, by_location = {}, {}
    for row in sites:
        row = {k: (str(v).strip() if v is not None else '') for k, v in row.items()}
        for need in ('siteID', 'siteType', 'stateCode', 'ecoregionL2'):
            if not row.get(need):
                raise ConversionError('site row {} has no {}'.format(row, need))
        if row.get('deploymentID'):
            by_deployment[row['deploymentID']] = row
        elif row.get('locationID'):
            by_location[row['locationID']] = row
        else:   # no key: the site of every other deployment
            by_deployment['*'] = row
    result, missing = {}, []
    for dep in deployments:
        row = (by_deployment.get(dep['deploymentID']) or by_location.get(dep.get('locationID'))
               or by_deployment.get('*'))
        if row is None:
            missing.append(dep['deploymentID'])
        else:
            result[dep['deploymentID']] = row
    if missing:
        raise ConversionError('no site for deployment(s) {}: give a site row for each '
                              'deploymentID or locationID'.format(', '.join(missing)))
    return result


# -- conversion --------------------------------------------------------------

def convert(source_dir, out_dir, sites, vocabularies=DEFAULT_VOCABULARIES,
            schemas=DEFAULT_SCHEMAS):
    """Convert the Camtrap DP package in ``source_dir`` into a REWI Camera Trap
    package in ``out_dir``; return the report (see the module docstring)."""
    report = Report()
    COLUMNS = columns(schemas)
    with open(os.path.join(source_dir, 'datapackage.json'), encoding='utf-8') as fh:
        meta = json.load(fh)
    paths = {r.get('name'): r.get('path') for r in meta.get('resources', [])
             if isinstance(r.get('path'), str)}
    src = {name: read_csv(os.path.join(source_dir, paths.get(name, name + '.csv')))
           for name in ('deployments', 'media', 'observations')}
    if not src['deployments']:
        raise ConversionError('{}: no deployments'.format(source_dir))
    report.data['source'] = OrderedDict([
        ('name', meta.get('name', '')), ('id', meta.get('id', '')),
        ('profile', meta.get('profile') or meta.get('$schema', '')),
        ('counts', {k: len(v) for k, v in src.items()})])
    vocab = {name: vocabulary(vocabularies, name) for name in
             ('site-types', 'behaviors', 'life-stages', 'sexes', 'camera-feature-types',
              'camera-label-types', 'observation-levels', 'capture-methods',
              'facility-elements', 'taxon-ranks', 'contributor-roles')}
    site_of = site_rows_by_key(sites, src['deployments'], report)
    for row in {id(r): r for r in site_of.values()}.values():
        if row['siteType'] not in vocab['site-types']:
            raise ConversionError('siteType {} is not in site-types'.format(row['siteType']))
    people = Codes(report, 'PERSON', 'deployments', 'setupByID')
    ids = SafeIDs(report)
    zones = {}

    def local(text, deployment_id, table, field, row_id):
        """A Camtrap date-time in the site's time zone, if the caller gave one."""
        value = parse_time(text)
        if value is None:
            if text:
                report.warn('{}.{}: {!r} is not a date-time with an offset; kept as is'
                            .format(table, field, text))
            return text
        zone_name = site_of[deployment_id].get('timeZone')
        if zone_name:
            if zone_name not in zones:
                from zoneinfo import ZoneInfo
                zones[zone_name] = ZoneInfo(zone_name)
            new = format_time(value.astimezone(zones[zone_name]))
            if new != text:
                report.note('changed', table, field, row_id, new,
                            'local time of the site ({})'.format(zone_name), **{'from': text})
            return new
        if text.endswith('Z') or text.endswith('+00:00'):
            report.warn('{}.{}: times are in UTC; REWI wants local time with its offset '
                        '(rule R02). Give the sites a timeZone to convert them.'
                        .format(table, field))
        return text

    # Sampling locations: one per Camtrap locationID, else per coordinate pair.
    locations, loc_of = OrderedDict(), {}
    for dep in src['deployments']:
        key = dep.get('locationID') or '{},{}'.format(dep.get('latitude'), dep.get('longitude'))
        if key not in locations:
            if dep.get('locationID'):
                loc_id = ids(dep['locationID'], 'sampling_locations', 'samplingLocationID')
            else:
                loc_id = 'LOC-{:03d}'.format(len(locations) + 1)
                report.note('derived', 'sampling_locations', 'samplingLocationID', loc_id,
                            loc_id, 'Camtrap deployment {} has no locationID: one sampling '
                            'location per coordinate pair'.format(dep['deploymentID']))
            locations[key] = {'id': loc_id, 'deps': []}
        locations[key]['deps'].append(dep)
        loc_of[dep['deploymentID']] = locations[key]['id']

    out = OrderedDict((name, []) for name in COLUMNS)

    for key, loc in locations.items():
        first = loc['deps'][0]
        site = site_of[first['deploymentID']]
        lats = {d.get('latitude') for d in loc['deps']}
        lons = {d.get('longitude') for d in loc['deps']}
        if len(lats) > 1 or len(lons) > 1:
            report.warn('sampling location {}: its deployments have different coordinates; '
                        'the first deployment\'s are used'.format(loc['id']))
        if len({site_of[d['deploymentID']]['siteID'] for d in loc['deps']}) > 1:
            report.warn('sampling location {}: its deployments are on different sites; the '
                        'first deployment\'s site is used'.format(loc['id']))
        uncertainty = number(first.get('coordinateUncertainty'))
        element = site.get('facilityElement')
        if element:
            if element not in vocab['facility-elements']:
                raise ConversionError('facilityElement {} is not in facility-elements'
                                      .format(element))
            if 'facilityElement' in (site.get('guessed') or '').split(';'):
                report.note('guessed', 'sampling_locations', 'facilityElement', loc['id'],
                            element, 'given as a guess by the caller')
        elif site['siteType'] not in INFRASTRUCTURE:
            element = 'notOnFacility'
            report.note('derived', 'sampling_locations', 'facilityElement', loc['id'], element,
                        'on a {} site, which has no infrastructure'.format(site['siteType']))
        else:
            feature = first.get('featureType', '')
            element = 'road' if feature.startswith('road') else 'otherInfrastructure'
            report.note('guessed', 'sampling_locations', 'facilityElement', loc['id'], element,
                        'Camtrap DP does not say where on the facility the camera was'
                        + (' (featureType {})'.format(feature) if feature else ''))
        starts = sorted(d['deploymentStart'][:10] for d in loc['deps'] if d.get('deploymentStart'))
        out['sampling_locations'].append({
            'samplingLocationID': loc['id'], 'siteID': site['siteID'],
            'latitude': first.get('latitude', ''), 'longitude': first.get('longitude', ''),
            'coordinateUncertainty_m': tidy(uncertainty) if uncertainty else '',
            'facilityElement': element, 'establishedDate': starts[0] if starts else ''})
        if starts:
            report.note('derived', 'sampling_locations', 'establishedDate', loc['id'], starts[0],
                        'date of its first deployment')

    # Media first: deployments need their capture methods, events their media.
    media_of_dep = {}
    capture_of_media = {}
    for m in src['media']:
        media_of_dep.setdefault(m.get('deploymentID'), []).append(m)
        capture_of_media[m['mediaID']] = m.get('captureMethod', '')

    # Deployments.
    project = meta.get('project') or {}
    project_methods = [c for c in project.get('captureMethod', []) if c in vocab['capture-methods']]
    baited = False
    capture_of_dep = {}
    for dep in src['deployments']:
        dep_id = dep['deploymentID']
        site = site_of[dep_id]
        tags = [t.strip() for t in dep.get('deploymentTags', '').split('|') if t.strip()]
        groups = [g.strip() for g in dep.get('deploymentGroups', '').split('|') if g.strip()]
        comments = [dep.get('deploymentComments', '')]
        end_reason = ''
        feature = dep.get('featureType', '')
        for tag in tags:
            name, _, value = tag.partition(':')
            if name == 'endReason' and value:
                end_reason = value
            elif name == 'feature' and value == 'fenceGap':
                feature = 'fenceGap'
            else:
                comments.append('Camtrap tag: ' + tag)
        for group in groups:
            if not group.startswith('site:'):
                comments.append('Camtrap group: ' + group)
        if end_reason:
            report.note('derived', 'deployments', 'deploymentEndReason', dep_id, end_reason,
                        'from deploymentTags endReason')
        else:
            end_reason = 'unknown'
            report.note('guessed', 'deployments', 'deploymentEndReason', dep_id, end_reason,
                        'Camtrap DP does not say why a camera stopped; set "endOfStudy" if it '
                        'ran to the end, or the failure')
        for extra, label in (('locationName', 'location name'), ('habitat', 'habitat')):
            if dep.get(extra):
                comments.append('Camtrap {}: {}'.format(label, dep[extra]))
                report.drop('deployments', extra, 'no REWI column; kept in deploymentComments')
        methods = {capture_of_media[m['mediaID']] for m in media_of_dep.get(dep_id, [])} - {''}
        methods = methods or set(project_methods)
        if methods == {'activityDetection', 'timeLapse'}:
            capture = 'activityDetectionAndTimeLapse'
        elif len(methods) == 1:
            capture = methods.pop()
        else:
            capture = 'activityDetection'
            report.note('guessed', 'deployments', 'captureMethod', dep_id, capture,
                        'no media or project captureMethod to say how the camera took media')
        make, model = '', dep.get('cameraModel', '')
        if '-' in model:
            make, model = model.split('-', 1)
            report.note('derived', 'deployments', 'cameraMake', dep_id, make,
                        'Camtrap cameraModel is "make-model"')
        if feature and feature not in vocab['camera-feature-types']:
            comments.append('Camtrap featureType: ' + feature)
            report.drop('deployments', 'featureType', 'not in camera-feature-types; kept in '
                        'deploymentComments')
            feature = ''
        capture_of_dep[dep_id] = capture
        bait = dep.get('baitUse', '').lower()
        baited = baited or bait == 'true'
        delay = number(dep.get('cameraDelay'))
        out['deployments'].append({
            'deploymentID': ids(dep_id, 'deployments', 'deploymentID'),
            'siteID': site['siteID'], 'samplingLocationID': loc_of[dep_id],
            'deploymentStart': local(dep.get('deploymentStart', ''), dep_id, 'deployments',
                                     'deploymentStart', dep_id),
            'deploymentEnd': local(dep.get('deploymentEnd', ''), dep_id, 'deployments',
                                   'deploymentEnd', dep_id),
            'deploymentEndReason': end_reason,
            'setupByID': people(dep.get('setupBy', '')),
            'captureMethod': capture, 'cameraMake': make, 'cameraModel': model,
            'cameraSerial': dep.get('cameraID', ''),
            'triggerDelay_s': tidy(delay) if delay is not None else '',
            'cameraHeight_m': dep.get('cameraHeight', ''),
            'cameraDepth_m': dep.get('cameraDepth', ''),
            'cameraTilt_deg': dep.get('cameraTilt', ''),
            'cameraHeading_deg': dep.get('cameraHeading', ''),
            'detectionDistance_m': dep.get('detectionDistance', ''),
            'featureType': feature, 'baitUsed': bait if bait in ('true', 'false') else '',
            'timestampIssues': dep.get('timestampIssues', '').lower(),
            'deploymentComments': '; '.join(c for c in comments if c)})

    # Observations: runs from (classificationMethod, classifiedBy).
    analysts = Codes(report, 'ANALYST', 'classification_runs', 'analystID')
    runs = OrderedDict()
    for obs in src['observations']:
        method = obs.get('classificationMethod', '')
        key = (method, obs.get('classifiedBy', ''))
        runs.setdefault(key, []).append(obs)
    run_rows, run_of = [], {}
    automated_cover = {}
    for n, ((method, by), rows) in enumerate(runs.items(), 1):
        run_id = 'RUN-{:02d}'.format(n)
        if method == 'machine':
            rewi_method = 'automated'
        else:
            rewi_method = 'manual'
            if method != 'human':
                report.note('guessed', 'classification_runs', 'classificationMethod', run_id,
                            rewi_method, 'Camtrap classificationMethod is blank')
        text = by.lower()
        software = next((v for k, v in SOFTWARE if k in text), 'other')
        report.note('guessed', 'classification_runs', 'software', run_id, software,
                    'from classifiedBy {!r}'.format(by) if by else 'Camtrap DP has no software')
        days = sorted(o['classificationTimestamp'][:10] for o in rows
                      if o.get('classificationTimestamp'))
        row = {'classificationRunID': run_id, 'classificationMethod': rewi_method,
               'isPrimary': 'false', 'software': software,
               'runDate': days[0] if days else '',
               'runComments': 'Converted from Camtrap DP: the observations with '
                              'classificationMethod {!r} and classifiedBy {!r}.'
                              .format(method, by)}
        if rewi_method == 'automated':
            row['classifierName'] = by
            automated_cover[run_id] = len({o.get('mediaID') for o in rows if o.get('mediaID')})
        else:
            row['analystID'] = analysts(by) or 'ANALYST-UNKNOWN'
            if not by:
                report.note('guessed', 'classification_runs', 'analystID', run_id,
                            row['analystID'], 'Camtrap classifiedBy is blank')
        if days:
            report.note('derived', 'classification_runs', 'runDate', run_id, days[0],
                        'earliest classificationTimestamp of the run')
        run_rows.append(row)
        for o in rows:
            run_of[o['observationID']] = row
    if automated_cover:
        # Most media labelled; on a tie, the first run.
        order = list(automated_cover)
        primary = max(order, key=lambda r: (automated_cover[r], -order.index(r)))
        for row in run_rows:
            if row['classificationRunID'] == primary:
                row['isPrimary'] = 'true'
        report.note('derived', 'classification_runs', 'isPrimary', primary, 'true',
                    'the automated run that labelled the most media')
        if len(automated_cover) > 1:
            report.warn('several automated runs: only {} is primary; files labelled only by the '
                        'others have no primary run (rule CT12)'.format(primary))
    if run_rows and len(runs) > 1 and any(r['classificationMethod'] == 'manual' for r in run_rows):
        report.warn('Camtrap DP does not say which manual labels review which automated ones: '
                    'manual runs are identification from scratch (no reviewsRunID); the latest '
                    'manual run is the final answer where it has labels (rule CT14)')
    out['classification_runs'] = run_rows

    # Media event IDs, from the observations.
    media_event = {}
    events = []   # (deploymentID, start, end, eventID) of event-level observations
    for obs in src['observations']:
        if obs.get('observationLevel') == 'media' and obs.get('eventID') and obs.get('mediaID'):
            media_event.setdefault(obs['mediaID'], obs['eventID'])
        elif obs.get('observationLevel') == 'event' and obs.get('eventID'):
            events.append((obs.get('deploymentID'), parse_time(obs.get('eventStart')),
                           parse_time(obs.get('eventEnd')), obs['eventID']))
    favorites = set()
    for m in src['media']:
        event = media_event.get(m['mediaID'], '')
        stamp = parse_time(m.get('timestamp'))
        for dep_id, start, end, event_id in events:
            if (not event and dep_id == m.get('deploymentID') and stamp and start and end
                    and start <= stamp <= end):
                event = event_id
        if event and m['mediaID'] not in media_event:
            report.note('derived', 'media', 'eventID', m['mediaID'], event,
                        'the file falls within event {}'.format(event))
        name = m.get('fileName') or os.path.basename(m.get('filePath', '').rstrip('/'))
        if not m.get('fileName'):
            report.note('derived', 'media', 'fileName', m['mediaID'], name, 'from filePath')
        dep_capture = capture_of_dep.get(m.get('deploymentID'), '')
        if m.get('favorite', '').lower() == 'true':
            favorites.add(m['mediaID'])
        out['media'].append({
            'mediaID': ids(m['mediaID'], 'media', 'mediaID'),
            'deploymentID': ids(m.get('deploymentID', ''), 'deployments', 'deploymentID'),
            'eventID': ids(event, 'media', 'eventID'),
            'captureMethod': (m.get('captureMethod', '')
                              if dep_capture == 'activityDetectionAndTimeLapse' else ''),
            'mediaStart': local(m.get('timestamp', ''), m.get('deploymentID'), 'media',
                                'mediaStart', m['mediaID']),
            'fileName': name, 'filePath': m.get('filePath', ''),
            'fileMediatype': m.get('fileMediatype', ''),
            'filePublic': m.get('filePublic', '').lower(),
            'exifData': m.get('exifData', ''), 'mediaComments': m.get('mediaComments', '')})

    # Identifications.
    taxa_seen = OrderedDict()
    for obs in src['observations']:
        obs_id = obs['observationID']
        run = run_of[obs_id]
        comments = [obs.get('observationComments', '')]
        label = obs.get('observationType', '')
        if label == 'human' and obs.get('cameraSetupType') in ('setup', 'calibration'):
            label = 'cameraSetup'
        if label not in vocab['camera-label-types']:
            raise ConversionError('observation {}: observationType {!r} is not a Camtrap DP '
                                  'value'.format(obs_id, label))
        level = obs.get('observationLevel', 'media')
        row = {'identificationID': ids(obs_id, 'identifications', 'identificationID'),
               'classificationRunID': run['classificationRunID'],
               'deploymentID': ids(obs.get('deploymentID', ''), 'deployments', 'deploymentID'),
               'observationLevel': level,
               'labelType': label, 'individualCount': obs.get('count', ''),
               'individualID': obs.get('individualID', ''),
               'distanceToCamera_m': obs.get('individualPositionRadius', ''),
               'angleFromCenter_deg': obs.get('individualPositionAngle', ''),
               'speed_mps': obs.get('individualSpeed', ''),
               'bboxX': obs.get('bboxX', ''), 'bboxY': obs.get('bboxY', ''),
               'bboxWidth': obs.get('bboxWidth', ''), 'bboxHeight': obs.get('bboxHeight', '')}
        if level == 'media':
            row['mediaID'] = ids(obs.get('mediaID', ''), 'media', 'mediaID')
            if obs.get('mediaID') in favorites:
                row['isVoucher'] = 'true'
        else:
            row['eventID'] = ids(obs.get('eventID', ''), 'media', 'eventID')
            row['eventStart'] = local(obs.get('eventStart', ''), obs.get('deploymentID'),
                                      'identifications', 'eventStart', obs_id)
            row['eventEnd'] = local(obs.get('eventEnd', ''), obs.get('deploymentID'),
                                    'identifications', 'eventEnd', obs_id)
        name = obs.get('scientificName', '')
        if name and label == 'animal':
            row['scientificName'] = name
            taxa_seen.setdefault(name, None)
        elif name:
            comments.append('Camtrap scientificName: ' + name)
            report.drop('identifications', 'scientificName',
                        'only animal labels have a taxon (rule CT08); kept in comments')
        if label not in ('animal', 'human') and row['individualCount']:
            row['individualCount'] = ''
            report.drop('identifications', 'count',
                        'a count on a {} label; only animal and human labels have one'
                        .format(label))
        for field, vname in (('lifeStage', 'life-stages'), ('sex', 'sexes')):
            value = obs.get(field, '')
            if value and value in vocab[vname] and label == 'animal':
                row[field] = value
            elif value:
                comments.append('Camtrap {}: {}'.format(field, value))
                report.drop('identifications', field, 'not in {} or not an animal label; '
                            'kept in comments'.format(vname))
        kept = []
        for token in [t.strip() for t in obs.get('behavior', '').split('|') if t.strip()]:
            if token in vocab['behaviors'] and label == 'animal':
                kept.append(token)
            else:
                comments.append('Camtrap behavior: ' + token)
                report.drop('identifications', 'behavior',
                            'not in the behaviors vocabulary; kept in comments')
        row['behavior'] = ';'.join(kept)
        probability = obs.get('classificationProbability', '')
        if probability and run['classificationMethod'] == 'automated':
            row['classificationScore'] = probability
            row['classificationScoreType'] = SCORE_TYPES.get(run['software'], 'otherScore')
            report.note('guessed', 'identifications', 'classificationScoreType',
                        run['classificationRunID'], row['classificationScoreType'],
                        'Camtrap classificationProbability of a machine run is taken as the '
                        'software\'s raw score, not a calibrated probability')
        elif probability:
            report.drop('identifications', 'classificationProbability',
                        'a probability on a human label; REWI has none')
        if obs.get('observationTags'):
            comments.append('Camtrap tags: ' + obs['observationTags'])
        row['identificationComments'] = '; '.join(c for c in comments if c)
        out['identifications'].append(row)
    # One note per run and field is enough.
    seen = set()
    report.data['guessed'] = [g for g in report.data['guessed']
                              if not ((g['table'], g['field'], g['row']) in seen
                                      or seen.add((g['table'], g['field'], g['row'])))]

    # Taxa: from the package's taxonomic metadata, else guessed from the name.
    meta_taxa = {t.get('scientificName'): t for t in meta.get('taxonomic', [])}
    for name in list(meta_taxa):
        taxa_seen.setdefault(name, None)
    for name in taxa_seen:
        t = meta_taxa.get(name, {})
        rank = t.get('taxonRank', '')
        if rank not in vocab['taxon-ranks']:
            words = len(name.split())
            rank = {1: 'genus', 2: 'species', 3: 'subspecies'}.get(words, 'species')
            report.note('guessed', 'taxa', 'taxonRank', name, rank,
                        'not in the Camtrap DP taxonomic metadata; from the number of words')
        out['taxa'].append({
            'scientificName': name, 'taxonID': t.get('taxonID', ''), 'taxonRank': rank,
            'kingdom': t.get('kingdom', ''), 'phylum': t.get('phylum', ''),
            'class': t.get('class', ''), 'order': t.get('order', ''),
            'family': t.get('family', ''), 'genus': t.get('genus', ''),
            'vernacularName_eng': (t.get('vernacularNames') or {}).get('eng', ''),
            'incidental': 'false'})
    if out['taxa']:
        report.note('guessed', 'taxa', 'incidental', '*', 'false',
                    'Camtrap DP does not say which taxa the study targeted')

    # Sites and facility rows.
    for row in {r['siteID']: r for r in site_of.values()}.values():
        guessed = [g for g in (row.get('guessed') or '').split(';') if g]
        for field in guessed:
            if field != 'facilityElement':
                report.note('guessed', 'sites', field, row['siteID'], row.get(field, ''),
                            'given as a guess by the caller')
        lat, lon = row.get('latitude'), row.get('longitude')
        if not (lat and lon):
            points = [(number(l['latitude']), number(l['longitude']))
                      for l in out['sampling_locations'] if l['siteID'] == row['siteID']]
            points = [p for p in points if None not in p]
            lat = tidy(round(sum(p[0] for p in points) / len(points), 6))
            lon = tidy(round(sum(p[1] for p in points) / len(points), 6))
            report.note('derived', 'sites', 'latitude', row['siteID'], lat,
                        'mean of its sampling locations')
            report.note('derived', 'sites', 'longitude', row['siteID'], lon,
                        'mean of its sampling locations')
        out['sites'].append({
            'siteID': row['siteID'], 'siteType': row['siteType'], 'stateCode': row['stateCode'],
            'countyFIPS': row.get('countyFIPS', ''), 'ecoregionL2': row['ecoregionL2'],
            'latitude': lat, 'longitude': lon,
            'siteComments': 'Converted from Camtrap DP package {}'.format(
                meta.get('name') or meta.get('id') or '')})
        if row['siteType'] in FACILITY_SITES:
            code = row.get('eiaPlantCode', '')
            out['site_facilities'].append({
                'siteID': row['siteID'], 'eiaPlantCode': code,
                'eiaStatus': 'assigned' if code else 'notReported', 'facilityPhase': '1'})
            report.note('guessed', 'site_facilities', 'facilityPhase', row['siteID'], '1',
                        'Camtrap DP has no facility phases')
            if not code:
                report.note('guessed', 'site_facilities', 'eiaStatus', row['siteID'],
                            'notReported', 'no eiaPlantCode was given')

    # Package metadata.
    package = convert_metadata(meta, out, baited, report)

    os.makedirs(out_dir, exist_ok=True)
    written = [name for name in COLUMNS if out[name] or name in REQUIRED]
    for name in written:
        with open(os.path.join(out_dir, name + '.csv'), 'w', encoding='utf-8',
                  newline='') as fh:
            writer = csv.DictWriter(fh, fieldnames=COLUMNS[name], lineterminator='\n')
            writer.writeheader()
            for row in out[name]:
                writer.writerow({c: row.get(c, '') for c in COLUMNS[name]})
    package['resources'] = [OrderedDict([
        ('name', name), ('path', name + '.csv'),
        ('schema', (CORE_SCHEMAS if name in CORE_TABLES else PROFILE_SCHEMAS)
         + name + '-table-schema.json')]) for name in written]
    with open(os.path.join(out_dir, 'datapackage.json'), 'w', encoding='utf-8') as fh:
        json.dump(package, fh, indent=2, ensure_ascii=False)
        fh.write('\n')
    report.data['target'] = OrderedDict([('profile', PROFILE_URL),
                                         ('counts', {n: len(out[n]) for n in written})])
    return report.finish()


def convert_metadata(meta, out, baited, report):
    vocab_roles = {'contact', 'principalInvestigator', 'rightsHolder', 'publisher', 'contributor'}
    package = OrderedDict([('$schema', PROFILE_URL)])
    name = re.sub(r'[^a-z0-9._-]+', '-', (meta.get('name') or meta.get('id')
                                          or 'camtrap-dp').lower()).strip('-')
    package['name'] = name
    for key in ('id', 'title', 'description', 'created'):
        if meta.get(key):
            package[key] = meta[key]
    version = str(meta.get('version', ''))
    if re.match(r'^[0-9]+([.][0-9]+){0,2}$', version):
        parts = (version.split('.') + ['0', '0'])[:3]
        package['version'] = '.'.join(parts)
        if package['version'] != version:
            report.note('changed', 'package', 'version', '*', package['version'],
                        'REWI versions have three parts', **{'from': version})
    elif version:
        report.drop('package', 'version', 'not a MAJOR.MINOR.PATCH version: {}'.format(version))
    project = meta.get('project') or {}
    if 'title' not in package:
        package['title'] = project.get('title') or name
        report.note('derived', 'package', 'title', '*', package['title'],
                    'the source has no title')
    contributors = []
    for c in meta.get('contributors', []):
        role = c.get('role') or (c.get('roles') or [''])[0]
        new = OrderedDict([('title', c.get('title', ''))])
        for src, dst in (('firstName', 'givenName'), ('lastName', 'familyName'),
                         ('givenName', 'givenName'), ('familyName', 'familyName'),
                         ('email', 'email'), ('path', 'path'), ('organization', 'organization')):
            if c.get(src):
                new[dst] = c[src]
        if role not in vocab_roles:
            report.note('guessed', 'package', 'contributors.roles', c.get('title', ''),
                        'contributor', 'Camtrap role {!r} has no REWI value'.format(role))
            role = 'contributor'
        new['roles'] = [role]
        contributors.append(new)
    package['contributors'] = contributors
    licenses = []
    for lic in meta.get('licenses', []):
        if lic.get('scope') == 'media':
            report.drop('package', 'licenses', 'a media licence: REWI packages hold no media '
                        'files, only their paths ({})'.format(lic.get('name') or lic.get('path')))
            continue
        new = OrderedDict()
        new['name'] = lic.get('name') or lic.get('path', '').rstrip('/').rsplit('/', 1)[-1]
        new['path'] = lic.get('path') or 'https://spdx.org/licenses/{}.html'.format(new['name'])
        if not lic.get('path'):
            report.note('derived', 'package', 'licenses.path', new['name'], new['path'],
                        'SPDX page of the licence name')
        if lic.get('title'):
            new['title'] = lic['title']
        new['scope'] = 'data'
        licenses.append(new)
    package['licenses'] = licenses
    package['project'] = OrderedDict(
        (k, project[k]) for k in ('id', 'title', 'acronym', 'description', 'path',
                                  'samplingDesign', 'individualAnimals') if k in project)
    bait = 'none'
    if baited:
        bait = 'food'
        report.note('guessed', 'package', 'protocol.baitType', '*', bait,
                    'some deployments used bait; Camtrap DP does not say which kind')
    package['protocol'] = OrderedDict([
        ('id', (project.get('id') or name) + '-camera-traps'),
        ('title', 'Camera traps (converted from Camtrap DP)'),
        ('baitType', bait), ('targetTaxaComplete', False)])
    report.note('guessed', 'package', 'protocol.targetTaxaComplete', '*', False,
                'Camtrap DP does not say whether every target taxon seen was recorded')
    for key in ('coordinatePrecision', 'bibliographicCitation', 'relatedIdentifiers',
                'references'):
        if key in meta:
            package[key] = meta[key]
    if meta.get('spatial'):
        package['spatial'] = meta['spatial']
    else:
        lats = [number(l['latitude']) for l in out['sampling_locations']]
        lons = [number(l['longitude']) for l in out['sampling_locations']]
        package['spatial'] = {'type': 'Point', 'coordinates': [
            round(sum(lons) / len(lons), 4), round(sum(lats) / len(lats), 4)]}
        report.note('derived', 'package', 'spatial', '*', package['spatial'],
                    'centre of the sampling locations')
    if meta.get('temporal'):
        package['temporal'] = meta['temporal']
    else:
        starts = sorted(d['deploymentStart'][:10] for d in out['deployments'])
        ends = sorted(d['deploymentEnd'][:10] for d in out['deployments'])
        package['temporal'] = {'start': starts[0], 'end': ends[-1]}
        report.note('derived', 'package', 'temporal', '*', package['temporal'],
                    'first and last deployment dates')
    package['taxonomic'] = [OrderedDict(
        [('scientificName', t['scientificName']), ('taxonRank', t['taxonRank'])]
        + [(k, t[k]) for k in ('taxonID', 'kingdom', 'phylum', 'class', 'order', 'family',
                               'genus') if t[k]]
        + ([('vernacularNames', {'eng': t['vernacularName_eng']})]
           if t['vernacularName_eng'] else [])) for t in out['taxa']]
    classes = sorted({t['class'] for t in out['taxa'] if t['class']})
    package['targetTaxonomic'] = ([{'scientificName': c, 'taxonRank': 'class'} for c in classes]
                                  or [{'scientificName': 'Animalia', 'taxonRank': 'kingdom'}])
    report.note('guessed', 'package', 'targetTaxonomic', '*', package['targetTaxonomic'],
                'Camtrap DP has no target taxa: the classes of the taxa seen'
                if classes else 'Camtrap DP has no target taxa')
    keywords = list(meta.get('keywords', []))
    for word in ['camera traps'] + sorted({s['siteType'] for s in out['sites']}):
        if word not in keywords:
            keywords.append(word)
    package['keywords'] = keywords
    return package


# -- command line ----------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('source', help='Camtrap DP 1.0.2 package directory')
    parser.add_argument('out', help='directory for the REWI Camera Trap package')
    parser.add_argument('--sites', help='CSV of sites per deploymentID or locationID')
    parser.add_argument('--site-id')
    parser.add_argument('--site-type')
    parser.add_argument('--state', help='two-letter state code')
    parser.add_argument('--ecoregion', help='EPA level II ecoregion, e.g. 10.2')
    parser.add_argument('--time-zone', help='IANA time zone, e.g. America/Los_Angeles')
    parser.add_argument('--eia-plant-code')
    parser.add_argument('--report', help='report path (default OUT/conversion-report.json)')
    parser.add_argument('--vocabularies', default=DEFAULT_VOCABULARIES,
                        help='directory of the REWI vocabulary CSVs')
    parser.add_argument('--schemas', action='append',
                        help='directory of REWI table schemas (repeatable; default: core '
                             'and rewi-camera-trap in this repository)')
    args = parser.parse_args(argv)
    if args.sites:
        sites = read_csv(args.sites)
    elif args.site_id and args.site_type and args.state and args.ecoregion:
        sites = [{'siteID': args.site_id, 'siteType': args.site_type, 'stateCode': args.state,
                  'ecoregionL2': args.ecoregion, 'timeZone': args.time_zone or '',
                  'eiaPlantCode': args.eia_plant_code or ''}]
    else:
        parser.error('give --sites, or --site-id, --site-type, --state and --ecoregion')
    try:
        report = convert(args.source, args.out, sites, args.vocabularies,
                         args.schemas or DEFAULT_SCHEMAS)
    except ConversionError as err:
        sys.exit('camtrap_dp: {}'.format(err))
    path = args.report or os.path.join(args.out, 'conversion-report.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write('\n')
    print('wrote {} ({} guessed, {} warnings); report {}'.format(
        args.out, len(report['guessed']), len(report['warnings']), path))


if __name__ == '__main__':
    main()
