# Crosswalk: REWI and Camtrap DP

How REWI packages map to [Camtrap DP](https://camtrap-dp.tdwg.org/) and where the two
differ. This covers sampling locations (Camtrap DP: locations), deployments and package metadata; observations come later.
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

## Not yet covered

`media` and `observations` mapping in full; a Camtrap DP **import** into REWI (a
deployment-only location becomes a REWI `sampling_locations` row, with a station de-duplicated by
Camtrap `locationID`); camera-trap data as its own REWI profile.
