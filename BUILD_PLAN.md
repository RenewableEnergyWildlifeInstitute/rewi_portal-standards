# Build plan: REWI portal standards v1.0

> **Historical document.** This is the plan this repository was first built from, kept as a
> record; only this note was added. Parts of it changed during the build, and parts are
> not built yet. Its section 1 instructions and section 2 questions are no longer live.
> For the current state, read:
>
> - [docs/architecture.md](docs/architecture.md), including "Differences from the build plan";
> - [docs/open-items.md](docs/open-items.md) for what is deferred;
> - [README.md](README.md) for the layout and commands.

This plan tells Claude Code how to build the `rewi-portal-standards` repository: the REWI core profile, the SolSource Established Plot profile v1.0.0, their table schemas, vocabularies, rules files, generated files, example, tests and automated checks. It is self-contained and reflects every decision in the review log and repository plan. Export this tab as Markdown and give it to Claude Code as `BUILD_PLAN.md`.

## 1. Instructions for Claude Code

1. Read the whole plan before creating any file.
2. Ask the user every question in section 2 and wait for the answers. Do not guess.
3. Build in the phase order of section 13. Commit at the end of each phase with a message naming the phase.
4. Use only the names and values given here. Anything marked TODO stays a TODO: write `TODO(<topic>)` where it applies and list it in `docs/open-items.md`.
5. Examples and tests use fictional values only: no real people's names, no email outside `example.org`, no EIA plant codes, no coordinates of real study sites.
6. Profiles and definitions describe shape only. Never use `if`, `then`, `else`, `dependencies` or `not`. Use `contains` only to require a named resource. Every other condition belongs in a rules file (section 8).
7. Run the checks in section 9 at the end of every phase and fix failures before continuing.
8. If something cannot be built as written, for example because of a Frictionless limitation, stop and report it rather than working around it.

## 2. Decisions to confirm before starting

Recommended but not yet confirmed by the user (review Q7 and Q12): packages name their profile in `$schema`, and profiles and definitions use JSON Schema draft-07. Confirm both along with the table below.

| Topic | Question for the user | Default if the user says "use defaults" |
| --- | --- | --- |
| Searched area (review Q1) | Use `proportionSearched` (section 6.5) or the earlier `searchedAreaBasis` design? | `proportionSearched` |
| Searched-area method | Record how a reduced area was determined (measured, estimated, GIS)? | No |
| Species groups (review Q11) | Supply the species-group list and membership now? | Create both files with headers only; TODO |
| Keyword themes | Supply the keyword-theme list now? | File with headers only; TODO |
| Repository | GitHub organization and repository name | No default; ask |
| Base URL | Address where releases are published | `https://standards.rewi.org/` |
| Licenses | License for schemas, vocabularies and docs; license for scripts | CC-BY-4.0; MIT |
| Tooling | Build scripts in Python (frictionless-py and CKAN are Python) plus an R smoke test; which Python and frictionless-py versions to pin | Python 3.11 or later; frictionless-py 5.21.x |

## 3. Conventions

- Packages, resources and table schemas follow Data Package v2. Profiles and definitions are JSON Schema draft-07.
- `BASE_URL`, `CORE_VERSION` (1.0.0) and `PLOT_VERSION` (1.0.0) are set once in `config.yaml`; no other file hardcodes them.
- Shared definitions are referenced by absolute versioned URL: `{BASE_URL}core/{CORE_VERSION}/rewi-definitions.json#/definitions/<name>`.
- A `$ref` always stands alone. To tighten a shared definition, wrap it: `{"allOf": [{"$ref": "..."}, {"required": ["taxonRank"]}]}`.
- Code lists live only in vocabulary CSVs. A coded field carries `"rewi:vocabulary": "<file name without .csv>"`; the build writes its `constraints.enum` (or `enum` in a definition) from the CSV, in place.
- Identifier fields use the pattern `^[A-Za-z0-9_.-]+$` unless stated otherwise.
- Datetime fields: type `datetime`, format `%Y-%m-%dT%H:%M:%S%z`, local time with a `±hh:mm` offset (rule R02 rejects `Z`). Date fields: type `date`, `YYYY-MM-DD`.
- Only an empty cell counts as missing.
- Custom field properties: `rewi:vocabulary` (source of a code list), `rewi:sensitive` (withheld from public outputs), `rewi:generalize` (rounded to `coordinatePrecision` before publication).
- `exclusiveMinimum: 0` wherever zero is meaningless: quantities, lengths, areas, capacity.
- Every table schema file starts with `"$schema": "https://datapackage.org/profiles/2.0/tableschema.json"`.

**Portal-neutral only.** Nothing in this repository names a CKAN instance, plugin setting or DataStore resource. CKAN form files are generated in `ckanext-rewi` from a pinned release of this repository; do not create a `ckan/` folder or CKAN build script here.

- **Lowercase project and protocol IDs.** `project.id` and `protocol.id` both use `^[a-z0-9_-]{2,100}$`, so the generated package `name` (`{project.id}-{protocol.id}`) always matches the name pattern `^[a-z0-9._-]+$`, which the core profile checks.
- **File names.** Table schemas are named `<resource>-table-schema.json`.
- **Empty vocabularies.** While a vocabulary CSV has no values (keyword-themes, species-groups), the build writes no `enum` for fields that use it and records a TODO, because an empty `enum` would reject every value.
- **What profiles validate.** Profiles check the `datapackage.json` the portal assembles: the submitter's files plus portal-supplied metadata (rules P01 and P07, and licenses from the CKAN form). A Camtrap DP package passes the core profile once the portal has added these.

## 4. Repository layout

```
rewi-portal-standards/
├── README.md  CONTRIBUTING.md  CITATION.cff  LICENSE  LICENSE-CODE
├── config.yaml                         BASE_URL and versions
├── requirements.txt                    pinned Python dependencies
├── .github/ISSUE_TEMPLATE/             vocabulary value, schema change, bug
├── .github/workflows/                  check.yml, release.yml
├── core/
│   ├── CHANGELOG.md
│   ├── definitions/rewi-definitions.json
│   ├── table-schemas/                  sites, site_facilities, taxa
│   ├── vocabularies/                   section 7
│   ├── rules/core-rules.yaml
│   └── profile/rewi-core-profile.json  generated
├── profiles/solsource-plot/
│   ├── CHANGELOG.md
│   ├── manifest.yaml                   section 6.3
│   ├── definitions/plot-definitions.json
│   ├── table-schemas/
│   ├── vocabularies/
│   ├── rules/plot-rules.yaml
│   ├── profile/solsource-plot-profile.json   generated
│   ├── templates/                      Excel workbooks, generated
│   ├── examples/example-tortoise/
│   ├── tests/valid/  tests/invalid/
│   └── docs/                           user-guide.md; data-dictionary.md (generated)
├── scripts/                            section 9
├── build/                              published site; generated, not committed
└── docs/                               architecture.md, versioning.md, open-items.md
```

Everything marked generated is committed, except `build/`.

## 5. Core specification

### 5.1 Shared definitions: `core/definitions/rewi-definitions.json`

| Definition | Shape |
| --- | --- |
| `contributor` | Object. Required: `title`. Also `givenName`, `familyName`, `email` (format email), `path` (uri; ORCID allowed), `roles` (array of contributor-roles), `role` (string; Data Package v1 spelling, accepted for Camtrap DP), `organization` |
| `license` | Object. Required: `name`, `path` (uri). Also `title`, `scope` (license-scopes) |
| `project` | Object. Required: `id`, `title`, `samplingDesign`. `id` pattern `^[a-z0-9_-]{2,100}$` (CKAN group name); also `acronym`, `description`, `path` (uri), `samplingDesign` (sampling-designs), `individualAnimals` (boolean) |
| `dateRange` | Object. Required: `start`, `end` (format date) |
| `position` | Array of 2–3 numbers: longitude −180 to 180, latitude −90 to 90, optional elevation |
| `linearRing` | Array of at least 4 positions |
| `geometry` | GeoJSON (RFC 7946): `oneOf` Point, MultiPoint, LineString (at least 2 positions), Polygon (array of linear rings), MultiPolygon; each object requires `type` (const) and `coordinates` |
| `taxon` | Object. Required: `scientificName`. Also `taxonID`, `taxonRank` (taxon-ranks), `kingdom`, `phylum`, `class`, `order`, `family`, `genus`, `vernacularNames` (object; keys match `^[a-z]{3}$`, string values) |
| `relatedIdentifier` | Object. Required: `relationType` (relation-types), `relatedIdentifier`, `relatedIdentifierType` (related-identifier-types) |
| `themes` | Array of strings from keyword-themes |

### 5.2 Core profile: `core/profile/rewi-core-profile.json` (generated)

- `allOf`: the Data Package v2 profile `https://datapackage.org/profiles/2.0/datapackage.json`, then the core shape.
- Required: `name`, `title`, `contributors` (at least 1), `licenses` (at least 1), `project`, `spatial`, `temporal`, `taxonomic`, `keywords`, `resources`; and either `$schema` or `profile` (`anyOf` of the two), so Camtrap DP packages pass.
- Property → definition: `contributors` → contributor; `licenses` → license; `project` → project; `spatial` → geometry; `temporal` → dateRange (the property keeps Camtrap DP's name); `taxonomic` → taxon; `themes` → themes; `relatedIdentifiers` → relatedIdentifier.
- Also: `keywords` and `references` (arrays of strings), `coordinatePrecision` (number, exclusiveMinimum 0), `bibliographicCitation`, `description`, `id` (strings), `created` (date-time), `version` (pattern `^[0-9]+[.][0-9]+[.][0-9]+$`).

### 5.3 Core table schemas

**`sites`**: primary key `siteID`.

| Field | Type | Required | Constraints and notes |
| --- | --- | --- | --- |
| siteID | string | yes, unique | ID pattern |
| siteType | string | yes | site-types |
| stateCode | string | yes | `^[A-Z]{2}$` |
| countyFIPS | string | no | `^[0-9]{5}$` |
| ecoregionL2 | string | yes | `^[0-9]{1,2}[.][0-9]$` (CEC Level II) |
| latitude | number | yes | −90 to 90; WGS84; `rewi:generalize` |
| longitude | number | yes | −180 to 180; `rewi:generalize` |
| coordinateUncertainty\_m | number | no | minimum 0 |
| siteComments | string | no | free text |

**`site_facilities`**: primary key `siteID`; foreign key `siteID` → `sites`; unique key (`eiaPlantCode`, `facilityPhase`).

| Field | Type | Required | Constraints and notes |
| --- | --- | --- | --- |
| siteID | string | yes, unique |  |
| eiaStatus | string | yes | eia-status |
| eiaPlantCode | integer | no | 1 to 999999; `rewi:sensitive`; required when assigned (rule R05) |
| facilityPhase | string | yes | ID pattern; EIA-860 generator ID when a phase matches one generator; `1` for a single-phase facility |
| capacityMW\_AC | number | no | exclusiveMinimum 0 |
| projectFootprintArea\_acres | number | no | exclusiveMinimum 0; land directly occupied or enclosed by facility infrastructure (fenced area for solar; pads, roads and other permanent infrastructure for wind) |
| constructionStartDate | date | no |  |
| commercialOperationDate | date | no |  |

**`taxa`**: primary key `scientificName`.

| Field | Type | Required | Constraints and notes |
| --- | --- | --- | --- |
| scientificName | string | yes, unique |  |
| taxonID | string | no | authority identifier, e.g. a GBIF backbone URL |
| taxonRank | string | yes | taxon-ranks |
| kingdom, phylum, class, order, family, genus | string | no |  |
| vernacularName\_eng | string | no | becomes `vernacularNames.eng` in package metadata |
| incidental | boolean | yes | true = outside the protocol's target list; no default |

## 6. SolSource Established Plot profile

### 6.1 Plot definitions: `plot-definitions.json`

| Definition | Shape |
| --- | --- |
| `protocol` | Object. Required: `id` (pattern ^\[a-z0-9\_-\]{2,100}$), `observationSource` (observation-sources), `observationAreaType` (area-types), `detectionFilter` (detection-filters), `baitType` (bait-types), `targetTaxaComplete` (boolean). Also `methodReference` (uri) |

### 6.2 Plot profile: `solsource-plot-profile.json` (generated)

`allOf` of three parts:

1. The Data Package v2 profile.
2. The core profile, by versioned URL.
3. The plot shape:
   - `$schema` is const: the plot profile's own published URL.
   - Required: `protocol`, `targetTaxonomic` (at least 1 item).
   - `contributors` items: contributor plus required `roles` (the v2 spelling).
   - `taxonomic` and `targetTaxonomic` items: taxon plus required `taxonRank`.
   - `project`: project plus required `individualAnimals`.
   - `resources` items: `oneOf` with one entry per manifest resource, fixing `name`, `path` and `schema` (the table schema URL; for `sampling_location_geometries`, `format` is `geojson` instead).
   - Required resources via `contains`: `sites`, `taxa`, `sampling_locations`, `surveys`, `observations`.

### 6.3 Resources: `manifest.yaml`

| Resource | File | Table schema from | Required |
| --- | --- | --- | --- |
| sites | sites.csv | core | yes |
| site\_facilities | site\_facilities.csv | core | no; rule D03 |
| taxa | taxa.csv | core | yes |
| sampling locations | sampling_locations.csv | plot | yes |
| sampling location\_groups | sampling location\_groups.csv | plot | no |
| sampling location\_habitats | sampling location\_habitats.csv | plot | no |
| sampling location\_facilities | sampling location\_facilities.csv | plot | no |
| sampling location\_management | sampling location\_management.csv | plot | no |
| surveys | surveys.csv | plot | yes |
| survey\_covariates | survey\_covariates.csv | plot | no |
| observations | observations.csv | plot | yes; header only when nothing was detected |
| opportunistic\_observations | opportunistic\_observations.csv | plot | no |
| sampling location\_geometries | sampling location\_geometries.geojson | none (section 6.6) | no |

### 6.4 Sampling location tables

Foreign keys name resources, so `sampling_locations.siteID` → `sites` works although `sites` is a core schema.

**`sampling_locations`**: primary key `samplingLocationID`; foreign keys `siteID` → `sites`; `parentSamplingLocationID` → `samplingLocationID` (self-reference, no `resource` key).

| Field | Type | Required | Constraints and notes |
| --- | --- | --- | --- |
| samplingLocationID | string | yes, unique | ID pattern |
| siteID | string | yes |  |
| parentSamplingLocationID | string | no | nested plots; same site (rule D07) |
| latitude | number | yes | −90 to 90; `rewi:generalize` |
| longitude | number | yes | −180 to 180; `rewi:generalize` |
| coordinateUncertainty\_m | number | no | minimum 0 |
| facilityElement | string | yes | facility-elements |
| historicalLandUse | string | no | historical-land-uses |
| establishedDate | date | no |  |
| length\_m, width\_m, radius\_m | number | no | exclusiveMinimum 0; requirement depends on area type (rule D06) |
| truncationDistance\_m | number | no | exclusiveMinimum 0 |
| shape | string | no | shapes |
| designArea\_m2 | number | no | exclusiveMinimum 0; nominal area of the design; blank for distance-based units |

**`sampling_location_groups`**: primary key (`samplingLocationID`, `groupType`); foreign key `samplingLocationID` → `sampling_locations`. Fields: `samplingLocationID` (string, required), `groupType` (required; group-types), `groupID` (required; ID pattern).

**`sampling_location_habitats`**: primary key (`samplingLocationID`, `habitatClass`); unique key (`samplingLocationID`, `rank`); foreign key `samplingLocationID` → `sampling_locations`. Fields: `samplingLocationID` (required), `habitatClass` (required; habitat-classes), `rank` (integer, required, 1 to 3), `percentCover` (number, 0 to 100).

**`sampling_location_facilities`**: primary key `samplingLocationID`; foreign key `samplingLocationID` → `sampling_locations`. Fields: `samplingLocationID` (required, unique), `trackingType` (tracking-types), `panelDensity` (number, 0 to 1), `plantingContext` (planting-contexts), `graded` (boolean).

**`sampling_location_management`**: primary key (`samplingLocationID`, `validFrom`); foreign key `samplingLocationID` → `sampling_locations`. Fields: `samplingLocationID` (required), `validFrom` (date, required), `validTo` (date; blank means still in effect), `managementRegime` (required; management-regimes), `seedMixType` (required; seed-mix-types).

### 6.5 Survey and observation tables

**`surveys`**: primary key `surveyID`; unique key (`samplingLocationID`, `eventStart`); foreign key `samplingLocationID` → `sampling_locations`.

| Field | Type | Required | Constraints and notes |
| --- | --- | --- | --- |
| surveyID | string | yes, unique | ID pattern |
| samplingLocationID | string | yes |  |
| eventStart | datetime | yes | local time with offset |
| eventEnd | datetime | yes | local time with offset |
| surveyStatus | string | yes | survey-statuses |
| detectionsRecorded | boolean | yes | false affirms a zero-detection survey |
| primaryObserverID | string | yes | ID pattern; an observer code, never a name |
| secondaryObserverIDs | string | no | `^[A-Za-z0-9_.-]+(;[A-Za-z0-9_.-]+)*$` |
| proportionSearched | number | no | 0 to 1; share of the designed unit covered (area for plots, length for transects, circle for points); required unless the area type is variableAreaPlot (rule D14) |
| searchedArea\_m2 | number | no | exclusiveMinimum 0; for variableAreaPlot only (rule D14) |
| areaReductionReason | string | no | area-reduction-reasons; required when `proportionSearched` < 1 (rule R12) |
| surveyComments | string | no | free text |

If the user keeps the earlier searched-area design instead: replace `proportionSearched` with `searchedAreaBasis` (required; searched-area-bases), make `searchedArea_m2` required unless the basis is `asDesigned` or `notApplicable`, and restore rule D15 (`searchedArea_m2` ≤ 1.05 × `designArea_m2`, warning).

**`survey_covariates`**: primary key (`surveyID`, `variable`, `statistic`, `source`); foreign key `surveyID` → `surveys`. Fields, all required: `surveyID`, `variable` (covariate-variables), `statistic` (covariate-statistics), `value` (number), `unit` (covariate-units), `source` (covariate-sources).

**`observations`**: primary key `observationID`; foreign keys `surveyID` → `surveys`, `scientificName` → `taxa`.

| Field | Type | Required | Constraints and notes |
| --- | --- | --- | --- |
| observationID | string | yes, unique | ID pattern |
| surveyID | string | yes |  |
| scientificName | string | yes |  |
| observationType | string | yes | observation-types |
| quantity | number | yes | exclusiveMinimum 0 |
| quantityType | string | yes | quantity-types |
| individualID | string | no | ID pattern |
| lifeStage | string | no | life-stages; `unknown` = looked but could not tell; blank = not recorded |
| sex | string | no | sexes; same convention |
| behavior | string | no | behaviors |
| distance\_m | number | no | minimum 0; perpendicular distance from the transect line, or distance from the point; bin midpoint for binned data |
| distanceUncertainty\_m | number | no | minimum 0; half-width of the bin for `interval` |
| distanceUncertaintyType | string | no | distance-uncertainty-types |
| detectionIntervalStart\_s | integer | no | minimum 0; seconds after `eventStart`; timed-removal protocols |
| detectionIntervalEnd\_s | integer | no | minimum 1 |
| detectedByPrimary | boolean | no | double-observer packages only |
| detectedBySecondary | boolean | no | double-observer packages only |
| observationComments | string | no | free text |

**`opportunistic_observations`**: sightings made when no survey was being carried out. Primary key `opportunisticID`; foreign keys `siteID` → `sites`, `samplingLocationID` → `sampling_locations`, `scientificName` → `taxa`.

| Field | Type | Required | Constraints and notes |
| --- | --- | --- | --- |
| opportunisticID | string | yes, unique | ID pattern |
| siteID | string | yes |  |
| samplingLocationID | string | no | when the sighting was at an established sampling location |
| eventDate | datetime | yes | local time with offset |
| latitude, longitude | number | no | ranges as in `sites`; `rewi:generalize` |
| coordinateUncertainty\_m | number | no | minimum 0 |
| scientificName | string | yes |  |
| observationType | string | yes | observation-types |
| quantity | number | yes | exclusiveMinimum 0 |
| quantityType | string | yes | quantity-types |
| lifeStage | string | no | life-stages |
| sex | string | no | sexes |
| observerID | string | no | ID pattern |
| opportunisticComments | string | no | free text |

### 6.6 `sampling_location_geometries`

- One GeoJSON FeatureCollection following RFC 7946 (WGS84, longitude first) in `sampling_location_geometries.geojson`. The resource entry has `format: geojson`, `mediatype: application/geo+json` and no table schema.
- Each feature has `properties.samplingLocationID` and a geometry valid against the shared `geometry` definition.
- Uploads are GeoJSON only; every other check is rule D30.
- TODO(frictionless): confirm that frictionless-py validates a package containing this non-tabular resource without error.

## 7. Vocabularies

Every vocabulary CSV has the columns `value`, `label`, `definition`, `status` (active or deprecated), `addedInVersion`, `replacedBy`, `uri`, plus any extra column noted below. All values start as `active` in `1.0.0`. Write `label` as a readable form of the value. Write `definition` only where this plan makes the meaning clear; otherwise enter `TODO(definition)`.

### 7.1 Core: `core/vocabularies/`

| File | Values |
| --- | --- |
| site-types | solarFacility, windFacility, restoredHabitat, protectedNaturalArea, agriculturalLand, pasture, transmission |
| eia-status | assigned, notYetAssigned, notReported |
| taxon-ranks | kingdom, phylum, class, order, family, genus, species, subspecies |
| contributor-roles | contact, principalInvestigator, rightsHolder, publisher, contributor |
| sampling-designs | simpleRandom, systematicRandom, clusteredRandom, experimental, targeted, opportunistic |
| relation-types | IsPartOf, HasPart, IsSupplementTo, IsSupplementedBy, IsDerivedFrom, IsSourceOf, IsNewVersionOf, IsPreviousVersionOf, References, IsReferencedBy, Cites, IsCitedBy |
| related-identifier-types | DOI, URL, Handle, ARK |
| license-scopes | data |
| keyword-themes | TODO(themes): headers only until the user supplies the list |
| species-groups | Columns `conceptID`, `prefLabel`, `broader`, `definition`. TODO(species-groups) |
| species-group-members | Columns `conceptID`, `taxonRank`, `scientificName`. TODO(species-groups) |

### 7.2 Plot: `profiles/solsource-plot/vocabularies/`

| File | Values |
| --- | --- |
| observation-sources | timedObservationSurvey, timedRemovalSurvey, distanceSamplingSurvey, pointLineInterceptSurvey, callbackSurvey, doubleObserverSurvey, captureMarkRecaptureSurvey, driftFencePitfallTrap |
| area-types (extra column `group`) | fixedAreaPlot (fixedBoundary), variableAreaPlot (boundarySetEachVisit), fixedWidthTransect (fixedBoundary), variableWidthTransect (distanceBased), meanderingTransect (fixedBoundary), fixedRadiusPoint (fixedBoundary), variableRadiusPoint (distanceBased) |
| detection-filters | allDetections, firstDetectionOnly, detectionNondetection |
| bait-types | none, scentPredator, scentPrey, scentConspecific, food, visual, auditory |
| facility-elements | pvArray, genTie, fence, road, building, otherInfrastructure, notOnFacility |
| historical-land-uses | rowCrop, hayfield, pasture, oldField, prairie, shrubland, woodland, desert, developed, unknown |
| group-types | block, pair, cluster |
| habitat-classes | prairie, woodland, riparian, agriculture, bareGround, panelRows, shrubland, managedHerbaceous, desert, openWater |
| tracking-types | fixedAxis, singleAxisTracking, dualAxisTracking, parabolicTrough, powerTower |
| planting-contexts | restorationArea, habitatSetAside, voluntaryPollinatorPlanting, requiredPollinatorPlantingOrdinance, requiredPollinatorPlantingScorecard, lowGrowingGrassOperations, lowGrowingGrassTravel, stormwaterSettlingArea, drainageDitch, vegetatedWetland, woodyPlanting, bareGround |
| management-regimes | mown, grazed, hayed, rowCropped, nativeManaged, minimalManagement, hardSurface |
| seed-mix-types | native, nonNative, mixed, notSeeded |
| shapes | rectangle, circle, irregular |
| survey-statuses | completed, partial, aborted |
| area-reduction-reasons | inaccessible, inundated, vegetationObstruction, infrastructure, safety |
| covariate-variables (extra column `unit`) | skyCover (okta), windSpeed (m/s), airTemperature (degC), relativeHumidity (percent), wetBulbTemperatureSun (degC), wetBulbTemperatureShade (degC) |
| covariate-statistics | mean, minimum, maximum, instantaneous |
| covariate-units | okta, m/s, degC, percent |
| covariate-sources | inSituMeasurement, onSiteWeatherStation, nearestExternalStation, idwInterpolation, griddedProduct, microclimaticDownscaling |
| observation-types | individual, habitatFeature, tracks, scat, sign, call, featherSpot |
| quantity-types | individuals, featureCount, percentCover, interceptHits, presence |
| life-stages | adult, subadult, juvenile, unknown |
| sexes | female, male, unknown |
| behaviors | foraging, resting, moving, flying, vocalizing, basking, burrowing, nectaring. TODO(behaviors): starter list, confirm with the user |
| distance-uncertainty-types | interval, measurementError |
| searched-area-bases | Only if the earlier searched-area design is kept: asDesigned, fieldMeasured, fieldEstimated, gisDerived, notApplicable |

## 8. Rules files

Rules files describe every condition the schemas cannot express. In this build they are documentation and the map for tests; the `rewi-validator` plugin that executes them is a later phase. Keep rule IDs stable: removed rules stay in the file with `status: removed`.

Each entry has `id`, `title`, `layer` (row, dataset, package or portal), `severity` (error, warning or behavior), `applies_to`, `description`, `message` (plain language for data-entry staff, naming file, row, column and fix), `source` (review reference) and `status`:

```yaml
- id: R05
  title: EIA plant code matches its status
  layer: row
  severity: error
  applies_to: [site_facilities]
  description: eiaPlantCode is filled in if and only if eiaStatus is assigned.
  message: "site_facilities.csv, row {row}: fill in eiaPlantCode when eiaStatus is 'assigned', otherwise leave it blank."
  source: B-01
  status: active
```

### 8.1 `core/rules/core-rules.yaml`

| ID | Layer | Severity | Rule |
| --- | --- | --- | --- |
| M01 | package | error | At least one contributor has `contact` in `roles` (or `role`) and an email address |
| M02 | package | error | A contributor with `givenName` also has `familyName`, and the reverse |
| M03 | package | error | The package's profile matches its CKAN dataset type |
| R05 | row | error | `eiaPlantCode` filled in if and only if `eiaStatus` = assigned |
| R06 | row | error | `constructionStartDate` ≤ `commercialOperationDate` |
| D03 | dataset | error | Every site with an energy-facility `siteType` (solarFacility, windFacility) has one `site_facilities` row; no other site has one |
| D05 | dataset | error | `eiaPlantCode` exists in the pinned EIA plant list (EIA-860 plus EIA-860M), and its technology matches `siteType` |
| D22a | dataset | error | Site coordinates fall inside the state's bounding box |
| D24 | dataset | warning | Each `taxa` name is found in the pinned taxonomic backbone at its stated rank |
| P01 | portal | behavior | Derive `temporal`, `spatial` (after P02), `taxonomic`, `targetTaxonomic` (taxa with incidental = false), `individualAnimals`, `keywords` (derived terms plus theme labels), `name` (`{project.id}-{protocol.id}`) and `bibliographicCitation` (from familyName and givenName); self-test each against the files |
| P02 | portal | error | Round `rewi:generalize` fields and `sampling_location_geometries` to `coordinatePrecision` before publishing or deriving `spatial`; coarser for listed species |
| P03 | portal | error | Withhold `rewi:sensitive` fields from public outputs |
| P04 | portal | behavior | Pin every reference list and record its version for each upload |
| P05 | portal | behavior | Errors block publication; warnings publish with a visible flag |
| P06 | portal | behavior | Every message names the file, row, column, rule and fix in plain language |
| P07 | portal | error | `project.id` names an existing CKAN project group; the portal fills `project` title, description, path and samplingDesign from it |
| P08 | portal | behavior | Look up conservation status by `scientificName` from pinned lists |

### 8.2 `profiles/solsource-plot/rules/plot-rules.yaml`

| ID | Layer | Severity | Rule |
| --- | --- | --- | --- |
| R01 | row | error | `quantity` fits `quantityType` in both observation tables: whole number for individuals, featureCount and interceptHits; at most 100 for percentCover; exactly 1 for presence |
| R02 | row | error | `eventStart`, `eventEnd` and `eventDate` end in `±hh:mm`, not `Z` |
| R03 | row | error | `eventStart` is before `eventEnd` |
| R04 | row | error / warning | No `eventStart` or `eventDate` after the upload date (error); dates before 1980 flagged (warning) |
| R07 | row | error | `designArea_m2` equals length × width or πr² within 1% where those fields are given |
| R08 | row | error | `distanceUncertainty_m` and `distanceUncertaintyType` both filled or both blank, and need `distance_m`; for `interval`, `distance_m` − `distanceUncertainty_m` ≥ 0 |
| R09 | row | error | `quantityType` = individuals is not used with tracks, scat, sign or featherSpot |
| R10 | row | error | Covariate `unit` matches its variable's unit; skyCover whole number 0–8; windSpeed 0–60; temperatures −40 to 60; relativeHumidity 0–100 |
| R11 | row | warning | `detectionsRecorded` = false while `surveyStatus` is not completed |
| R12 | row | error | `areaReductionReason` filled in when `proportionSearched` < 1 |
| R13 | row | error | `primaryObserverID` does not also appear in `secondaryObserverIDs` |
| D04 | dataset | warning | `eiaStatus` = notYetAssigned while `commercialOperationDate` is before the first survey |
| D06 | dataset | error | Sampling location geometry fields are filled or blank as the area type requires (table 8.3) |
| D07 | dataset | error | A parent sampling location is on the same site; parent links form no cycle |
| D08 | dataset | error | `sampling_location_facilities` rows only for sampling locations on energy-facility sites with `facilityElement` ≠ notOnFacility |
| D09 | dataset | error | Management periods for one sampling location do not overlap; `validFrom` ≤ `validTo` |
| D10 | dataset | error | Habitat `percentCover` for one sampling location sums to 100 or less |
| D11 | dataset | warning | The UTC offset is one the site's state uses on that date |
| D13 | dataset | error | `detectionsRecorded` = true if and only if the survey has at least one observation |
| D14 | dataset | error | `proportionSearched` required unless the area type is variableAreaPlot; `searchedArea_m2` required for variableAreaPlot and blank otherwise |
| D16 | dataset | error | In doubleObserverSurvey packages, `secondaryObserverIDs` holds exactly one code on every survey |
| D17 | dataset | error | `detectionFilter` = detectionNondetection means every observation is presence |
| D18 | dataset | error | `detectionFilter` = firstDetectionOnly means an `individualID` appears at most once per survey |
| D19 | dataset | error | `distance_m` required for distance-based area types; optional for fixedWidthTransect and fixedRadiusPoint; blank for plots and meandering transects |
| D20 | dataset | warning | `distance_m` − `distanceUncertainty_m` ≤ the sampling location's `truncationDistance_m` |
| D21 | dataset | error | Detection interval fields both filled or both blank; start < end; end ≤ survey length in seconds; required for timedRemovalSurvey |
| D22b | dataset | warning | A sampling location more than 5 km from its site centroid |
| D23 | dataset | warning | Survey length within a configurable range per `observationSource` |
| D25 | dataset | warning | One `individualID` keeps one `scientificName` and one `sex` across the package |
| D26 | dataset | warning | Observation rows identical except for `observationID` |
| D27 | dataset | warning | Within a survey, `interval` distances line up on consistent bin edges |
| D28a | dataset | warning | Every taxon with incidental = true appears in `observations` or `opportunistic_observations` |
| D28b | dataset | warning | When a non-incidental taxon above species rank exists, each observed non-incidental species falls under one of them by classification |
| D29 | dataset | error | In doubleObserverSurvey packages, every observation has `detectedByPrimary` or `detectedBySecondary` true; other packages leave both blank |
| D30 | dataset | error / warning | `sampling_location_geometries`: valid RFC 7946; no `crs` member other than WGS84; every `samplingLocationID` exists; geometry type fits the area-type group (lines for transects, polygons for plots, points for points); polygon rings close (errors). Each shape lies near its sampling location's coordinates (warning) |

Removed, kept with `status: removed`: D01 and D02 (covered by Frictionless package validation; restore D02 if `uniqueKeys` proves unenforced), D12 (visit order), D15 (replaced by the 0–1 range on `proportionSearched`), D28 (split into D28a and D28b).

**Depends on review Q1.** R12, D14 and the removal of D15 assume `proportionSearched`. If the user keeps the earlier searched-area design, drop R12, rewrite D14 as section 6.5 describes, and restore D15.

### 8.3 Geometry fields by area type (rule D06)

| Field | fixedWidthTransect | variableWidthTransect | meanderingTransect | fixedRadiusPoint | variableRadiusPoint | fixedAreaPlot | variableAreaPlot |
| --- | --- | --- | --- | --- | --- | --- | --- |
| length\_m | required | required | optional | blank | blank | optional | blank |
| width\_m | required | blank | blank | blank | blank | optional | blank |
| radius\_m | blank | blank | blank | required | blank | blank | blank |
| truncationDistance\_m | blank | required | blank | optional | optional | blank | blank |
| shape | blank | blank | blank | blank | blank | required | optional |
| designArea\_m2 | required | blank | required | required | blank | required | blank |

## 9. Build tooling and checks

Python, with versions pinned in `requirements.txt`: frictionless-py, jsonschema, openpyxl, PyYAML.

| Script | What it does |
| --- | --- |
| `scripts/build_enums.py` | Writes `constraints.enum` and definition `enum`s from the vocabulary CSVs, in place |
| `scripts/build_profiles.py` | Assembles the core and plot profiles from definitions, manifest and `config.yaml` |
| `scripts/build_templates.py` | Writes three Excel workbooks, one per area-type group (section 9.1) |
| `scripts/build_docs.py` | Writes `data-dictionary.md` for each profile from its schemas and vocabularies |
| `scripts/build_site.py` | Copies release files into `build/` using the path mapping in section 10 |
| `scripts/check.py` | Runs the checks below |
| `scripts/build_all.py` | Runs everything above in order |

### 9.1 Excel templates

- One sheet per CSV resource, named exactly as the resource, with one header row of field names.
- A `Lookups` sheet with each vocabulary's codes as a named range; coded columns use dropdown validation from those ranges.
- Date and datetime columns are formatted as Text so Excel cannot convert them.
- Columns that rules D06, D14 and D19 forbid for the workbook's area-type group are hidden; required columns are marked in an `Instructions` sheet.
- No package-metadata sheet: that metadata is entered in the CKAN form.

### 9.2 Checks (`scripts/check.py`, run on every pull request)

1. Every JSON file parses; profiles and definitions validate as draft-07; table schemas validate against the Data Package v2 Table Schema profile.
2. Generated files equal a fresh build.
3. Profiles and definitions contain no `if`, `then`, `else`, `dependencies` or `not`; `contains` appears only for required resources; no keyword sits beside a `$ref`.
4. Every `$ref` and schema URL resolves inside `build/`. Serve `build/` locally and inject a frictionless HTTP session that maps `BASE_URL` to it.
5. Vocabulary CSVs have the required columns and no duplicate values; no value in the last release is missing now.
6. `frictionless validate`, with the pinned frictionless-py and the same session, passes every package in `examples/` and `tests/valid/`.
7. Every package in `tests/invalid/` fails with the error named in its `expected.yaml`.
8. Examples and tests contain no email outside `example.org` and no `eiaPlantCode` value.
9. Released version folders are unchanged.
10. Optional: R smoke test reading each example with the R frictionless package (v2.0.1 or later).

## 10. Release

`release.yml` runs on tags `core-vX.Y.Z` and `solsource-plot-vX.Y.Z`: build, then publish that component's files to GitHub Pages at the published paths below. It fails if the version folder already exists. Zenodo archiving is set up by the user: TODO(zenodo).

Every URL in a profile or package is `BASE_URL` followed by a published path from this table (`{v}` is the component's version):

| Repository path | Published path |
| --- | --- |
| `core/profile/rewi-core-profile.json` | `core/{v}/rewi-core-profile.json` |
| `core/definitions/rewi-definitions.json` | `core/{v}/rewi-definitions.json` |
| `core/table-schemas/<resource>-table-schema.json` | `core/{v}/table-schemas/<resource>-table-schema.json` |
| `core/vocabularies/<name>.csv` | `core/{v}/vocabularies/<name>.csv` |
| `core/rules/core-rules.yaml` | `core/{v}/rules/core-rules.yaml` |
| `profiles/solsource-plot/profile/solsource-plot-profile.json` | `profiles/solsource-plot/{v}/solsource-plot-profile.json` |
| `profiles/solsource-plot/definitions/plot-definitions.json` | `profiles/solsource-plot/{v}/plot-definitions.json` |
| `profiles/solsource-plot/table-schemas/<resource>-table-schema.json` | `profiles/solsource-plot/{v}/table-schemas/<resource>-table-schema.json` |
| `profiles/solsource-plot/vocabularies/<name>.csv` | `profiles/solsource-plot/{v}/vocabularies/<name>.csv` |
| `profiles/solsource-plot/rules/plot-rules.yaml` | `profiles/solsource-plot/{v}/rules/plot-rules.yaml` |

## 11. Example and tests

`examples/example-tortoise/` is a fictional pre-construction desert tortoise survey: one site, one variable-width transect, one double-observer survey. In `datapackage.json`:

- `$schema`: the plot profile URL; `name`: `example-study-tortoise-transects`
- `contributors`: one entry: title "Example Contact", givenName "Example", familyName "Contact", email `contact@example.org`, roles \["contact"\], organization "Example Organization"
- `project`: id `example-study`, title "Example Study", samplingDesign experimental, individualAnimals true
- `protocol`: id `tortoise-transects`, doubleObserverSurvey, variableWidthTransect, allDetections, bait none, targetTaxaComplete true
- `coordinatePrecision` 0.01; the derived properties filled in as the portal would (rule P01); `resources` from the manifest

Also include the core profile's other required properties: `title` "Example Study: desert tortoise transects", `licenses` (CC-BY-4.0, path `https://creativecommons.org/licenses/by/4.0/`, scope data), `created`, and `version` 1.0.0.

```csv
# sites.csv
siteID,siteType,stateCode,countyFIPS,ecoregionL2,latitude,longitude,coordinateUncertainty_m,siteComments
SITE-A,solarFacility,CA,06071,10.2,35.0012,-115.0034,50,Fictional site for testing

# site_facilities.csv
siteID,eiaStatus,eiaPlantCode,facilityPhase,capacityMW_AC,projectFootprintArea_acres,constructionStartDate,commercialOperationDate
SITE-A,notYetAssigned,,1,,,,

# sampling_locations.csv
samplingLocationID,siteID,parentSamplingLocationID,latitude,longitude,coordinateUncertainty_m,facilityElement,historicalLandUse,establishedDate,length_m,width_m,radius_m,truncationDistance_m,shape,designArea_m2
LOC-T01,SITE-A,,35.0021,-115.0040,5,pvArray,desert,2023-02-15,250,,,10,,

# surveys.csv
surveyID,samplingLocationID,eventStart,eventEnd,surveyStatus,detectionsRecorded,primaryObserverID,secondaryObserverIDs,proportionSearched,searchedArea_m2,areaReductionReason,surveyComments
SURV-001,LOC-T01,2023-03-02T07:30:00-08:00,2023-03-02T07:45:00-08:00,completed,true,TECH-01,TECH-02,1,,,

# survey_covariates.csv
surveyID,variable,statistic,value,unit,source
SURV-001,skyCover,mean,0,okta,inSituMeasurement
SURV-001,windSpeed,mean,2.2,m/s,inSituMeasurement

# taxa.csv
scientificName,taxonID,taxonRank,kingdom,phylum,class,order,family,genus,vernacularName_eng,incidental
Gopherus agassizii,,species,Animalia,Chordata,Reptilia,Testudines,Testudinidae,Gopherus,Mojave desert tortoise,false

# observations.csv
observationID,surveyID,scientificName,observationType,quantity,quantityType,individualID,lifeStage,sex,behavior,distance_m,distanceUncertainty_m,distanceUncertaintyType,detectionIntervalStart_s,detectionIntervalEnd_s,detectedByPrimary,detectedBySecondary,observationComments
OBS-0001,SURV-001,Gopherus agassizii,individual,1,individuals,IND-001,adult,male,,0,,,,,true,true,
OBS-0002,SURV-001,Gopherus agassizii,sign,1,featureCount,,,,,1.25,,,,,true,false,Burrow without tortoise
```

**Tests**

- `tests/valid/`: the example, plus one minimal package for each other area-type group: a fixed-area vegetation plot using percentCover, and a variable-area plot using `searchedArea_m2`.
- `tests/invalid/`: one folder per schema-level failure, named after the field and problem (for example quantity-zero), holding a minimal package and `expected.yaml` naming the error and field. At least: zero `quantity`; unknown `siteType` code; duplicate (`samplingLocationID`, `eventStart`); duplicate (`eiaPlantCode`, `facilityPhase`); orphan `surveyID`; orphan `parentSamplingLocationID`; `project.id` with capitals; missing required resource; `secondaryObserverIDs` containing a space; contributor using `role` instead of `roles`.
- Tests for rules-file rules wait for the `rewi-validator` phase.

## 12. User guide topics (`docs/user-guide.md`)

- What goes in `observations` versus `opportunistic_observations`, including a sighting outside a plot boundary during a survey (opportunistic) versus on a distance-sampled transect or point (observations, with its distance).
- `incidental` describes a taxon outside the target list, not an off-protocol sighting.
- `distance_m`: perpendicular distance from the line on transects, distance from the point on points; bin midpoint plus half-width uncertainty for binned data.
- Detection interval fields serve timed-removal models.
- `proportionSearched` by unit type; `searchedArea_m2` for variable-area plots.
- Times are local with a UTC offset, never `Z`; keep date columns formatted as Text in Excel.
- `unknown` means looked but could not tell; blank means not recorded.
- Observer fields hold codes, never names.
- `facilityPhase`: use the EIA-860 generator ID when a phase matches one generator.
- Project footprint versus project boundary for wind facilities.
- Exporting WGS84 GeoJSON from QGIS and ArcGIS for `sampling_location_geometries`.
- How to request a new keyword theme or vocabulary value.

## 13. Phases and definition of done

1. **Skeleton:** layout, `config.yaml`, licenses, README stubs, `requirements.txt`, workflow files.
2. **Vocabularies:** every CSV in section 7.
3. **Core:** definitions, table schemas, `core-rules.yaml`.
4. **Plot:** definitions, manifest, table schemas, `plot-rules.yaml`, `user-guide.md`.
5. **Build:** the scripts in section 9 and every generated file.
6. **Example and tests:** section 11.
7. **Checks and release:** `check.yml` and `release.yml`; a dry-run release into `build/`.

Done when every check passes, generated files are current and committed, `docs/open-items.md` lists every TODO, no profile contains a condition, and the example validates with the pinned frictionless-py.

**Later, outside this build:** the `rewi-validator` plugin that executes the rules files; `ckanext-rewi`, which generates the CKAN form files (scheming presets and dataset types) from a pinned release of this repository and holds every portal-specific setting; the Camtrap DP supplement, movement and fatality profiles; SKOS output for species groups; and the remaining Frictionless checks from the repository plan (a package carrying both `profile` and `$schema`; relative `$ref` from local files; the ckanext-validation version).
