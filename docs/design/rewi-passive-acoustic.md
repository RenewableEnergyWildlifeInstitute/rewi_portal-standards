# Design: REWI Passive Acoustic profile (draft)

Status: **built as 1.0.0 (unreleased)** in `profiles/rewi-passive-acoustic/`, with
the decisions in [section 9](#9-decisions). Where the build differs from this design:
`recordings.channel` is required (0 for mono) so `uniqueKeys` can catch a repeated file;
`targetTaxaComplete` is the only acoustic protocol field, and it is defined in core.
Not built yet: the code lookup (4.9), importers, the final-answer report (4.10), and
the `clutter-types` and `water-types` values (see [open items](../open-items.md)).

**Correction (2026-12-14):** Camtrap DP 1.0.1 and 1.0.2 have no "bioacoustics flavour".
They accept audio media but define no `frequencyLow`, `frequencyHigh` or
`samplingFrequency`. Those are REWI fields; see the
[Camtrap DP crosswalk](../crosswalks/camtrap-dp.md).

## 1. Purpose and scope

A profile for data from autonomous acoustic recorders deployed at REWI sites,
covering anything identified by sound: bats, birds, frogs and toads, and
invertebrates such as crickets, katydids and cicadas (decision 9.1, 2026-12-14), so
detector surveys at solar, wind and transmission sites and their reference sites can be submitted, validated and
pooled the same way plot surveys are.

It must hold:

- **where and how** each detector was deployed (placement, hardware, settings);
- **effort**: when each detector was actually recording, as deployment periods
  that end with a reason (end of study, malfunction…), so that no detections
  while it was recording (a true zero) differs from time after it failed
  (missing data);
- **what was recorded**: one row per sound file, without the audio itself;
- **what was identified**, by which software, classifier and settings, with the
  vendor's own score kept but never treated as a probability, and with manual
  review recorded alongside the automated result;
- **nightly presence statistics** (Kaleidoscope and SonoBat MLE p-values) where
  they were produced.

Out of scope for v1: storing or serving audio; call-metric tables (Fc, Sc, Dur…);
soundscape indices; mobile (driving) transects. Each is a later addition that
does not change the v1 tables.

## 2. Starting points

| Source | What it gives this design |
| --- | --- |
| Camtrap DP 1.0.2 | the deployment / media / observation split, `classificationMethod`, `classifiedBy` (audio media allowed; no acoustic-specific fields, see the correction above) |
| REWI core | `sites`, `site_facilities`, `taxa`, every vocabulary, unit-suffixed names, rules files, Excel workbooks |
| REWI Observational | the `sampling_locations` table and its facility, habitat and group sub-tables; `survey_covariates` |
| NABat stationary template | detector and microphone placement fields, clutter and water, nightly weather; detector-nights as effort (derived here from deployments) |
| GUANO, Kaleidoscope `id.csv` / `idsummary.csv`, SonoBat output, BirdNET-Analyzer | the columns an importer reads; classifier name, version and settings |
| Darwin Core | `verbatimIdentification`, `identificationVerificationStatus` |

The vendor scores are not probabilities. Kaleidoscope calls MARGIN "an
uncalibrated confidence score"; SonoBat says "DP = 1.00 does not indicate 100%
confidence"; BirdNET's guidance (Wood & Kahl 2024) is that Confidence must be
calibrated per species before it is read as a probability. So this profile keeps
the score and says which score it is, and fills a probability only after a
calibration.

## 3. Shape

REWI-style, not a Camtrap DP package with extra columns: the tables link to core
`sites` and `taxa` and use REWI names and vocabularies, so acoustic data pools
with plot data in the warehouse. A **Camtrap DP export** is a
crosswalk ([section 7](#7-crosswalks)), not the storage format.

```
sites (core) ─┬─ site_facilities (core)
              ├─ sampling locations (core) ── sampling_location_facilities / sampling_location_habitats / sampling_location_groups (core)
              └─ deployments (also FK to sampling locations) ─┬─ recordings ── identifications ── taxa (core)
                                                     ├─ presence ──────────────────────── taxa (core)
                                                     └─ deployment_covariates  (nightly weather etc.)
classification_runs ── identifications, presence
```

| Resource | Required | One row per |
| --- | --- | --- |
| `sites` (core) | yes | facility or reference site |
| `site_facilities` (core) | no | facility (rule D03, as in REWI Observational) |
| `taxa` (core) | yes | taxon named in identifications or presence |
| `sampling_locations` (core) | yes | fixed detector station |
| `sampling_location_facilities`, `sampling_location_habitats`, `sampling_location_groups` (core) | no | as in REWI Observational |
| `deployments` | yes | uninterrupted recording period of one detector at one station; a station has as many as it needs |
| `deployment_covariates` | no | deployment × night × variable |
| `recordings` | yes | sound file (or file channel) |
| `classification_runs` | yes | software run or manual identification or review pass |
| `identifications` | yes (header only when nothing was recorded) | label given to a recording, or to an interval within it, by one run |
| `presence` | no | deployment × night × taxon × run |

Raw vendor outputs (`id.csv`, `idsummary.csv`, `settings.ini`, SonoBat output,
`birdnet.analyze-params.csv`) may travel as supplementary files for provenance;
the profile does not validate them.

## 4. Tables

Names follow REWI conventions: camelCase, unit suffixes with `rewi:unit`,
vocabularies in `core/vocabularies/`. **New vocabulary** marks a list this
profile adds; the values shown are a first proposal.

### 4.1 `sampling_locations`

Moved to core with the three sub-tables (decision 9.2): the shared fields
become core `sampling_locations`, and REWI Observational keeps its plot geometry fields in a
plot-only extension table, `sampling_location_dimensions` (settled when building).
For this profile it is the REWI Observational `sampling_locations` table minus the plot geometry fields (`length_m`,
`width_m`, `radius_m`, `truncationDistance_m`, `shape`, `designArea_m2`):
`samplingLocationID`, `siteID`, `parentSamplingLocationID`, `latitude`, `longitude`,
`coordinateUncertainty_m`, `facilityElement`, `historicalLandUse`,
`establishedDate`. The three sub-tables are reused unchanged.

### 4.2 `deployments`

| Field | Type | Notes |
| --- | --- | --- |
| `deploymentID` | string, PK | |
| `siteID` | string, FK core `sites` | the warehouse joins deployments to sites directly (rule AC03 keeps it equal to the station's site) |
| `samplingLocationID` | string, FK core `sampling_locations` | the station; one station has many deployments |
| `deploymentStart` | datetime with offset | first moment the detector was set to record (Camtrap DP) |
| `deploymentEnd` | datetime with offset | last moment it was recording: retrieval time when it ran to the end, otherwise the last good file or log entry |
| `deploymentEndReason` | enum, **new vocabulary** `deployment-end-reasons` | `endOfStudy`, `scheduledService` (retrieved for card or battery swap, then redeployed), `relocated`, `batteryFailure`, `cardFull`, `equipmentMalfunction`, `microphoneDamage`, `weatherDamage`, `wildlifeDamage`, `vandalismOrTheft`, `unknown`, `other` |
| `retrievalDate` | date | when the crew picked the detector up, if later than `deploymentEnd` |
| `recordingSchedule` | string | e.g. `30 min before sunset to 30 min after sunrise` |
| `targetGroup` | enum, **new vocabulary** `acoustic-target-groups` | `bats`, `birds`, `birdsNocturnalMigrants`, `anurans`, `invertebrates`, `allSounds` |
| `detectorMake`, `detectorModel`, `detectorSerial`, `firmwareVersion` | string | GUANO `Make`, `Model`, `Serial`, `Firmware Version` |
| `microphoneModel`, `microphoneSerial` | string | NABat |
| `microphoneHeight_m` | number, ≥ 0 | NABat `Microphone Height (meters)` |
| `microphoneOrientation` | enum, **new vocabulary** `microphone-orientations` | `N`, `NE`, … `NW`, `up`, `omnidirectional` |
| `microphoneMount` | enum, **new vocabulary** `microphone-mounts` | `pole`, `tree`, `structure`, `turbineNacelle`, `turbineTower`, `panelRow`, `other` |
| `weatherproofing` | string | NABat `Weather Proofing` |
| `recordingMode` | enum, **new vocabulary** `recording-modes` | `fullSpectrum`, `zeroCrossing`, `both` |
| `samplingFrequency_Hz` | integer | GUANO `Samplerate` |
| `gain_dB`, `highPassFilter_Hz`, `lowPassFilter_Hz` | number | detector settings |
| `triggerLevel_dB`, `triggerMinFrequency_Hz`, `triggerMaxFrequency_Hz`, `triggerWindow_s`, `maxFileLength_s` | number | trigger settings (GUANO / Song Meter) |
| `timeExpansionFactor` | integer, ≥ 1 | GUANO `TE`; 1 when real time |
| `microphoneSensitivity_dBVPa` | number | only when calibrated |
| `distanceToClutter_m`, `clutterType`, `distanceToWater_m`, `waterType` | number / enum | NABat; types are **new vocabularies** taken from the NABat appendix |
| `deploymentComments` | string | |

### 4.3 Effort (derived, decided 2026-12-14)

There is no per-night table to fill in. A deployment is one uninterrupted
recording period, so effort is the set of nights between `deploymentStart` and
`deploymentEnd`, each night dated by the evening it began (Kaleidoscope
`DATE-12`). A malfunction ends the deployment (`deploymentEndReason`); when the
detector is repaired or replaced, recording resumes as a new deployment at the
same station. Every night inside a deployment is a working night, so no
detections of a taxon on it is a true zero; time between deployments is no
data.

What this gives up, knowingly: a detector that misses one night in the middle
and recovers on its own is recorded either as one deployment (the gap counted
as effort) or, if the crew notices, as two. Importers can find such gaps (no
files and no log entries for a night) and offer to split the deployment.

The warehouse computes detector-nights per deployment for the effort view.

### 4.4 `deployment_covariates`

Same shape as REWI Observational `survey_covariates` (`variable`, `statistic`, `value`,
`unit`, `source`, `instrument`), keyed by `deploymentID` + `nightDate`
(`nightDate` within the deployment), for
nightly temperature, wind and the NABat weather columns. Reuses the covariate
vocabularies.

### 4.5 `recordings`

| Field | Type | Notes |
| --- | --- | --- |
| `recordingID` | string, PK | |
| `deploymentID` | FK | |
| `fileName` | string | as written by the detector (Kaleidoscope `IN FILE`) |
| `channel` | integer, 0–1 | |
| `recordingStart` | datetime with offset | |
| `duration_s` | number, > 0 | |
| `fileHash` | string | MD5 (Kaleidoscope `INFILEMD5`) |

Recording mode and sample rate come from the deployment; a column is added only
if a real dataset needs per-file values.

### 4.6 `classification_runs`

One row per software run, manual identification pass or manual review pass, so
`identifications` does not repeat the classifier on every row.

| Field | Type | Notes |
| --- | --- | --- |
| `classificationRunID` | string, PK | |
| `classificationMethod` | enum, **new vocabulary** `classification-methods` | `automated` (software), `manual` (a person listened or read spectrograms); Camtrap DP `machine` / `human` on export |
| `reviewsRunID` | FK `classification_runs` | for a manual run that checked an automated run's labels; blank for automated runs and for manual identification from scratch |
| `reviewScope` | enum, **new vocabulary** `review-scopes` | which files the review covered: `allFiles`, `vouchersPerTaxonNight`, `randomSample`, `flaggedFiles` (e.g. by MLE or where two programs disagreed), `other`; required with `reviewsRunID` |
| `isPrimary` | boolean | the automated run whose labels count where nothing was reviewed (one per recording; see 4.10) |
| `software` | enum, **new vocabulary** `acoustic-software` (since 2026-12-15 `classification-software`, shared with camera software, and the table is in core) | `kaleidoscopePro`, `sonobat`, `birdnetAnalyzer`, `arbimon`, `raven`, `other`; for a manual run, the program used to listen or view |
| `softwareVersion` | string | GUANO `WA|Kaleidoscope|Version` |
| `classifierName`, `classifierVersion` | string | e.g. `Bats of North America`, `5.4.0`; BirdNET model `2.4` |
| `sensitivity` | string | Kaleidoscope `liberal` / `balanced` / `conservative`; BirdNET `1.0` |
| `minimumScore` | number | BirdNET `--min_conf`, SonoBat DP threshold |
| `speciesSet` | string, `rewi:separator ";"` | the taxa the classifier was allowed to choose from |
| `settings` | string | the rest of the settings as JSON (GUANO `Classifier|Settings`) |
| `runDate` | date | |
| `analystID` | string | required when `manual` |
| `runComments` | string | |

### 4.7 `identifications`

One row per label a run gave to a recording or to an interval of it. Kaleidoscope
gives one row per file; BirdNET gives one per 3-second window and species; a
manual review adds rows for the files it checked, and a reviewed file always gets
at least one, even when the answer is noise.

| Field | Type | Notes |
| --- | --- | --- |
| `identificationID` | string, PK | |
| `recordingID` | FK | |
| `classificationRunID` | FK | |
| `labelType` | enum, **new vocabulary** `acoustic-label-types` | `taxon`, `speciesGroup` (couplets such as `MYCAMYYU`), `frequencyGroup` (`25k`, `40kMyo`…), `noID`, `noise` |
| `scientificName` | FK `taxa` | for `taxon` and, where it maps, `speciesGroup` (to genus); blank for `noID` / `noise` |
| `taxonLabel` | string | the code as the software wrote it (`EPTFUS`, `LABOPESU`) |
| `verbatimIdentification` | string | the cell exactly as exported, before any mapping |
| `intervalStart_s`, `intervalEnd_s` | number | offset within the file; blank for whole-file labels |
| `frequencyLow_Hz`, `frequencyHigh_Hz` | number | REWI (no Camtrap DP equivalent) |
| `classificationScore` | number | the vendor's score, unchanged |
| `classificationScoreType` | enum, **new vocabulary** `acoustic-score-types` | `kaleidoscopeMargin`, `kaleidoscopeMatchRatio`, `sonobatDiscriminantProbability`, `birdnetConfidence`, `clusterDistance`, `calibratedProbability` |
| `classificationProbability` | number, 0–1 | only after calibration (see rule AC08) |
| `pulseCount`, `matchingPulseCount` | integer | Kaleidoscope `PULSES`, `MATCHING`; SonoBat `#Accp`, `#Maj` |
| `alternateLabels` | string, `rewi:separator ";"` | Kaleidoscope `ALTERNATE 1/2`, SonoBat `~Spp` |
| `reviewOfIdentificationID` | FK `identifications` | on a review row: the automated row it judged; blank for `added` |
| `reviewOutcome` | enum, **new vocabulary** `review-outcomes` | on review rows only: `confirmed` (same label), `changed` (a different taxon or group, including a taxon for a row the software called noise or no ID), `rejected` (a taxon or group row the reviewer called noise or no ID), `added` (a call the software missed) |
| `isVoucher` | boolean | file kept as the voucher for the taxon, detector and night (NABat) |
| `identificationComments` | string | |

Nobody marks which row counts: that is derived ([4.10](#410-the-final-answer-is-derived-not-entered)).
Rows are never edited after the run that wrote them, so the package keeps what
each program and each reviewer said.

### 4.8 `presence`

| Field | Type | Notes |
| --- | --- | --- |
| `deploymentID` + `nightDate` + `scientificName` + `classificationRunID` | PK | |
| `presenceMethod` | enum, **new vocabulary** `presence-methods` | `kaleidoscopeMle`, `sonobatMle` |
| `pValue` | number, 0–1 | low suggests presence; a high value is not evidence of absence |
| `fileCount` | integer | files of the taxon that night |

### 4.9 Code lookup

A new core vocabulary `acoustic-taxon-codes.csv` maps the bat 6-letter codes
(Kaleidoscope), 4-letter codes (NABat, SonoBat), couplets and frequency groups,
and the bird 4-letter alpha codes, to
`scientificName`, with members listed for couplets and frequency groups, the same
way `species-groups.csv` / `species-group-members.csv` do. An importer uses it
to fill `scientificName` and `labelType` from `taxonLabel`. BirdNET and most
frog and invertebrate classifiers already write scientific names, so they need no
code lookup.

### 4.10 The final answer is derived, not entered

**The question.** Analyses, the warehouse and exports need one answer per
recording (or per interval): which taxa are in this file? A package may hold
several answers for the same file: Kaleidoscope's, SonoBat's, and one or more
manual reviews. Something has to pick.

**Why not a column the submitter fills in.** A flag such as `isAccepted` stores
the pick, so the submitter has to keep every flag consistent by hand: adding a
review row means clearing the flag on the automated row it replaces, and one
missed edit counts a file twice or not at all. The pick is also not a fact about
a single row: it depends on which other rows exist for the same file. Storing
it duplicates information that the review rows already carry, and duplicated
information drifts.

**The precedence rule.** For each recording, and each interval within it when
labels have intervals:

1. If one or more **manual runs** have rows for the recording, the answer is the
   rows of the **latest** of those runs (by `runDate`): its `confirmed`,
   `changed` and `added` rows. Its `rejected` rows say the file holds no call of
   that kind, so the recording counts as noise or no ID for the reviewed taxa.
2. Otherwise, the answer is the rows of the recording's **primary automated
   run** (`isPrimary`), whatever their label (taxon, species group, frequency
   group, no ID).
3. Rows of other automated runs never count on their own; they stay in the
   package as evidence (for example, where Kaleidoscope and SonoBat disagree).

**Where it is computed.** In one place per consumer, from the same rule:

- the REWI checks (`scripts/checks.py`), which also report each recording's
  answer in the validation report so a submitter can see what will count;
- the warehouse, as a view `acoustic.v_final_identifications` that every
  summary, effort-standardised count and dashboard reads;
- the Camtrap DP and NABat exports, which write only the final answer, with
  Darwin Core `identificationVerificationStatus` set from `reviewOutcome`
  (`confirmed` / `changed` / `added` → verified by an expert; final rows from
  automated runs → unverified).

**A worked example.** File `S01_20260701_221503.wav`:

| identificationID | run | method | label | reviewOutcome | counts? |
| --- | --- | --- | --- | --- | --- |
| i1 | ks1 (Kaleidoscope, primary) | automated | `MYOLUC` | | no: replaced by the review |
| i2 | sb1 (SonoBat) | automated | `MYOSEP` | | no: not primary |
| i3 | rev1 (review of ks1, `flaggedFiles`) | manual | `EPTFUS` | `changed` (of i1) | **yes** |
| i4 | rev1 | manual | `LASBOR` | `added` | **yes** |

The final answer for this file is *Eptesicus fuscus* and *Lasiurus borealis*.
For a file the reviewer did not open, the answer is Kaleidoscope's label. Had
the reviewer heard only rain, i3 would be `rejected` with label type `noise`,
and the file would count as noise.

**What a reader can still learn.** Because `reviewScope` is on the run, an
analyst knows whether reviewed labels cover every file or only vouchers, and so
whether a reviewed rate can be applied to unreviewed files. Because nothing is
overwritten, the package shows how often the software was confirmed or changed,
which is the evidence a later calibration (`calibratedProbability`) needs.

## 5. Rules (first list)

| ID | Rule |
| --- | --- |
| AC01 | `deploymentEnd` is after `deploymentStart`; `retrievalDate`, when given, is not before `deploymentEnd` |
| AC02 | `deploymentEndReason` is required |
| AC03 | A deployment's `siteID` equals its station's `siteID` |
| AC04 | Deployments of the same detector (`detectorSerial`) do not overlap in time |
| AC05 | A recording's `recordingStart` falls within its deployment; `deployment_covariates` and `presence` nights fall within theirs |
| AC06 | `scientificName` is required when `labelType` is `taxon`, blank for `noID` and `noise` |
| AC07 | `reviewOutcome` is required on rows of a manual run with `reviewsRunID`, blank otherwise; `reviewScope` is required with `reviewsRunID` |
| AC08 | `reviewOfIdentificationID` is required for `confirmed`, `changed` and `rejected`, blank for `added`, and points to a row of the reviewed run for the same recording |
| AC09 | A `confirmed` row has the same label as the row it reviews; a `changed` row a different one (noise or no ID → taxon is `changed`); a `rejected` row has label type `noise` or `noID` and reviews a taxon or group row |
| AC10 | Every recording with automated rows has rows from exactly one `isPrimary` automated run |
| AC11 | `classificationProbability` only with `classificationScoreType = calibratedProbability`, and the run's `settings` names the calibration |
| AC12 | `analystID` is required for `manual` runs (now core rule D43) |
| AC13 | `intervalEnd_s` > `intervalStart_s`, both ≤ the recording's `duration_s` |

## 6. Conventions this adds to the repository

- Unit suffixes `_Hz` → `Hz`, `_dB` → `dB` and `_dBVPa` → `dBV/Pa` in `check.py`'s suffix map.
- A profile whose observation table can be millions of rows: the examples stay
  small, and the portal validates these packages asynchronously (they are past
  `sync_validation_max_bytes`).

## 7. Crosswalks

| From / to | Direction | Notes |
| --- | --- | --- |
| Kaleidoscope Pro `id.csv` (+ GUANO, `settings.ini`) | import | one recording + one identification per row; `AUTO ID`, `AUTO-ID` and `AUTO ID*` all accepted; `MARGIN` → score; `ALTERNATE 1/2` → `alternateLabels`; `MANUAL ID` → rows of a `manual` review run (`reviewOutcome` from comparing `MANUAL ID` with `AUTO ID`), `REVIEW USERID` → `analystID` |
| Kaleidoscope `idsummary.csv` | import | MLE p-values → `presence` (needs nightly folders) |
| Kaleidoscope `cluster.csv` | import | `TOP1MATCH` / `TOP1DIST` → label / `clusterDistance` |
| SonoBat output | import | `SppAccp` / `Prob` / `#Maj` / `#Accp` / `~Spp` |
| BirdNET-Analyzer CSV or Raven table | import | one identification per window and species; params file → run |
| Camtrap DP 1.0.2 | export | deployments, media (= recordings, `audio/*`), observations (final answer only, `observationLevel = media`); see the [crosswalk](../crosswalks/camtrap-dp.md) |
| NABat stationary bulk upload | export | one row per recording with its final answer in `Auto ID` / `Manual Id`; `Software Type` from the run |

Importers live in the standards repository under `scripts/importers/` (portal-neutral
Python that writes a package), so any portal or field team can run them. The
portal calls them from its upload page later.

## 8. Portal impact

- Package type `rewi_passive_acoustic_1_0_0`, vendored the same way as REWI Observational.
- Warehouse schema `acoustic`; `acoustic.v_final_identifications` (4.10); an
  effort view `effort.v_acoustic_effort` (detector-nights per deployment, with the
  end reason), so detector effort sits beside camera-trap and plot effort.
- Taxa and spatial extent from the final identifications and `sampling_locations`.
- Pooling follows the tier rule unchanged.

## 9. Decisions

1. **Taxon scope (decided 2026-12-14):** anything identified by sound: bats,
   birds, frogs and toads, invertebrates.
2. **Shared sampling location tables (decided 2026-12-14):** move `sampling_locations` (common
   fields) and the three sub-tables into core (a core minor version).
3. **Required identifications (decided 2026-12-14):** `noID` rows are required,
   `noise` rows optional.
4. **Manual review (decided 2026-12-14):** separate rows per run;
   `classificationMethod` is `automated` or `manual`; reviews are recorded with
   `reviewsRunID`, `reviewScope`, `reviewOutcome` and `reviewOfIdentificationID`;
   no `isAccepted` flag; the final answer is derived (4.10).
5. **Effort (decided 2026-12-14):** no per-night table. Deployments link to core
   `sites` and end with a `deploymentEndReason`; a station has as many
   deployments as needed, and effort is derived from them (4.3).

## 10. Build order once decided

1. Core changes: unit suffixes; new vocabularies; shared sampling location tables (if 9.2).
2. Table schemas, manifest, rules file, profile; `build_all.py`.
3. Examples: one valid bat package from a Kaleidoscope run with a manual review
   pass and a deployment ended by a malfunction, one valid BirdNET package, and invalid packages each failing one rule.
4. Kaleidoscope importer first (it is the most common in the solar and wind
   monitoring REWI sees), then BirdNET, then SonoBat.
5. Workbook generation (automatic) and the crew guide.
6. Vendor into the portal; warehouse mapping, final-identification and effort views; example datasets
   in the seed.
