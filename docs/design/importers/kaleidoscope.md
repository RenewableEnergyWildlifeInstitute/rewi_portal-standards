# Importer outline: Kaleidoscope Pro → REWI Passive Acoustic

Status: **outline, not built** (2026-12-14). Target: `profiles/rewi-passive-acoustic/`
1.0.0. The importer would live at `scripts/importers/kaleidoscope.py`: portal-neutral
Python that writes a package folder the way `scripts/xlsx_to_package.py` does (every
schema column, in schema order, plus `datapackage.json`).
Design references: [rewi-passive-acoustic.md](../rewi-passive-acoustic.md) sections 4.5–4.10 and 7.

Claims are cited to the sources in section 8: **[UG23]** is the Kaleidoscope User Guide of
08/08/2023, **[UG5]** the Kaleidoscope Pro 5 User Guide, **[D431]** the Kaleidoscope 4.3.1
documentation, **[RN]** the release notes, **[WA]** the Wildlife Acoustics GUANO namespace,
**[GS]** the GUANO specification, and **[UNL]** a real `id.csv` from 2022 at the University of Nebraska–Lincoln.
Anything marked **unverified** has not been seen in a vendor document or a real file.

**Corrections to the design's section 7 sketch** (found while verifying it):

1. `INFILEMD5` / `INPATHMD5` is **not a hash of the file's contents**. [WA] defines `WA|*INPATHMD5`
   as "the MD5 hash of WA|*INPATH [the absolute path] used as a unique lookup key". The real file
   [UNL] writes it base64-encoded (`f8b69+WVR+l4CCLhXwXKJg==`), which fails the `fileHash`
   pattern `^[0-9a-f]{32}$`. So it must not be mapped to `recordings.fileHash` (see 2.2).
2. `REVIEW USERID` holds a Kaleidoscope cloud-account nickname or email address [UG23, UG5]. An email
   address fails the `analystID` pattern `^[A-Za-z0-9_.-]+$` and is personal data, so it has to
   be mapped to an analyst code; it cannot be copied.
3. idsummary.csv gives per-night p-values only if the batch wrote **nightly subfolders**. Its
   rows are folders, not nights [UG23, D431].

> **On hold (2026-12-15).** Importer development is paused until the REWI Passive Acoustic
> profile is settled; formats are to be confirmed with real sample files later. Decided
> 2026-12-15: (1) a BirdNET file analysed with no detections gets one whole-file `noise`
> row; (2) a reviewer's taxon for a row the software labelled noise or no ID is
> `changed`, not `added`; (3) calibrated BirdNET scores are written as a separate run, so
> the raw `birdnetConfidence` is kept.

## 1. Inputs

| File | Written by | Required? | Use |
| --- | --- | --- | --- |
| `id.csv` | Auto-ID for Bats batch (Pro licence) [UG23 p.33] | **yes** | recordings, automated identifications, manual review |
| sidecar `kaleidoscope-import.yaml` | the submitter | **yes** | everything in section 4 |
| `idsummary.csv` | same batch [UG23] | no | `presence` (MLE p-values) |
| audio files (WAV / .zc) | detector, or Kaleidoscope outputs | no, recommended | GUANO metadata → deployments, runs, `duration_s`; real MD5 → `fileHash` |
| `meta.csv` | every batch [UG23] | no | MODEL, SERIAL NO, FIRMWARE, LATITUDE/LONGITUDE when the audio is not supplied |
| `settings.ini` | every batch, "snapshot of every setting" [UG23] | no | provenance only; carried as a supplementary file (key names **unverified**, so not parsed in v1) |
| `cluster.csv` | cluster analysis / non-bat mode [UG23] | no; phase 2 | see 2.4 |
| `birdnet.csv` | Kaleidoscope 6.0.1+ with BirdNET [RN] | out of scope | belongs to the BirdNET importer; columns **unverified** |

Kaleidoscope **Lite** writes `meta.csv` but no `id.csv` or `idsummary.csv`: both need a Pro licence (they are starred in the output list in [UG23] p.33).
So Lite output has no automated labels to import. In **Non-Bat Analysis Mode**, Kaleidoscope writes `cluster.csv`
instead of `id.csv`.

### 1.1 id.csv columns and how they vary

The columns come from a user-editable MetaForm since 5.0.0 [RN 5.0.0], and since 5.3.0
the field names can use underscores instead of spaces [RN 5.3.0]. So the importer matches headers
by a normalised name: upper case, with spaces, `_`, `-` and `.` removed and a trailing `*` dropped.

| Canonical | Seen as | Source |
| --- | --- | --- |
| INDIR, OUTDIR | absent in 4.3.1 | [UG5], [UG23], [UNL] |
| FOLDER, IN FILE, CHANNEL, OFFSET, DURATION | stable | all |
| OUT FILE FS, OUT FILE ZC | `OUT FILE` in 4.3.1 | [D431], [UG5] |
| DATE, TIME, HOUR, DATE-12, TIME-12, HOUR-12 | stable; TIME may carry fractions (`05:58:54.200`); microseconds since 5.9.0 | [UNL], [RN 5.9.0] |
| AUTO ID | `AUTO ID` [D431, UG5], `AUTO-ID` [UG23 text], `AUTO ID*` [UNL], `AUTO.ID` (written that way by R) [Dryad] | |
| PULSES, MATCHING, MATCH RATIO, MARGIN | stable | all |
| ALTERNATE 1, ALTERNATE 2 | one `ALTERNATES` column in 4.3.1; each cell may hold several codes separated by `;` | [D431], [UG5] |
| N, Fc, Sc, Dur, Fmax, Fmin, Fmean, TBC, Fk, Tk, S1, Tc, Qual, FILES | call metrics; out of scope for v1 | [UG5] |
| MANUAL ID | stable | all |
| ORGID, USERID, REVIEW ORGID, REVIEW USERID | absent in 4.3.1; the guides spell it `REVIEW ORIGID`, the real file `REVIEW ORGID` | [UG23], [UNL] |
| INFILEMD5 / INPATHMD5, OUTFILEMD5FS / OUTPATHMD5FS, …ZC | name differs between the guides and the real file | [UG5], [UNL] |
| MLE | optional MetaForm column, 5.8.0+, filled from idsummary.csv | [RN 5.8.0] |

**Required** for import: IN FILE, CHANNEL, DATE, TIME and AUTO ID, plus FOLDER when the sidecar maps
deployments by folder. **Optional**: everything else. A missing MANUAL ID column means that
no review run is created.

Which rows id.csv contains has changed between versions: in 4.3.1 it **excluded noise files** but
included NoID files [D431]; the 2023 guide says it lists "all input files" [UG23]; the Pro 5 guide
says "a row for each detected signal" [UG5]. The real 2022 file has `Noise` rows [UNL]. So the importer
must not assume that a file absent from id.csv was never recorded.

### 1.2 idsummary.csv layout

The first N columns are the folder hierarchy, where N is the deepest folder level; `*` means "all subfolders"
(`* *` = overall total) [UG23, D431]. Then come: `Classifier`; one count column per enabled species;
`NOID`; `NOISE`; then "a set of columns for each species detected indicating the calculated
presence P-values" [UG5]. The **exact header text of the p-value columns is unverified**, as is
whether "a set" means one column or several per species. The first real fixture must settle this.
Nightly rows exist only if the batch wrote nightly subdirectories, as NABat's guidance tells users to do
("choose Nightly from the Create subdirectories drop-down menu") [NABat]. The format of the nightly folder names
is **unverified**.

### 1.3 GUANO metadata (from the audio)

Standard fields [GS, WA]: `Make`, `Model`, `Serial`, `Firmware Version`, `Samplerate`, `TE`, `Length`,
`Timestamp`, `Loc Position`, `Filter HP`/`Filter LP` (kHz), `Species Auto ID`, `Species Manual ID`.
Wildlife Acoustics fields: `WA|Song Meter|Audio settings` (JSON per channel: `rate`, `mic`, `gain`, `hpf`,
`trig level`, `trig window`, `trig max len`, `trig min freq`, `trig max freq`, …), `WA|Song Meter|Prefix`;
and on **Kaleidoscope output files only**: `WA|Kaleidoscope|Version`, `WA|Kaleidoscope|Classifier|Version`
("Name and version of the classifier"), `WA|Kaleidoscope|Classifier|Settings` (JSON: `min freq`, `max freq`,
`min dur`, `max dur`, `min calls`, `enhance`, `sensitivity` = `liberal`/`balanced`/`conservative`,
`species` = array of codes) [WA]. The guide's table spells the field `Sample rate`, but its own example
and [GS] use `Samplerate`, so the importer accepts both.

## 2. Mapping

### 2.1 deployments (mostly from the sidecar; see 4)

| Source | REWI field | Transform |
| --- | --- | --- |
| GUANO `Make` / `Model` / `Serial` / `Firmware Version` (or meta.csv MODEL, SERIAL NO, FIRMWARE) | `detectorMake`, `detectorModel`, `detectorSerial`, `firmwareVersion` | most common value over the deployment's files; warn if they differ |
| GUANO `Samplerate` | `samplingFrequency_Hz` | integer |
| GUANO `TE` | `timeExpansionFactor` | default 1 |
| `WA|Song Meter|Audio settings` `gain`, `hpf`, `trig level`, `trig window`, `trig max len`, `trig min/max freq` | `gain_dB`, `highPassFilter_Hz`, `triggerLevel_dB`, `triggerWindow_s`, `maxFileLength_s`, `triggerMin/MaxFrequency_Hz` | channel of the recording; **unverified** that `trig max len` means max file length |
| GUANO `Filter HP` / `Filter LP` | `highPassFilter_Hz` / `lowPassFilter_Hz` | kHz × 1000; only when the Song Meter JSON is absent |
| GUANO `Loc Position` / meta.csv LATITUDE, LONGITUDE | (none) | checked against `sampling_locations`; warn if the point is more than `coordinateUncertainty_m` away |
| file extension / `OUT FILE ZC` | `recordingMode` | `.wav` → `fullSpectrum`, `.zc` → `zeroCrossing` |

### 2.2 recordings and identifications (id.csv, one row = one file or segment)

| Source | REWI table.field | Transform |
| --- | --- | --- |
| FOLDER (+ sidecar) | `recordings.deploymentID` | folder glob → deployment |
| IN FILE | `recordings.fileName` | as written |
| CHANNEL | `recordings.channel` | 0 or 1; anything else is an error |
| DATE + TIME (+ sidecar zone) | `recordings.recordingStart` | see 6.3; fractions of a second truncated |
| GUANO `Length`, else DURATION when OFFSET = 0 for every segment | `recordings.duration_s` | with split files, `max(OFFSET + DURATION)` is a lower bound (warning) |
| MD5 of the audio file's bytes (computed) | `recordings.fileHash` | lowercase hex; **never** from INPATHMD5 |
| (generated) | `recordings.recordingID` | `{deploymentID}-{file stem}-c{channel}`, made to fit the pattern |
| AUTO ID | `identifications.taxonLabel`, `verbatimIdentification` | as written |
| AUTO ID via code lookup (5) | `labelType`, `scientificName` | `Noise` → `noise`; `NoID` → `noID` |
| MARGIN | `classificationScore` + `classificationScoreType = kaleidoscopeMargin` | blank on Noise rows (blank in the source [UNL]); kept as written (`0`) on NoID rows |
| PULSES, MATCHING | `pulseCount`, `matchingPulseCount` | integers |
| ALTERNATE 1, ALTERNATE 2 (or ALTERNATES) | `alternateLabels` | split on `;`, trimmed, without duplicates, joined with `;` |
| OFFSET, DURATION | `intervalStart_s`, `intervalEnd_s` | only when the file was split (some OFFSET > 0 for the file); otherwise blank |
| MATCH RATIO, DATE-12, INPATHMD5, call metrics | (none) | ratio is derivable; DATE-12 checked (6.3); MD5 kept only for matching duplicates |

### 2.3 presence (idsummary.csv)

| Source | REWI field | Transform |
| --- | --- | --- |
| folder columns of a nightly row | `deploymentID`, `nightDate` | deployment folder (sidecar) + night folder name parsed as a date; rows containing `*` skipped |
| species p-value column header | `scientificName` | code lookup; must be a `taxon` |
| p-value cell | `pValue` | 0–1; `NA` or blank → no row |
| species count column | `fileCount` | integer |
| (constant) | `presenceMethod = kaleidoscopeMle`, `classificationRunID` = the automated run | |

### 2.4 cluster.csv (phase 2)

Each row is a detection: CHANNEL, OFFSET, DURATION, Fmin/Fmax, TOP1MATCH, TOP1DIST, MANUAL ID, REVIEW USERID [UG23].
Mapping: interval = [OFFSET, OFFSET + DURATION]; `frequencyLow_Hz`/`frequencyHigh_Hz` from Fmin/Fmax (units
**unverified**: the CSV docs give none, while the GUANO cluster statistics use Hz); `TOP1MATCH` → `taxonLabel`;
`TOP1DIST` → `classificationScore` with type `clusterDistance` (lower is better, 0–2 [UG23]). Cluster names
("cluster 1") are not taxa, so this import is refused unless the sidecar maps each cluster name to a label.

## 3. Runs

One id.csv yields **one automated run**, and **at most one manual run**:

- **Automated run** `RUN-KS-{n}`: `classificationMethod = automated`, `software = kaleidoscopePro`,
  `isPrimary` from the sidecar (default `true`), `softwareVersion` from `WA|Kaleidoscope|Version`,
  `classifierName`/`classifierVersion` by splitting `WA|Kaleidoscope|Classifier|Version` or the idsummary
  `Classifier` cell (the split rule is **unverified**; the sidecar can override it). From the `Classifier|Settings` JSON:
  `sensitivity`; `speciesSet` = `species` codes looked up to scientific names; `settings` = the rest of the
  JSON, unchanged. Without output audio files these come from the sidecar. Note the rename "Bats of North
  America" → "Bats of U.S. and Canada" in 5.7.0 [RN]. `runDate` comes from the sidecar; there is no date in id.csv.
- **Manual review run** `RUN-KS-{n}-REV`, created when any MANUAL ID is filled: `classificationMethod = manual`,
  `reviewsRunID` = the automated run, `reviewScope` from the sidecar (required; the importer cannot know
  how files were chosen), `isPrimary = false`, `software = kaleidoscopePro`, `analystID` from the sidecar
  map of REVIEW USERID values (or `defaultAnalystID`), `runDate` from the sidecar. If REVIEW USERID holds
  several mapped analysts, the sidecar can ask for one manual run per analyst.

**Review rows.** A blank MANUAL ID means "not reviewed" and produces no row. Otherwise the cell is split into
labels (separator from the sidecar, default `;` and `,`; the real separator is **unverified**, since MANUAL ID
is free text [UG23]), each label is looked up, and the labels are compared with the automated row A:

| Automated label (A) | Manual label(s) | Review rows |
| --- | --- | --- |
| taxon/group X | X | `confirmed`, reviews A |
| taxon/group X | Y ≠ X | `changed`, reviews A |
| taxon/group X | X and Y | `confirmed` (X) + `added` (Y) |
| taxon/group X | `Noise` or `NoID` | `rejected` with that label type, reviews A |
| `Noise` / `NoID` | same | `confirmed`, reviews A |
| `NoID` | taxon Y | `changed`, reviews A (the software found a call and could not name it) |
| `Noise` | taxon Y | `changed`, reviews A (decided 2026-12-15: the software called it noise and the reviewer named a species) |
| anything | label that is not in the lookup or the sidecar map | error; nothing is written |

"Same label" means the same `labelType`, `scientificName` and `taxonLabel` (AC09), so a manual `EPFU` against an
automated `EPTFUS` is normalised through the lookup and compared by `scientificName` and `labelType`; `taxonLabel`
then takes the code the automated row used. This is an open question (8). `isVoucher` is set from the sidecar
(a per-file list) only.

## 4. What the importer must be told

id.csv carries no site, station, effort or person. The sidecar (`--config kaleidoscope-import.yaml`) gives:

```yaml
package: {descriptor: datapackage.json, basePackage: ../existing-package}  # sites, sampling locations, taxa come from here
timeZone: America/Los_Angeles      # IANA name, or a fixed offset "-07:00" for a detector kept on standard time
deployments:
  - folder: "STA-01/2026-07*"      # glob on FOLDER (relative to the input root)
    deploymentID: DEP-01
    siteID: SITE-B
    samplingLocationID: STA-01
    deploymentStart: 2026-07-01T19:00:00-07:00
    deploymentEnd: 2026-07-04T06:00:00-07:00     # or "lastFile" to take the last recording, with a warning
    deploymentEndReason: endOfStudy
    targetGroup: bats
    microphoneHeight_m: 3                        # any other deployments field may be given here
runs:
  automated: {classificationRunID: RUN-KS1, isPrimary: true, runDate: 2026-07-10,
              classifierName: Bats of North America, classifierVersion: 5.4.0, sensitivity: balanced}
  review: {classificationRunID: RUN-REV1, runDate: 2026-07-15, reviewScope: flaggedFiles,
           analysts: {"jdoe@example.org": TECH-01}, defaultAnalystID: TECH-01, manualIdSeparators: [";", ","]}
labels: {"40k": "frequencyGroup:40k", "LABO/LASBOR": "taxon:Lasiurus borealis"}   # MANUAL ID free text
noiseRows: keep                    # keep | drop   (decision 9.3: noise optional, noID required)
```

CLI: `python scripts/importers/kaleidoscope.py ID_CSV OUT_DIR --config FILE [--idsummary FILE]
[--audio-root DIR] [--meta-csv FILE] [--settings-ini FILE] [--append]`. `--append` adds a second run
(for example a re-run with a new classifier) to an existing package. Exit 1 on any error, with nothing written,
as in `xlsx_to_package.py`.

## 5. Code lookup (design 4.9)

Codes appear in AUTO ID, ALTERNATE 1/2, MANUAL ID, the idsummary species and p-value headers, and the
`Classifier|Settings` `species` array. They are Kaleidoscope 6-letter bat codes (`EPTFUS`, `LASCIN`,
`MYOLUC` in [UG23] and [UNL]), the specials `Noise` and `NoID`, and in MANUAL ID anything a reviewer typed
(often NABat/SonoBat 4-letter codes, couplets, `HiF`/`LoF`). Whether Kaleidoscope Auto-ID ever writes couplets or
frequency groups is **unverified**. The European and African classifiers use 6-letter codes too
(`NYCLEI` [RN 5.4.7]), so the lookup needs a **code system** column (`kaleidoscope`, `nabat4`,
`birdAlpha4`, …) to keep the 4-letter bat and bird codes apart. The importer resolves a code in this order:
the sidecar `labels` map, then `acoustic-taxon-codes.csv` under the `kaleidoscope` system, then the `nabat4`
system (MANUAL ID only). It fills `labelType` and `scientificName`, adds any missing taxa rows (rank and
higher taxonomy from the lookup), and fails on a code it cannot resolve rather than guess. Specials: `Noise` → `noise`
and `NoID` → `noID` (case-insensitive). A group code maps to `speciesGroup` and, when the group is
within one genus, `scientificName` = the genus (design 4.7). Without the vocabulary, the importer cannot
run except with a complete sidecar `labels` map.

## 6. Edge cases

1. **Noise and NoID.** NoID rows are always written (decision 9.3). Noise rows are kept by default and dropped with
   `noiseRows: drop`, unless the file has a MANUAL ID: then both rows are kept, so the review has a row to point at.
   Files missing from a 4.3.1-style id.csv (noise excluded) are not invented.
2. **Split files.** Several rows share IN FILE and CHANNEL with different OFFSETs. They become one recording with interval
   identifications. A MANUAL ID on a segment reviews that segment's row.
3. **Time zones.** DATE and TIME are the recorder's clock, with no offset. The guide says the timestamp's "UTC offset may
   or may not be included" [UG23], and GUANO allows local, `Z` or offset forms [GS]. Rules: (a) if the GUANO `Timestamp` has an
   offset, use it and check it against DATE/TIME; (b) if it is `Z`, convert it to the sidecar zone and never write `Z` (R02);
   (c) otherwise localise DATE/TIME with the sidecar `timeZone`. A non-existent time (spring forward) or an ambiguous one
   (fall back) is an error unless a fixed offset is given. Whether Song Meters follow daylight saving time is **unverified**,
   so the sidecar must say. `nightDate` is recomputed as the date of (local time − 12 h) and compared with DATE-12 (warn on mismatch).
4. **Channels.** Stereo files give CHANNEL 0 and 1, so two recordings. A channel above 1 is an error (schema maximum 1).
   The 5.4.7 fix for cluster.csv showing channel 0 instead of 1 [RN] means older cluster.csv files can't be trusted for channel.
5. **Re-runs.** Kaleidoscope renames an earlier CSV to `.bak#` rather than overwrite it [UG23]. The importer refuses `*.bak*`
   files unless they are named explicitly. A second id.csv for the same files is a second automated run (`--append`), and the
   sidecar marks which one is primary (AC10). Deterministic IDs make re-import idempotent.
6. **Duplicates.** The same IN FILE in two folders of one deployment collides on `deploymentID + fileName + channel`, so
   it is an error that names both folders. An identical row (same folder, file, channel and offset) appearing twice is
   dropped with a warning. A copied file with a different name is caught by the content MD5, if the audio was supplied.
7. **Bulk-copied Manual IDs.** "Copy all TOP1MATCH or AUTO ID values to MANUAL ID" exists since 5.1.4 [RN]. If every
   MANUAL ID equals its AUTO ID, warn that the review may be a bulk copy and require `reviewScope` to be confirmed.
8. **Files outside a deployment** (AC05) are an error that lists them. Gaps of one or more nights with no files inside a
   deployment are reported as possible splits (design 4.3).
9. **Spreadsheet-mangled CSVs.** Dates written `M/D/YYYY`, or lost leading zeros, are detected and rejected with a message.
   Encoding: UTF-8 with or without a byte-order mark, and Windows-1252 as a fallback.
10. **Paths.** INDIR and OUTDIR contain absolute local paths with user names [UNL]. They are never written to the package.

## 7. Test plan

Fixtures go in `scripts/importers/tests/kaleidoscope/`, synthetic, with no audio except two tiny WAVs carrying GUANO:

- `v431/`: `AUTO ID`, `ALTERNATES`, `OUT FILE`, no noise rows;
- `v5/`: `AUTO ID`, ALTERNATE 1/2, INFILEMD5, REVIEW USERID;
- `v5-star/`: header copied from [UNL] (`AUTO ID*`, `INPATHMD5` in base64, `REVIEW ORGID`, fractional TIME, Noise/NoID rows);
- `underscore/`: MetaForm with underscores; `r-mangled/`: `AUTO.ID`, `MANUAL.ID`;
- `review/`: every row of the table in section 3;
- `split/`: split segments; `stereo/`: two channels; `idsummary-nightly/` and `idsummary-flat/`.

The golden test rebuilds `examples/example-bats` (without the SonoBat run) from a fixture and compares the CSVs.
Every output is then checked with `frictionless validate` and `scripts/checks.py`.

Cases where the importer must refuse, each with its own test: no sidecar; a FOLDER matching no deployment or two;
no time zone; a `Z` GUANO timestamp written as `Z`, which must never appear in output; a non-existent or ambiguous DST time; a
recording outside its deployment (AC05); a missing `deploymentEndReason` (AC02); an unknown code in AUTO ID or MANUAL ID;
REVIEW USERID not mapped and no default (AC12); no `reviewScope` with a review (AC07); two primary runs (`--append`, AC10);
the same file in two folders; CHANNEL 2; an idsummary night outside the deployment; a p-value outside 0–1; INPATHMD5
offered as `fileHash` (it must stay blank). Warnings, also tested: bulk-copied Manual IDs; DATE-12 mismatch; GUANO
serials differing within a deployment; a night gap.

## 8. Open questions and sources

1. The design maps `INFILEMD5` → `fileHash` (4.5, 7). That is a path hash (see the top of this outline); should the
   design text change to "MD5 of the file content, computed by the importer"?
2. `Noise` → taxon by a reviewer: `added` (proposed) or `changed`? `NoID` → taxon: `changed` (proposed)?
   `review-outcomes` defines `changed` as "a different taxon or group", which does not literally cover NoID.
3. A manual label in a different code system than the automated one: should `taxonLabel` keep the reviewer's code (AC09 would
   then call a same-species review `changed`) or the automated code (proposed)?
4. Should MARGIN `0` on NoID rows be written, or left blank?
5. Since 5.8.0, id.csv can carry an `MLE` column. Should it be accepted as a presence source when idsummary.csv is missing?
6. Items still **unverified**, to settle with a real recent export: the idsummary p-value header format; the nightly folder
   name format; the `settings.ini` keys; the MANUAL ID separator; whether Song Meter timestamps carry an offset or follow
   DST; `classifierName`/`Version` splitting; the cluster.csv Fmin/Fmax units; the Kaleidoscope 6.x `birdnet.csv` columns;
   and the meaning of the `*` in `AUTO ID*`.

Sources:

- [UG23] Wildlife Acoustics, *Kaleidoscope User Guide*, last updated 08/08/2023 (pp. 28–29 metadata, 33 outputs, 45–47 id.csv, 135–141 file reference, 149–150 MLE, 151–159 GUANO): https://media.nhbs.com/manuals/Kaleidoscope-User-Guide.pdf
- [UG5] Wildlife Acoustics, *Kaleidoscope Pro 5 User Guide* (pp. 93–95 id.csv, idsummary.csv): http://condor.wildlifeacoustics.com/Kaleidoscope.pdf
- [D431] *Kaleidoscope 4.3.1 Documentation* (2017), pp. 18–23: http://media.nhbs.com/equipment/Kaleidoscope%204.3.1%20Documentation.pdf
- [RN] Kaleidoscope Pro release notes (to 6.0.2, 2026-10-30): https://www.wildlifeacoustics.com/release-notes/kaleidoscope-pro
- [WA] Wildlife Acoustics GUANO Metadata Namespace: https://www.wildlifeacoustics.com/SCHEMA/GUANO.html
- [GS] GUANO specification 1.0: https://github.com/riggsd/guano-spec/blob/master/guano_specification.md
- [UNL] Real Kaleidoscope id.csv (Barta-C-15, 2022): https://sandy.unl.edu/nanna/record/11/files/Barta-C-15.csv?withWatermark=0&withMetadata=0&registerDownload=1&version=1
- [Dryad] Dataset README with `AUTO.ID` / `MANUAL.ID` variants: https://datadryad.org/dataset/doi:10.5061/dryad.x0k6djhrp
- [NABat] Processing Acoustic Data in Kaleidoscope Pro: https://www.nabatmonitoring.org/resources/kaleidoscope-pro-guidance
- Vigie-Chiro script reading `AUTO ID*`: https://rdrr.io/github/cesco-lab/Vigie-Chiro_scripts/src/misc/verbatim/SummaryKaleidoscopeUS.R
