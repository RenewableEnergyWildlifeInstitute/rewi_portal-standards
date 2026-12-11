# REWI core changelog

## 1.0.0 (unreleased)

- First version: shared definitions (contributor, license, project, dateRange, geometry,
  taxon, relatedIdentifier, themes); table schemas `sites`, `site_facilities`, `taxa`;
  core vocabularies; `core-rules.yaml`.
- `vocabularies/sensitive-taxa.csv`: taxa whose exact locations must not be published
  (headers only until REWI scientists fill it). A portal uses it to refuse exact study
  areas for datasets that name one.
- Field documentation for data entry: every field of `sites`, `site_facilities` and
  `taxa` has a description (what it is, how to record it, when to leave it blank, the
  rules that apply), and every measured field states its unit in the new field property
  `"rewi:unit"` (`m`, `acres`, `MW AC`, `decimal degrees (WGS84)`). `check.py` requires
  `rewi:unit` on number fields and on fields whose names carry a unit suffix. Vocabulary
  definitions filled in where the meaning is clear; the rest are listed in
  `docs/open-items.md`. No field names, types or constraints changed.
- Every vocabulary now lives in `core/vocabularies/`, shared by all profiles: the
  plot profile vocabularies moved here from the profile's `vocabularies/` folder
  (names and values unchanged).
- Vocabularies: every `TODO(definition)` is filled. `management-regimes` is replaced by
  `management-methods` (`mown`, `hayed`, `grazed`, `rowCropped`, `prescribedFire`,
  `herbicide`, `none`, `hardSurface`); `covariate-variables` replaces the wet-bulb
  variables with `globeTemperatureUnderPanels` and `globeTemperatureBetweenRows`;
  `habitat-classes` has twelve classes with NLCD-style criteria, in the order to check
  them (`riverine` and `wetland` added); `historical-land-uses` gains `wetland`,
  `riparian` and `openWater`; `group-types` and `planting-contexts` are defined.
- `site_facilities.capacityMW_AC` and `projectFootprintArea_acres` describe the phase the
  row covers; `coordinateUncertainty_m` is the accuracy of the point only (descriptions
  only).
- `build_enums.py`: a field with `"rewi:separator"` gets a `pattern` of separator-joined
  vocabulary values instead of an `enum`.
- The plot profile was renamed from "SolSource Established Plot" (`solsource-plot`) to
  "REWI Solar Observational" (`rewi-solar-observational`) before its first release; core
  files are unchanged except for text that names the profile.
