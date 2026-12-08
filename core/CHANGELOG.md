# REWI core changelog

## 1.0.0 (unreleased)

- First version: shared definitions (contributor, license, project, dateRange, geometry,
  taxon, relatedIdentifier, themes); table schemas `sites`, `site_facilities`, `taxa`;
  core vocabularies; `core-rules.yaml`.
- `vocabularies/sensitive-taxa.csv`: taxa whose exact locations must not be published
  (headers only until REWI scientists fill it). A portal uses it to refuse exact study
  areas for datasets that name one.
- Every vocabulary now lives in `core/vocabularies/`, shared by all profiles: the
  SolSource plot vocabularies moved here from `profiles/solsource-plot/vocabularies/`
  (names and values unchanged).
