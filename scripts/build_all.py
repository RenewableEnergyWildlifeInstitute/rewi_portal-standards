"""Run every build step in order: enums, profiles, then Excel templates.

    python scripts/build_all.py           write generated files
    python scripts/build_all.py --check   fail if any generated file is stale

Deferred build steps (data dictionary, release site) are listed in
docs/open-items.md.
"""
import argparse
import json
import os
import sys

import build_enums
import build_profiles
import build_templates
import paths


def build():
    """{path: document}; a document is JSON data, or bytes for a workbook."""
    docs = build_enums.build()
    docs.update(build_profiles.build(docs))
    docs.update(build_templates.build(docs))
    return docs


def stale(docs):
    out = []
    for path, doc in docs.items():
        if isinstance(doc, bytes):
            try:
                with open(path, 'rb') as fh:
                    current = build_templates.same_workbook(fh.read(), doc)
            except FileNotFoundError:
                current = False
        else:
            want = json.dumps(doc, indent=2, ensure_ascii=False) + '\n'
            try:
                with open(path, encoding='utf-8') as fh:
                    current = fh.read() == want
            except FileNotFoundError:
                current = False
        if not current:
            out.append(os.path.relpath(path, paths.ROOT))
    return out


def write(path, doc):
    if isinstance(doc, bytes):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as fh:
            fh.write(doc)
    else:
        paths.dump_json(path, doc)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    docs = build()
    if args.check:
        bad = stale(docs)
        for path in bad:
            print('stale generated file: ' + path)
        return 1 if bad else 0
    for path, doc in docs.items():
        write(path, doc)
    print('built {} files'.format(len(docs)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
