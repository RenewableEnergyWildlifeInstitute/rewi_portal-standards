"""Shared paths, URLs and offline resolution for the build and check scripts.

Components are found, not listed: REWI core is ``core/manifest.yaml`` and every
profile is a ``profiles/<id>/manifest.yaml``. Each manifest sets its
component's id and version; ``config.yaml`` sets only ``BASE_URL``.

Every URL is ``BASE_URL`` + a published path (docs/architecture.md, "Published
paths"). This module holds that mapping in both directions, so nothing else
hardcodes a URL, and so the checks can resolve every ``$ref`` and schema URL
to the files in this repository without touching the network.
"""
import glob
import io
import json
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, 'core')
PROFILES = os.path.join(ROOT, 'profiles')
VOCABULARIES = os.path.join(CORE, 'vocabularies')
VENDOR_DP2 = os.path.join(ROOT, 'vendor', 'datapackage-v2')

DP2_BASE = 'https://datapackage.org/profiles/2.0/'
DP2_PACKAGE = DP2_BASE + 'datapackage.json'
DP2_TABLESCHEMA = DP2_BASE + 'tableschema.json'
DP2_RESOURCE = DP2_BASE + 'dataresource.json'
DRAFT07 = 'http://json-schema.org/draft-07/schema#'

SEMVER = re.compile(r'^[0-9]+\.[0-9]+\.[0-9]+$')
COMPONENT_ID = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
#: Where a manifest resource takes its table schema from.
SCHEMA_FROM = ('core', 'profile', 'none')


def config():
    with open(os.path.join(ROOT, 'config.yaml'), encoding='utf-8') as fh:
        return yaml.safe_load(fh)


CFG = config()
BASE_URL = CFG['BASE_URL']


class Component:
    """REWI core or one profile, read from its ``manifest.yaml``.

    Its published files sit under ``prefix``: ``core/{version}/`` for core,
    ``profiles/{id}/{version}/`` for a profile. Its subdirectories
    ``profile``, ``definitions`` and ``rules`` publish at the prefix itself;
    ``table-schemas`` and ``vocabularies`` under a folder of that name.
    """

    #: subdirectory -> folder under the published prefix ('' = the prefix).
    PUBLISHED_DIRS = (('profile', ''), ('definitions', ''), ('rules', ''),
                      ('table-schemas', 'table-schemas/'),
                      ('vocabularies', 'vocabularies/'))

    def __init__(self, directory, kind):
        self.dir = directory
        self.kind = kind  # 'core' or 'profile'
        self.manifest_path = os.path.join(directory, 'manifest.yaml')
        with open(self.manifest_path, encoding='utf-8') as fh:
            self.manifest = yaml.safe_load(fh) or {}
        self._check_manifest()
        self.id = self.manifest['id']
        self.version = str(self.manifest['version'])
        self.title = self.manifest['title']
        self.description = self.manifest.get('description', '')
        if kind == 'core':
            self.prefix = 'core/{}/'.format(self.version)
        else:
            self.prefix = 'profiles/{}/{}/'.format(self.id, self.version)
        stem = 'rewi-core' if kind == 'core' else self.id
        self.profile_path = os.path.join(directory, 'profile', stem + '-profile.json')
        self.bundle_path = (os.path.join(directory, 'profile', self.id + '-profile.bundled.json')
                            if kind == 'profile' else None)
        defs = self.manifest.get('definitions')
        self.definitions_path = os.path.join(directory, 'definitions', defs) if defs else None
        self.resources = self.manifest.get('resources', [])
        self.package = self.manifest.get('package') or {}

    def _check_manifest(self):
        m, where = self.manifest, os.path.relpath(self.manifest_path, ROOT)

        def bad(message):
            raise SystemExit('{}: {}'.format(where, message))

        for key in ('id', 'version', 'title'):
            if key not in m:
                bad('missing "{}"'.format(key))
        if not COMPONENT_ID.match(str(m['id'])):
            bad('id {!r} must be lower-case words joined by "-"'.format(m['id']))
        if not SEMVER.match(str(m['version'])):
            bad('version {!r} must be MAJOR.MINOR.PATCH (quote it in YAML)'.format(m['version']))
        if self.kind == 'profile' and os.path.basename(self.dir) != m['id']:
            bad('id {!r} must equal its directory name'.format(m['id']))
        if self.kind == 'core' and m['id'] != 'core':
            bad('the core manifest id must be "core"')
        for res in m.get('resources') or []:
            if self.kind == 'core':
                bad('core lists no resources; profiles choose their tables')
            if res.get('schema_from') not in SCHEMA_FROM:
                bad('resource {}: schema_from must be one of {}'.format(res.get('name'), SCHEMA_FROM))
            for key in ('name', 'path', 'required'):
                if key not in res:
                    bad('resource {}: missing "{}"'.format(res.get('name'), key))
        if not isinstance(m.get('package') or {}, dict):
            bad('package must be a mapping (a JSON Schema fragment)')

    # -- files of this component -------------------------------------------

    def subdir(self, name):
        return os.path.join(self.dir, name)

    def table_schemas(self):
        return sorted(glob.glob(os.path.join(self.dir, 'table-schemas', '*.json')))

    def table_schema_path(self, name):
        return os.path.join(self.dir, 'table-schemas', name + '-table-schema.json')

    def rules_files(self):
        return sorted(glob.glob(os.path.join(self.dir, 'rules', '*.yaml')))

    def package_dirs(self, kind):
        """Example and tests/valid packages ('valid'), or tests/invalid."""
        if kind == 'valid':
            dirs = glob.glob(os.path.join(self.dir, 'examples', '*')) + \
                glob.glob(os.path.join(self.dir, 'tests', 'valid', '*'))
        else:
            dirs = glob.glob(os.path.join(self.dir, 'tests', 'invalid', '*'))
        return sorted(d for d in dirs if os.path.isfile(os.path.join(d, 'datapackage.json')))

    def resource_schema_path(self, res):
        """Repository path of a manifest resource's table schema, or None."""
        if res['schema_from'] == 'none':
            return None
        owner = core() if res['schema_from'] == 'core' else self
        return owner.table_schema_path(res['name'])

    def published_dirs(self):
        for sub, folder in self.PUBLISHED_DIRS:
            yield os.path.join(self.dir, sub), self.prefix + folder

    def __repr__(self):
        return '<{} {} {}>'.format(self.kind, self.id, self.version)


_COMPONENTS = None


def components():
    """Core first, then every profile in directory order."""
    global _COMPONENTS
    if _COMPONENTS is None:
        found = [Component(CORE, 'core')]
        for manifest in sorted(glob.glob(os.path.join(PROFILES, '*', 'manifest.yaml'))):
            found.append(Component(os.path.dirname(manifest), 'profile'))
        _COMPONENTS = found
    return _COMPONENTS


def core():
    return components()[0]


def profiles():
    return components()[1:]


def profile(profile_id):
    for comp in profiles():
        if comp.id == profile_id:
            return comp
    raise KeyError(profile_id)


def component_of(path):
    """The component a repository path belongs to, or None."""
    path = os.path.abspath(path)
    for comp in components():
        if path == comp.dir or path.startswith(comp.dir + os.sep):
            return comp
    return None


# -- published paths ------------------------------------------------------------

def _mapping():
    """(repository dir, published prefix) for every published folder."""
    for comp in components():
        yield from comp.published_dirs()


def published_path(repo_path):
    """Published path of a release file, or None if it is not published.
    Bundled profiles are a portal convenience and are not published."""
    repo_path = os.path.abspath(repo_path)
    if repo_path.endswith('.bundled.json'):
        return None
    for directory, prefix in _mapping():
        if os.path.dirname(repo_path) == directory:
            return prefix + os.path.basename(repo_path)
    return None


def url_for(repo_path):
    path = published_path(repo_path)
    if path is None:
        raise ValueError('not a published file: ' + repo_path)
    return BASE_URL + path


def repo_path_for(url):
    """Repository file for a BASE_URL (or Data Package v2) URL, or None."""
    url = url.split('#', 1)[0]
    if url.startswith(DP2_BASE):
        path = os.path.join(VENDOR_DP2, url[len(DP2_BASE):])
        return path if os.path.isfile(path) else None
    if not url.startswith(BASE_URL):
        return None
    published = url[len(BASE_URL):]
    for directory, prefix in _mapping():
        if published.startswith(prefix) and '/' not in published[len(prefix):]:
            candidate = os.path.join(directory, published[len(prefix):])
            if os.path.isfile(candidate) and published_path(candidate) == published:
                return candidate
    return None


def load_json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def dump_json(path, obj):
    """The one JSON style for every written file, so builds are byte-stable."""
    text = json.dumps(obj, indent=2, ensure_ascii=False) + '\n'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


# -- offline resolution -------------------------------------------------------

class OfflineError(LookupError):
    pass


def offline_registry():
    """A ``referencing`` registry that serves BASE_URL and Data Package v2
    URLs from this repository and refuses every other URL."""
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT7

    def retrieve(uri):
        path = repo_path_for(uri)
        if path is None:
            raise OfflineError('refusing to fetch ' + uri)
        return Resource.from_contents(load_json(path), default_specification=DRAFT7)
    return Registry(retrieve=retrieve)


def empty_registry():
    """Every remote ref resolves to ``{}``: what the portal does
    (``_permissive_registry`` in its packages/validation.py)."""
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT7
    return Registry(retrieve=lambda uri: Resource(contents={}, specification=DRAFT7))


def offline_session():
    """A requests session that serves BASE_URL and Data Package v2 URLs from
    this repository and refuses every other URL, for frictionless."""
    import requests
    from requests.adapters import BaseAdapter

    class LocalAdapter(BaseAdapter):
        def send(self, request, **kwargs):
            path = repo_path_for(request.url)
            response = requests.Response()
            response.url = request.url
            response.request = request
            if path is None:
                raise requests.ConnectionError('offline: refusing ' + request.url)
            with open(path, 'rb') as fh:
                content = fh.read()
            # frictionless reads ``response.raw`` (stream=True), requests
            # reads ``_content``: provide both.
            raw = io.BytesIO(content)
            raw.decode_content = False
            response.raw = raw
            response._content = content
            response.status_code = 200
            response.headers['Content-Type'] = 'application/json'
            return response

        def close(self):
            pass

    session = requests.Session()
    adapter = LocalAdapter()
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session
