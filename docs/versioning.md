# Versioning

The core and each profile are versioned separately with semantic versions, set in
`config.yaml` and released with tags `core-vX.Y.Z` and `rewi-solar-observational-vX.Y.Z`.

| Change | Version |
| --- | --- |
| Wording, labels, definitions, documentation; a new rule at severity warning | patch |
| New vocabulary value; new optional field or resource; a vocabulary value deprecated | minor |
| Field removed or renamed; type or constraint tightened; new required field or resource; a vocabulary value removed | major |

- A released version folder never changes. Corrections are a new version.
- Vocabulary values are never deleted. A replaced value is marked `deprecated` with
  `replacedBy`; deprecated values still validate.
- The plot profile pins one core version by URL. A core release does not change a
  released plot profile; the plot profile adopts it in its own next release.
- Portals pin a release (a commit or tag) and record it. A portal that locks a dataset to
  a package type needs a new type key for a major release.

## Current state

Nothing has been released. Both components are at 1.0.0 (unreleased), no tags exist, and
there is no release workflow yet (`release-hosting` in [open items](open-items.md)).
Until the first release, consumers pin a full commit SHA. How the REWI data portal pins
and copies the files is in the
[README](../README.md#how-the-rewi-data-portal-uses-this-repository).
