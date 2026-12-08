"""Shared paths, URLs and offline resolution for the build and check scripts.

Every URL is ``BASE_URL`` + a published path (docs/architecture.md, "Published
paths"). This module holds that mapping in both directions, so nothing else
hardcodes a URL, and so the checks can resolve every ``$ref`` and schema URL
to the files in this repository without touching the network.
"""
import io
import json
import os

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, 'core')
PLOT = os.path.join(ROOT, 'profiles', 'solsource-plot')
VENDOR_DP2 = os.path.join(ROOT, 'vendor', 'datapackage-v2')

DP2_BASE = 'https://datapackage.org/profiles/2.0/'
DP2_PACKAGE = DP2_BASE + 'datapackage.json'
DP2_TABLESCHEMA = DP2_BASE + 'tableschema.json'
DP2_RESOURCE = DP2_BASE + 'dataresource.json'
DRAFT07 = 'http://json-schema.org/draft-07/schema#'


def config():
    with open(os.path.join(ROOT, 'config.yaml'), encoding='utf-8') as fh:
        return yaml.safe_load(fh)


CFG = config()
BASE_URL = CFG['BASE_URL']
CORE_VERSION = CFG['CORE_VERSION']
PLOT_VERSION = CFG['PLOT_VERSION']

CORE_PREFIX = 'core/{}/'.format(CORE_VERSION)
PLOT_PREFIX = 'profiles/solsource-plot/{}/'.format(PLOT_VERSION)

#: repository directory -> published path prefix (build plan section 10).
#: Each entry: (repo dir, published prefix).
_MAPPING = [
    (os.path.join(CORE, 'profile'), CORE_PREFIX),
    (os.path.join(CORE, 'definitions'), CORE_PREFIX),
    (os.path.join(CORE, 'table-schemas'), CORE_PREFIX + 'table-schemas/'),
    (os.path.join(CORE, 'vocabularies'), CORE_PREFIX + 'vocabularies/'),
    (os.path.join(CORE, 'rules'), CORE_PREFIX + 'rules/'),
    (os.path.join(PLOT, 'profile'), PLOT_PREFIX),
    (os.path.join(PLOT, 'definitions'), PLOT_PREFIX),
    (os.path.join(PLOT, 'table-schemas'), PLOT_PREFIX + 'table-schemas/'),
    (os.path.join(PLOT, 'vocabularies'), PLOT_PREFIX + 'vocabularies/'),
    (os.path.join(PLOT, 'rules'), PLOT_PREFIX + 'rules/'),
]

CORE_PROFILE = os.path.join(CORE, 'profile', 'rewi-core-profile.json')
CORE_DEFINITIONS = os.path.join(CORE, 'definitions', 'rewi-definitions.json')
PLOT_PROFILE = os.path.join(PLOT, 'profile', 'solsource-plot-profile.json')
PLOT_BUNDLE = os.path.join(PLOT, 'profile',
                           'solsource-plot-profile.bundled.json')
PLOT_DEFINITIONS = os.path.join(PLOT, 'definitions', 'plot-definitions.json')
PLOT_MANIFEST = os.path.join(PLOT, 'manifest.yaml')


def published_path(repo_path):
    """Published path of a release file, or None if it is not published.
    The bundled profile is a portal convenience and is not published."""
    repo_path = os.path.abspath(repo_path)
    if repo_path == PLOT_BUNDLE:
        return None
    for directory, prefix in _MAPPING:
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
    for directory, prefix in _MAPPING:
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

