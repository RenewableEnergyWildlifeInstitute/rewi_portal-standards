# Crosswalk: REWI and Camtrap DP

How REWI packages map to [Camtrap DP](https://camtrap-dp.tdwg.org/) and where the two
differ. This covers sampling locations (Camtrap DP: locations), deployments, package metadata, and every field of REWI Camera Trap.
Checked on 2026-12-14 against Camtrap DP **1.0.2** (2025-06-10). Its data terms are the
same as 1.0.1. Sources: the
[data](https://camtrap-dp.tdwg.org/data/), [metadata](https://camtrap-dp.tdwg.org/metadata/)
and [changelog](https://camtrap-dp.tdwg.org/changelog/) pages, and
`deployments-table-schema.json` at the 1.0.1 and 1.0.2 tags.

Camtrap DP is an **export target**, not a storage format: REWI packages stay in REWI form
so that they pool across profiles, and an exporter writes Camtrap DP from them.

## Where the models differ

| Topic | REWI | Camtrap DP 1.0.2 | Export consequence |
| --- | --- | --- | --- |
| Where sampling locations live | `sampling_locations` table, one row per sampling location (core) | No locations table: `locationID` (optional), `locationName`, `latitude`, `longitude` and `coordinateUncertainty` sit on every deployment row | Copy the sampling location onto each deployment (`samplingLocationID` → `locationID`). Repeated copies of one location can disagree in Camtrap DP; in REWI they cannot |
| Site | `sites` table; `sampling_locations.siteID` required | None | `deploymentGroups` `site:<siteID>` |
| Nesting | `sampling_locations.parentSamplingLocationID` | None | `deploymentGroups` `parent:<id>`, or drop |
| Coordinate uncertainty | `coordinateUncertainty_m`, number, ≥ 0, the accuracy of the point | `coordinateUncertainty`, **integer ≥ 1**, metres, "the smallest circle containing the location" | Round up to a whole metre, at least 1 |
| Habitat | `sampling_location_habitats`: up to three ranked `habitat-classes` with `percentCover` | `habitat`: one free-text string | Write the labels, e.g. `desert (70%); shrubland (30%)` |
| Groups | `sampling_location_groups`: rows of `groupType` + `groupID` | `deploymentGroups`: `\|`-separated, preferably `key:value` | `block:B1 \| pair:P3`; one value per group type |
| Feature | `facilityElement` (parts of an energy facility: `pvArray`, `fence`, `road`…) | `featureType` enum: `roadPaved`, `roadDirt`, `trailHiking`, `trailGame`, `roadUnderpass`, `roadOverpass`, `roadBridge`, `culvert`, `burrow`, `nestSite`, `carcass`, `waterSource`, `fruitingTree` | Mostly no match. `road` → `roadDirt` or `roadPaved` only if the surface is known. Otherwise leave `featureType` blank and add `facilityElement:<value>` to `deploymentTags` |
| Facility, management, land use | `sampling_location_facilities`, `sampling_location_management`, `historicalLandUse` | None | `deploymentTags` (`tracking:singleAxis`, `management:mown`…) or drop. These are REWI's reason to exist, so the REWI package stays the source of record |
| Plot dimensions | `sampling_location_dimensions` (REWI Observational) | None | Not applicable: Camtrap DP has no plots |
| Bait | `protocol.baitType` (REWI Observational, a vocabulary, per package) | `baitUse` boolean, per deployment | `baitUse = baitType != none` on every deployment; `bait:<type>` in `deploymentTags` |
| Device placement | On deployments (Passive Acoustic: `microphoneHeight_m`, `microphoneOrientation`…) | `cameraHeight`, `cameraDepth`, `cameraTilt` (integer −90..90), `cameraHeading` (integer 0..360), `detectionDistance` | `microphoneHeight_m` → `cameraHeight`. A compass orientation maps to `cameraHeading` (N 0, NE 45…); `up` maps to `cameraTilt` 90; `omnidirectional` maps to blank |
| Device | `detectorMake`, `detectorModel`, `detectorSerial` | `cameraModel` as `manufacturer-model`, `cameraID` | `cameraModel = make-model`; `cameraID = detectorSerial` |
| Times | Datetime with a `±hh:mm` offset; `Z` is rejected (rule R02) | Same format `%Y-%m-%dT%H:%M:%S%z`; `Z` allowed | Direct |
| Who deployed | Not recorded | `setupBy` | Blank |

## Package metadata

The REWI core profile already follows Camtrap DP for `project`, `taxonomic`, `spatial`,
`temporal`, `relatedIdentifiers` and `coordinatePrecision`. The `samplingDesign`
vocabulary has the same six values. Differences:

| Topic | REWI core | Camtrap DP | Export consequence |
| --- | --- | --- | --- |
| Contributor roles | `roles` array (Data Package v2) is **required** | `role` string; enum `contact`, `principalInvestigator`, `rightsHolder`, `publisher`, `contributor` | Same values: write the first `roles` entry as `role`. Importing a Camtrap DP package means turning `role` into `roles` (core no longer accepts `role` alone) |
| Licences | At least one | Optional, but if given one with scope `data` and one with scope `media` | An exporter must add a `media` licence: ask, or reuse the `data` licence |
| `project.captureMethod` | None | Required; `activityDetection`, `timeLapse` | Acoustic: `activityDetection` for triggered recording, `timeLapse` for scheduled duty cycles. REWI Observational has no Camtrap DP export |
| `project.observationLevel` | None | Required; `media`, `event` | `media` (one observation per recording) |
| `created` | Optional | Required | Use the package's `created`, else the export time |
| `protocol`, `targetTaxonomic` | Required (core) | None | Keep as extra properties (allowed), or drop |

## What Camtrap DP has for audio

Camtrap DP 1.0 accepts audio media (`media.fileMediatype` matches `^(image|video|audio)/.*$`).
Its observation fields `classificationMethod` (`human`, `machine`), `classifiedBy`,
`classificationTimestamp` and `classificationProbability` (0–1) apply to audio too.
**It has no bioacoustics-specific fields**: no `frequencyLow` or `frequencyHigh`, and no
audio "flavour" in 1.0.1 or 1.0.2. The Passive Acoustic design called those Camtrap DP
terms (`docs/design/rewi-passive-acoustic.md`, sections 2 and 4.7); they are REWI fields
with no Camtrap DP target. For Passive Acoustic export:

- `classificationMethod`: `automated` → `machine`, `manual` → `human`.
- `classificationProbability`: only from `identifications.classificationProbability`
  (calibrated). **Never** from `classificationScore`, which is not a probability.
- `classifiedBy`: the run's software and classifier for automated runs, `analystID` for
  manual ones.
- Only the final answer (rule AC14) is exported.
- Frequencies, scores, pulse counts and review outcomes have no Camtrap DP column. Put
  them in `observationComments`, or leave them out.

## REWI Camera Trap fields

REWI Camera Trap (`profiles/rewi-camera-trap/`) is built on Camtrap DP 1.0.2 but uses REWI names (unit suffixes,
codes for people) and the REWI core tables, so that the warehouse has one naming scheme across methods
(decision 2026-12-15). This is the record of where every field went. An **export** writes Camtrap DP from a
REWI Camera Trap package, keeping only the final answer of each file or event (rule CT14). An **import** runs
the other way: one sampling location per distinct `locationID` (or coordinate pair), the site from the user,
every Camtrap DP observation as a row of one run per `classifiedBy` and `classificationMethod`.

### deployments

| REWI Camera Trap | Camtrap DP 1.0.2 | Export |
| --- | --- | --- |
| `deploymentID` | `deploymentID` | Same |
| `siteID` | *(none)* | `deploymentGroups` `site:<siteID>` |
| `samplingLocationID` | `locationID` | Also write the sampling location's `latitude`, `longitude`, `coordinateUncertainty` (rounded up, at least 1) and `locationName` (blank) |
| `deploymentStart`, `deploymentEnd` | `deploymentStart`, `deploymentEnd` | Same |
| `deploymentEndReason` | *(none)* | `deploymentTags` `endReason:<value>` |
| `retrievalDate` | *(none)* | Drop |
| `setupByID` | `setupBy` | Same (a code) |
| `captureMethod` | *(media and project)* | `project.captureMethod`; `activityDetectionAndTimeLapse` → both values |
| `cameraMake`, `cameraModel` | `cameraModel` | `<make>-<model>` |
| `cameraSerial` | `cameraID` | Same |
| `firmwareVersion`, `triggerSensitivity`, `imagesPerTrigger`, `videoLength_s`, `timeLapseInterval_s` | *(none)* | `deploymentTags` or drop |
| `triggerDelay_s` | `cameraDelay` | Rounded to a whole second |
| `cameraHeight_m`, `cameraDepth_m` | `cameraHeight`, `cameraDepth` | Same values (metres) |
| `cameraTilt_deg`, `cameraHeading_deg` | `cameraTilt`, `cameraHeading` | Rounded to whole degrees |
| `detectionDistance_m` | `detectionDistance` | Same |
| `featureType` | `featureType` | Same, except `fenceGap` → blank plus `deploymentTags` `feature:fenceGap` |
| `baitUsed` | `baitUse` | Same; `protocol.baitType` → `deploymentTags` `bait:<type>` |
| `timestampIssues` | `timestampIssues` | Same |
| *(sampling_location_habitats)* | `habitat` | Labels with cover, e.g. `desert (70%)` |
| *(sampling_location_groups)* | `deploymentGroups` | `<groupType>:<groupID>`, `\|`-separated |
| *(facilityElement, sampling_location_facilities)* | `deploymentTags` | `facilityElement:<value>`, `fence:<fenceType>` … |
| `deploymentComments` | `deploymentComments` | Same |

### media

| REWI Camera Trap | Camtrap DP 1.0.2 | Export |
| --- | --- | --- |
| `mediaID`, `deploymentID` | `mediaID`, `deploymentID` | Same |
| `eventID` | *(observations.eventID)* | Copied onto the media file's observations |
| `captureMethod` | `captureMethod` | Same; blank → the deployment's |
| `mediaStart` | `timestamp` | Same |
| `fileName`, `filePath`, `fileMediatype`, `filePublic`, `exifData` | `fileName`, `filePath`, `fileMediatype`, `filePublic`, `exifData` | Same; `filePath` is required in Camtrap DP |
| `fileHash` | *(none)* | Drop |
| *(identifications.isVoucher)* | `favorite` | `true` when a final-answer row of the file is a voucher |
| `mediaComments` | `mediaComments` | Same |

### classification_runs

| REWI Camera Trap | Camtrap DP 1.0.2 | Export |
| --- | --- | --- |
| `classificationRunID … runComments` | *(none)* | Runs are REWI's: only the final answer (rule CT14) is exported |
| `classificationMethod` | `classificationMethod` | `automated` → `machine`, `manual` → `human` |
| `software`, `classifierName`, `classifierVersion`, `analystID` | `classifiedBy` | `<classifierName> <classifierVersion>` for automated runs, `analystID` for manual ones |
| `runDate` | `classificationTimestamp` | The date at 00:00 with the package's UTC offset |

### identifications (Camtrap DP observations)

| REWI Camera Trap | Camtrap DP 1.0.2 | Export |
| --- | --- | --- |
| `identificationID` | `observationID` | Same |
| `deploymentID`, `mediaID`, `eventID` | `deploymentID`, `mediaID`, `eventID` | Same |
| `eventStart`, `eventEnd` | `eventStart`, `eventEnd` | For media level, both are the file's `timestamp` |
| `observationLevel` | `observationLevel` | Same |
| `labelType` | `observationType`, `cameraSetupType` | Same values; `cameraSetup` → `human` with `cameraSetupType` `setup` |
| `scientificName` | `scientificName` | Same |
| `individualCount` | `count` | Same |
| `lifeStage`, `sex` | `lifeStage`, `sex` | Same; `unknown` → blank |
| `behavior` | `behavior` | `;` → `\|` |
| `individualID` | `individualID` | Same |
| `distanceToCamera_m` | `individualPositionRadius` | Same |
| `angleFromCenter_deg` | `individualPositionAngle` | Same |
| `speed_mps` | `individualSpeed` | Same |
| `bboxX`, `bboxY`, `bboxWidth`, `bboxHeight` | `bboxX`, `bboxY`, `bboxWidth`, `bboxHeight` | Same |
| `classificationProbability` | `classificationProbability` | Only if calibrated; never from `classificationScore` |
| `classificationScore`, `classificationScoreType`, `taxonLabel`, `verbatimIdentification` | *(none)* | `observationTags` or drop |
| `reviewOfIdentificationID`, `reviewOutcome` | *(none)* | Drop: only the final answer is exported |
| `identificationComments` | `observationComments` | Same |

## Importing Camtrap DP

`scripts/importers/camtrap_dp.py` converts a Camtrap DP 1.0.2 package into a REWI Camera
Trap 1.0.0 package, following the tables above in reverse. It uses only the Python
standard library, so the portal can vendor it as it vendors `scripts/checks.py`.

```bash
python scripts/importers/camtrap_dp.py SOURCE_DIR OUT_DIR --sites sites.csv
python scripts/importers/camtrap_dp.py SOURCE_DIR OUT_DIR \
    --site-id SITE-1 --site-type solarFacility --state CA --ecoregion 10.2 \
    --time-zone America/Los_Angeles
```

Camtrap DP has no sites, so the caller gives them: a CSV (or, from Python, a list of
dicts) with one row per `deploymentID` or per Camtrap `locationID`. Each row has `siteID`,
`siteType`, `stateCode` and `ecoregionL2`, and optionally `countyFIPS`, `latitude`,
`longitude`, `timeZone`, `eiaPlantCode`, `facilityElement` and `guessed` (the columns the
caller guessed, `;`-separated, passed on to the report). With a `timeZone`, UTC times
become local times with their offset (rule R02).

The converter also writes a report, by default `OUT_DIR/conversion-report.json`, listing:

- **guessed**: values owners should confirm. Examples: `deploymentEndReason` "unknown"; the
  `software` of each run, from `classifiedBy`; a machine `classificationProbability` read
  as a raw score (`classificationScoreType`); `taxa.incidental`;
  `protocol.targetTaxaComplete`; `targetTaxonomic`; `facilityElement` on infrastructure
  sites; `facilityPhase`. The caller's own guesses are listed here too.
- **derived**: values computed from the data. Examples: one sampling location per
  `locationID` (or coordinate pair); the deployment's `captureMethod` from its media;
  `media.eventID` from event-level observations; the primary run (the automated run that
  labelled the most media).
- **changed**: values rewritten. Examples: people's names in `setupBy` and `classifiedBy`
  become codes (`PERSON-01`, `ANALYST-01`); identifiers lose characters REWI does not allow;
  times move to the site's time zone.
- **dropped**: what REWI has no place for, counted per field. Most of it is kept in the
  comments columns (`habitat`, `locationName`, behaviours outside the vocabulary).
- **warnings**.

Classification runs are synthesised from `classificationMethod` and `classifiedBy`: one run
per distinct pair. Camtrap DP does not say which human labels review which machine labels,
so manual runs are identification from scratch (no `reviewsRunID`). The final answer is
then the latest manual run where it has labels, otherwise the primary automated run
(rule CT14).

`scripts/check.py` step 12 converts each case in `scripts/importers/tests/camtrap-dp/`
(fictional data). It checks the result against the profile and frictionless, and checks
the report against the case's `expected.yaml`.

## Not yet covered

`media` and `observations` mapping in full; a Camtrap DP **import** into REWI (a
deployment-only location becomes a REWI `sampling_locations` row, with a station de-duplicated by
Camtrap `locationID`), as an importer. Camera-trap data now has its own REWI profile (above).
