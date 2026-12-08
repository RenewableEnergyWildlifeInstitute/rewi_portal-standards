"""Run every build step in order: enums, then profiles.

    python scripts/build_all.py           write generated files
    python scripts/build_all.py --check   fail if any generated file is stale

Deferred build steps (Excel templates, data dictionary, release site) are
listed in docs/open-items.md.
"""
import argparse
import json
import os
import sys

import build_enums
import build_profiles
import paths


def build():
    docs = build_enums.build()
    docs.update(build_profiles.build(docs))
    return docs


def stale(docs):
    out = []
    for path, doc in docs.items():
        want = json.dumps(doc, indent=2, ensure_ascii=False) + '\n'
        try:
            with open(path, encoding='utf-8') as fh:
                have = fh.read()
        except FileNotFoundError:
            have = None
        if have != want:
            out.append(os.path.relpath(path, paths.ROOT))
    return out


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
        paths.dump_json(path, doc)
    print('built {} files'.format(len(docs)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
