# Design: REWI Camera Trap profile (draft)

Status: **built as 1.0.0 (unreleased)** in `profiles/rewi-camera-trap/`, with the decisions
of 2026-12-15 in [section 8](#8-decisions). Where the build differs from sections 3–5,
which were written before the decisions: REWI names throughout (the field-by-field record
is in the [crosswalk](../crosswalks/camtrap-dp.md#rewi-camera-trap-fields)); Camtrap DP
observations became `identifications` made by `classification_runs`, with reviews, as in
REWI Passive Acoustic; the rules are CT01–CT17 in `rules/camera-rules.yaml`.

## 1. Purpose and scope

A profile for camera-trap data at REWI sites (solar, wind and transmission sites and
their reference sites) that:

- takes **Camtrap DP 1.0.2** as its base, so camera-trap analysts meet familiar tables
  and field names, and a Camtrap DP export is close to a copy;
- uses the **REWI core tables** (`sites`, `site_facilities`, `transmission_lines`,
  `turbines`, curtailment, `site_references`, `taxa`, `sampling_locations` and the
  `sampling_location_*` tables), so camera data pools with REWI Observational and
  REWI Passive Acoustic data by site, sampling location, facility and taxon;
- records effort as deployments that end with a reason, as REWI Passive Acoustic does,
  so a true zero differs from a camera that had failed.

Out of scope for v1: storing or serving images and video (the `media` table lists the
files); bounding-box training sets beyond Camtrap DP's `bbox*` fields; occupancy or
detection-history tables (derived, not entered).

## 2. Starting points

| Source | What it gives this design |
| --- | --- |
| Camtrap DP 1.0.2 data tables ([data](https://camtrap-dp.tdwg.org/data/), checked 2026-12-15) | `deployments` (24 fields), `media` (11), `observations` (28): names, types, enums, keys |
| Camtrap DP metadata | `project.captureMethod`, `project.observationLevel`, `project.individualAnimals`; media licence |
| [Camtrap DP crosswalk](../crosswalks/camtrap-dp.md) | where REWI's location model differs from Camtrap DP's |
| REWI Passive Acoustic | deployments with `deploymentEndReason`; classification runs and reviews |
| Portal `camtrap_dp_1_0_2` package type | existing Camtrap DP uploads and `camtrap.*` Warehouse tables |

## 3. Shape

```
core tables (sites … sampling_locations, sampling_location_*)      taxa
                         │                                            │
                 sampling_locations ◄── deployments ◄── media         │
                                              ▲           ▲           │
                                              └── observations ───────┘
```

- **deployments**: Camtrap DP's deployments, with its five location fields replaced by
  `samplingLocationID` (a link to core `sampling_locations`), plus `deploymentEndReason`.
- **media**: Camtrap DP's media, unchanged apart from REWI time rules.
- **observations**: Camtrap DP's observations; `scientificName` links to `taxa`.
- Package metadata: core, with `protocol` carrying Camtrap DP's project-level
  `captureMethod` and `observationLevel`, and the bait type.

## 4. Tables

### 4.1 deployments

| Camtrap DP field | In REWI Camera Trap | Why |
| --- | --- | --- |
| `deploymentID`* | same, primary key | |
| `locationID`, `locationName`, `latitude`*, `longitude`*, `coordinateUncertainty` | **replaced** by `samplingLocationID`* (link to `sampling_locations`) | One place for coordinates; facility, habitat, management and groups come with the sampling location. The exporter writes them back (crosswalk) |
| `deploymentStart`*, `deploymentEnd`* | same; `±hh:mm` offset, never `Z` | Core rule on datetimes |
| `setupBy` | same, as a person **code** (like `analystID`), never a name | REWI keeps names out of data tables |
| `cameraID` | same (serial number) | |
| `cameraModel` | same, `manufacturer-model` | |
| `cameraDelay` | same (seconds) | |
| `cameraHeight`, `cameraDepth` | same (metres); never both | |
| `cameraTilt`, `cameraHeading` | same (degrees) | |
| `detectionDistance` | same (metres) | |
| `timestampIssues` | same | |
| `baitUse` | same; the kind of bait goes in `protocol.baitType` | |
| `featureType` | same, Camtrap DP's 13 values as a vocabulary | Natural features at the camera; `facilityElement` on the sampling location says where it is on the facility |
| `habitat` | **dropped**: `sampling_location_habitats` | Ranked classes, comparable across profiles |
| `deploymentGroups` | **dropped**: `sampling_location_groups` | Groups (clusters, pairs) belong to sampling locations in REWI |
| `deploymentTags`, `deploymentComments` | same | |
| *(new)* `deploymentEndReason`* | vocabulary `deployment-end-reasons` (shared with Passive Acoustic) | Effort: a camera that died differs from one with no animals |
| *(new)* `retrievalDate` | optional, as in Passive Acoustic | |

### 4.2 media

All 11 Camtrap DP fields, unchanged: `mediaID`*, `deploymentID`* (link),
`captureMethod`, `timestamp`*, `filePath`*, `filePublic`*, `fileName`, `fileMediatype`*,
`exifData`, `favorite`, `mediaComments`. Rules: `timestamp` falls within its deployment;
`filePublic` must be `false` for files showing people (Camtrap DP's guidance).

### 4.3 observations

All 28 Camtrap DP fields, with these changes:

- `scientificName` links to `taxa` (every name in the taxon list, as in the other
  profiles); required when `observationType` is `animal` and the animal was identified.
- `individualID`, `count`, `lifeStage`, `sex` unchanged; `behavior` keeps Camtrap DP's
  `|` separator and free values.
- `classifiedBy` is a person code or the name and version of the model
  (e.g. `MegaDetector V5`).
- Event-level observations (`observationLevel` `event`) must not overlap for one taxon,
  so their counts can be summed (Camtrap DP's own guidance, made a rule).

## 5. Rules (first list)

| Rule | Severity | Meaning |
| --- | --- | --- |
| CT01 | error | `deploymentEnd` is after `deploymentStart` |
| CT02 | error | One `cameraID` is not in two deployments at once |
| CT03 | error | `cameraHeight` and `cameraDepth` are not both filled in |
| CT04 | error | Media `timestamp`, observation `eventStart` and `eventEnd` fall within the deployment |
| CT05 | error | `mediaID` is filled in exactly when `observationLevel` is `media`, and names media of the same deployment |
| CT06 | error | `scientificName` is filled in when `observationType` is `animal` and blank for `blank`, `vehicle`, `unclassified` |
| CT07 | error | `eventStart` ≤ `eventEnd` |
| CT08 | warning | `classificationProbability` is blank for `human` classifications |
| CT09 | warning | Event-level observations of one taxon do not overlap in one deployment |

Core rules apply as in the other profiles (datetimes, unique keys, sampling locations,
infrastructure, fencing).

## 6. Crosswalk to Camtrap DP (export)

Near-identity: copy `media` and `observations`; for `deployments`, write the sampling
location's `samplingLocationID`, coordinates and uncertainty (rounded up to a whole
metre) into `locationID`, `latitude`, `longitude`, `coordinateUncertainty`; habitat
labels into `habitat`; groups into `deploymentGroups`; `facilityElement`, facility
and management values into `deploymentTags`; drop `deploymentEndReason` (or tag it).
Import from Camtrap DP is the reverse, with one sampling location per distinct
`locationID` (or coordinate pair) and the site supplied by the user.

## 7. Portal impact

- New package type `rewi_camera_trap_1_0_0`, vendored like the other two.
- Warehouse: load into the existing `camtrap` schema (deployment, media, observation)
  with `sampling_location`, site and facility links, or a new schema. Decision 8.5.
- The `camtrap_dp_1_0_2` type stays for plain Camtrap DP uploads.

## 8. Decisions

Decided 2026-12-15:

1. **Field names: REWI names**, not Camtrap DP's, so analysts meet one naming scheme in
   the warehouse with fewer exceptions (`cameraHeight_m`, `cameraTilt_deg`,
   `individualCount`, `setupByID`, `mediaStart`). The crosswalk records every field.
2. **Location: `samplingLocationID`** replaces Camtrap DP's coordinates on deployments.
3. **Classification: runs and reviews** as in REWI Passive Acoustic, to keep the nuance of
   MegaDetector and SpeciesNet runs and of manual reviews: `classification_runs` plus
   `identifications` with `reviewOfIdentificationID` and `reviewOutcome`; the final
   answer is derived (CT15).
4. **Profile id: `rewi-camera-trap`**, "REWI Camera Trap"; portal type
   `rewi_camera_trap_1_0_0`.
5. **Warehouse: extend the `camtrap` schema** with sampling location, site and facility
   links. More than that, the portal should steer camera-trap data to this profile rather
   than plain Camtrap DP, so that biodiversity questions can use data from several methods
   together; plain Camtrap DP stays for exchange (import and export).

## 9. Build order once decided

1. Core: `camtrap-feature-types` and other vocabularies taken from Camtrap DP enums;
   the lint exception of 8.1 if chosen.
2. Table schemas, manifest, rules, an example (a fictional deer and coyote study at a
   solar site and its reference site), invalid tests, workbooks.
3. Crosswalk update (export and import), user guide.
4. Portal: vendoring, Warehouse mapping and migration, seed example.
