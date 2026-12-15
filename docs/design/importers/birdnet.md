# Importer outline: BirdNET-Analyzer → REWI Passive Acoustic

Status: **outline, not built** (2026-12-14). Target: `profiles/rewi-passive-acoustic/`
1.0.0. Code will live in `scripts/importers/birdnet.py` (portal-neutral Python that
writes a package folder, like `scripts/xlsx_to_package.py`).

Facts about BirdNET-Analyzer below were read from its source at the release tags
(`git show <tag>:birdnet_analyzer/...`) and from its docs in the same repository [1–4].
Anything not read there is marked **unverified**.

**Version landscape.** v3.0.0 (released 2026-12-02) is current; before it come v2.4.0
(2025-11-07), v2.0.0–v2.3.0 (2025), and 1.x (up to v1.5.1, 2024-12) [5]. v3.0.0
changed the output formats, the default model (BirdNET 3.0, 11,725 classes, scores
not comparable with 2.4), and the parameters file name [3]. The design doc's
`birdnet.analyze-params.csv` is the v3 name; v2.x wrote `BirdNET_analysis_params.csv`.

> **On hold (2026-12-15).** Importer development is paused until the REWI Passive Acoustic
> profile is settled; formats are to be confirmed with real sample files later. Decided
> 2026-12-15: (1) a BirdNET file analysed with no detections gets one whole-file `noise`
> row; (2) a reviewer's taxon for a row the software labelled noise or no ID is
> `changed`, not `added`; (3) calibrated BirdNET scores are written as a separate run, so
> the raw `birdnetConfidence` is kept.

## 1. Inputs

### Result types (`--rtype`, several allowed)

v3 writes **one combined file per type** in the output folder by default; with
`--split_tables`, one file per audio file instead (`<relative path without
extension><suffix>`), and a file with no detections still gets a header-only file.
v2.x did the opposite: per-file files by default, combined ones only with
`--combine_results` [3, core.py `_RESULT_FILES`].

| `--rtype` | Combined file | Per-file suffix | Separator |
| --- | --- | --- | --- |
| `table` (Raven, the default) | `BirdNET_SelectionTable.txt` | `.BirdNET.selection.table.txt` | tab |
| `csv` | `BirdNET_CombinedTable.csv` | `.BirdNET.results.csv` | comma |
| `kaleidoscope` | `BirdNET_Kaleidoscope.csv` | `.BirdNET.results.kaleidoscope.csv` | comma |
| `audacity` | `BirdNET_AudacityLabels.txt` | `.BirdNET.results.txt` | tab, no header |
| `parquet` (v3 only) | `BirdNET_CombinedTable.parquet` | `.BirdNET.results.parquet` | — |
| `r` (1.x and v2.0.0 only) | `BirdNET_RTable.csv` | `.BirdNET.results.r.csv` | comma |

Exact columns, in file order:

| Format | v3.0.0 | v2.0–v2.4 (and 1.x) |
| --- | --- | --- |
| Raven table | `Selection, Begin Time (s), End Time (s), Common Name, Scientific Name, Species Code, Confidence, View, Channel, File Offset (s), Low Freq (Hz), High Freq (Hz), Begin Path` | `Selection, View, Channel, Begin Time (s), End Time (s), Low Freq (Hz), High Freq (Hz), Common Name, Species Code, Confidence, Begin Path, File Offset (s)` (no scientific name) |
| csv | `Start (s), End (s), Scientific name, Common name, Confidence, File` + optional `--additional_columns` from `lat, lon, week, overlap, sensitivity, min_conf, species_list, model` | same six; additional columns in v2.x; none in 1.x |
| kaleidoscope | `INDIR, FOLDER, IN FILE, OFFSET, DURATION, TOP1MATCH` (common name), `TOP1DIST` (confidence) | `INDIR, FOLDER, IN FILE, OFFSET, DURATION, scientific_name, common_name, confidence, lat, lon, week, overlap, sensitivity` |
| audacity | start, end, `Scientific name_Common name`, confidence | start, end, `Scientific name, Common name`, confidence |
| parquet | as csv (typed: times float32, confidence float32) | — |
| r (1.x, v2.0.0) | — | `filepath, start, end, scientific_name, common_name, confidence, lat, lon, week, overlap, sensitivity, min_conf, species_list, model` |

Other format facts that matter to an importer:

- v3 writes confidences with all digits (`0.81405586`); v2.x rounded to 4 decimals [3].
- **Combined Raven tables run their times on across files**: `Begin Time (s)` and
  `End Time (s)` add the durations of all earlier files *in path order, including files
  without detections*; `File Offset (s)` is the start within the file. Within-file end
  = `File Offset (s)` + (`End Time` − `Begin Time`). True in v2.x and v3 [3, core.py
  `_RavenRows`].
- Raven `Channel` is always `1`, `View` always `Spectrogram 1`; `Low/High Freq (Hz)` is
  the band-pass or model range, not the call's band. `Species Code` is the eBird code
  where one is found, else the label itself (about half the 3.0 classes) [3].
- v3 Kaleidoscope output has **no scientific name**; v3 docs say to use csv for that [3].
- Audacity labels name no audio file; only usable per file (`--split_tables`) [4].

### Recommendation

1. **First: `csv` (combined or split), v2.0+ and v3.** It has the scientific name in
   every version, within-file times, one row per detection, and a file path. Ask users
   to run with `--rtype csv table --additional_columns lat lon week overlap
   sensitivity min_conf species_list model`.
2. **Second: Raven `table`, v2.x and v3**, because it is the default and what people
   review in Raven. Needs the eBird-code → scientific-name lookup for v2.x tables
   (which have only `Common Name` and `Species Code`) and the cumulative-time fix.
3. **Third: `parquet`** (v3) for very large runs: same columns as csv, read with
   pyarrow by row group.
4. **Not supported**: `audacity` (no file, no scientific name in 2.x), v3
   `kaleidoscope` (common name only); v2.x `kaleidoscope` and 1.x `r` only if a real
   dataset needs them. Detect the format and version from the header row, not the
   file name, and refuse unknown headers with the header printed.

### The parameters file

| | v3.0.0 | v2.0–v2.4 | 1.x |
| --- | --- | --- | --- |
| Name | `birdnet.analyze-params.csv` | `BirdNET_analysis_params.csv` | none written (**unverified** for releases before 1.3) |
| Layout | two columns `Parameter,Value`, one row per parameter, UTF-8 with BOM | one header row of parameter names, one row of values | — |
| Written | always by the CLI; by Python `analyze()` only with `save_params=True` | always | — |

v3 rows, in order [3, params.py `ANALYSIS_PARAMS`]: `Model` (`birdnet`/`perch`),
`BirdNET version` (`3.0` or `2.4`; a custom classifier's base version), `Segment
length`, `Sample rate`, `Segment overlap`, `Bandpass filter minimum`, `Bandpass filter
maximum`, `Merge consecutive detections`, `Audio speed`, `Minimum confidence`,
`Sensitivity`, `Top N`, `Batch size`, `Number of workers`, `Number of producers`,
`Device`, `Result type(s)`, `Additional columns`, `Latitude`, `Longitude`, `Week`,
`Species filter threshold`, `Species list file`, `Minimum confidence per species file`,
`Locale`, `Custom classifier path`, `Custom classifier species list`, `Split tables`.

v2.x columns [v2.4.0 `analyze/utils.py save_analysis_params`]: `File splitting
duration`, `Segment length`, `Sample rate`, `Segment overlap`, `Minimum Segment
length`, `Bandpass filter minimum`, `Bandpass filter maximum`, `Merge consecutive
detections`, `Audio speed`, `Custom classifier path`. **v2.x does not record min_conf,
sensitivity, lat/lon/week, the species list or the model version** [3]; these come
from csv `--additional_columns` (or v2.x Kaleidoscope columns), else from the user.

Neither version records **the BirdNET-Analyzer software version**, **the contents** of
the species list (only its path), or **which geo model** filtered by location (v3 uses
geo 4.0 for BirdNET 3.0 and geo 2.4 for 2.4 [3]). A location-filtered run records
lat/lon/week but not the resulting species set.

## 2. Mapping

One source row (one window × species) → one `identifications` row. Column names are
the v3 csv ones; Raven equivalents in brackets.

| Source | REWI field | Transform |
| --- | --- | --- |
| `File` [`Begin Path`] | `identifications.recordingID` | normalise path (case, separators) relative to the audio root; look up the `recordings` row built in section 5 |
| `Start (s)` [`File Offset (s)`] | `intervalStart_s` | as written |
| `End (s)` [`File Offset` + `End` − `Begin`] | `intervalEnd_s` | clamp to `duration_s` within 0.01 s (AC13); report larger overruns |
| `Scientific name` [`Scientific Name`; v2.x: code lookup] | `scientificName` | through the taxon map (below); blank for non-species classes |
| `Scientific name_Common name` | `taxonLabel` | the model label, rebuilt with `_` |
| original cells | `verbatimIdentification` | `Scientific name` + `_` + `Common name` as exported (Raven 2.x: `Common Name` + ` / ` + `Species Code`) |
| — | `labelType` | `taxon` for species; `noise` for non-species classes; see section 6 |
| `Confidence` [`Confidence`] | `classificationScore` | unchanged (string-preserved, no re-rounding) |
| — | `classificationScoreType` | `birdnetConfidence` |
| — | `classificationProbability` | blank; see the calibration note below |
| `Low/High Freq (Hz)` | `frequencyLow_Hz`, `frequencyHigh_Hz` | **leave blank**: the band-pass range, not the call's |
| — | `classificationRunID` | the run built in section 3 |
| — | `identificationID` | deterministic: `<runID>-<recordingID>-<start>-<n>` or a counter in sorted source order, so a re-import gives the same IDs |
| — | `pulseCount`, `matchingPulseCount`, `alternateLabels`, `review*`, `isVoucher` | blank (`alternateLabels` stays blank: other species in the same window are rows of their own, not alternates) |

**Taxon map.** BirdNET labels are `Scientific name_Common name` (split on the first `_`)
[3]. BirdNET 2.4 has 11 non-species classes where the scientific name equals the common
name: `Dog`, `Engine`, `Environmental`, `Fireworks`, `Gun`, `Human non-vocal`, `Human
vocal`, `Human whistle`, `Noise`, `Power tools`, `Siren` (read from the 2.4 label file).
BirdNET 3.0 has 16 "other sounds" classes and treats humans as *Homo sapiens* [3]; their
exact labels are **unverified** (the label file ships with the `birdnet` library, not
this repo). Species labels are matched to `taxa.scientificName`; the importer writes the
`taxa` rows it needs and lists names that need a check (the 3.0 taxonomy renamed some,
e.g. `Accipiter cooperii` → `Astur cooperii` [3]). Some 2.4 insect labels repeat the
scientific name as the common name (`Gryllus assimilis_Gryllus assimilis`), so "same
on both sides" does not mean non-species: use an explicit list.

**Calibration.** Without one, `classificationProbability` stays blank. Rule AC11 allows a
probability only when `classificationScoreType` is `calibratedProbability`, which would
replace the raw confidence on that row. Proposal: a calibration (per-species logistic
regression, Wood & Kahl 2024 [6]) is written as a **second automated run**
(`isPrimary` false unless chosen) whose rows carry `calibratedProbability`, with the
coefficients' source named in its `settings`; the BirdNET run keeps the raw scores.
See open question 3.

## 3. Runs

One BirdNET analysis (one output folder, one params file) → one `classification_runs`
row:

| Field | Value |
| --- | --- |
| `classificationMethod` | `automated` |
| `software` | `birdnetAnalyzer` |
| `softwareVersion` | from the user (not in any output); the importer may guess `≥3.0` from the file names and header and says it guessed |
| `classifierName` | `BirdNET` + model, e.g. `BirdNET+ V3.0 Global 12K`, `BirdNET_GLOBAL_6K_V2.4`, `Perch v2`; for a custom classifier the `.tflite` file name |
| `classifierVersion` | `BirdNET version` (`3.0`, `2.4`); v2.x: `model` column or user |
| `sensitivity` | `Sensitivity` as text (`1.0`); blank for Perch. Note: since 2.0 sensitivity shifts scores, in 1.x it changed the slope [3] |
| `minimumScore` | `Minimum confidence` (v3), `min_conf` column (v2.x), else user. If `Minimum confidence per species file` is set, minimumScore is the global value and the file goes into `settings` |
| `speciesSet` | the species list file's contents, read and mapped to scientific names, if the user supplies the file; blank for the full model or a location filter |
| `settings` | JSON of every params row not mapped above (overlap, bandpass, merge, audio speed, top N, lat/lon/week, species filter threshold, locale, classifier paths, segment length) plus the source format and file names |
| `runDate` | from the user, else the params file's modification date (flagged as a guess) |
| `isPrimary` | `true` unless the user names another primary run (AC10) |

**Several runs in one package.** Each output folder is one run; a user who ran 2.4 and
3.0 on the same files imports two runs and picks one primary.

**Review runs.** A manual review becomes a second `classification_runs` row:
`classificationMethod` `manual`, `reviewsRunID` = the BirdNET run, `reviewScope`
(user-given; BirdNET's own review workflow samples per species, so usually
`randomSample` or `other`), `software` `raven` or `birdnetAnalyzer`, `analystID`
(required, AC12), `isPrimary` false. Two sources:

- **Raven Pro.** The reviewer opens the selection table, adds a column (name chosen by
  the lab, e.g. `Verified`, `Correct`, `Manual ID`) and may draw new selections.
  The importer takes `--review-column NAME` and a value map, e.g. `y→confirmed,
  n→rejected`, any other species label → `changed`. Each reviewed selection is
  matched to its automated row by (`Begin Path`, `File Offset (s)`, original label);
  unmatched new selections become `added` rows with their drawn interval and frequency
  band. Rows with an empty review cell are not reviewed and get no review row. Whether
  Raven keeps `Begin Path` / `File Offset (s)` filled for newly drawn selections is
  **unverified**.
- **BirdNET GUI "Review" tab.** Segments are cut to
  `<species folder>/<conf:.3f>_<n>_<file stem>_<start:.2f>s_<end:.2f>s.wav` and the
  reviewer moves them into `Positive` / `Negative` subfolders [3, segments/utils.py,
  gui/review.py]. Positive → `confirmed`, Negative → `rejected` with `labelType`
  `noise`; matched on file stem + start (rounded to 0.01 s) + species. Lower priority.

## 4. What the importer must be told

BirdNET output knows files and seconds, nothing about where, when or why. The importer
needs, per package: sites, sampling locations, deployments; which audio file belongs to which
deployment; each file's start time with offset; the target group; run metadata missing
from the params file. Proposal: a **sidecar YAML** (repeatable, checked into a project),
with CLI flags only for paths.

```
python scripts/importers/birdnet.py RESULTS_DIR OUTPUT_DIR \
    --config birdnet-import.yaml [--audio-root AUDIO_DIR] [--format csv|table|parquet]
    [--review RAVEN_TABLE --review-column Verified --analyst TECH-01] [--dry-run]
```

```yaml
core:                       # core tables, from a filled workbook or CSVs
  workbook: site-and-deployments.xlsx       # sites, sampling locations, deployments (xlsx_to_package)
deployments:                # which files belong to which deployment
  - deploymentID: DEP-01
    audio: "S01/**/*.wav"                   # glob relative to --audio-root
  - deploymentID: DEP-02
    audio: "S02/**/*.WAV"
time:
  source: filename                          # filename | guano | wav-comment
  pattern: "(?P<date>\\d{8})_(?P<time>\\d{6})"   # Song Meter / AudioMoth style
  fileClock: "-07:00"                       # offset of the recorder clock (UTC: "+00:00")
  writeOffset: "-07:00"                     # offset REWI writes (local standard time)
run:
  classificationRunID: RUN-BN1
  softwareVersion: 3.0.0
  runDate: 2026-08-02
  speciesListFile: species_list.txt         # optional; fills speciesSet
  isPrimary: true
targetGroup: birds                          # checked against deployments.targetGroup
taxa:
  nonSpecies: noise                         # noise | drop
  rename: {"Astur cooperii": "Accipiter cooperii"}   # to the names in taxa
noDetections: noiseRow                      # noiseRow | none (open question 1)
calibration: null                           # or a CSV of per-species coefficients
```

**Recording start times.** REWI needs local time with a `±hh:mm` offset, never `Z`
(rule R02). Sources, in order of preference:

1. GUANO `Timestamp` in the WAV (Wildlife Acoustics, some others): ISO 8601, may carry
   an offset; the GUANO spec "very strongly recommends" one but also allows local time
   without it [7]. Use the offset when present; otherwise apply `fileClock`.
2. File name: Song Meter `PREFIX_YYYYMMDD_HHMMSS.wav` and AudioMoth
   `YYYYMMDD_HHMMSS.WAV` (older AudioMoth firmware: 8 hex digits, a Unix time) [8].
   Names carry no offset. AudioMoth stamps in the time zone set in its configuration
   app, UTC unless the user picked local time; Song Meters use the clock's local time.
   Both claims are **unverified** against the makers' manuals, so `fileClock` is
   required, never assumed.
3. AudioMoth WAV comment (e.g. "Recorded at … (UTC)") — format **unverified**.

The importer converts from `fileClock` to `writeOffset`, writes e.g.
`2026-07-01T22:15:03-07:00`, and checks AC05 (within the deployment) before writing.

## 5. Recordings

BirdNET's combined csv/parquet lists **only files with detections**. v3 writes no
`nocall` rows and no `BirdNET_SelectionTable.list.txt`; v2.x per-file Raven tables
held a dummy `nocall` row (`Confidence` 1.0, 0–3 s) for an empty file, dropped when
combining [3, v2.4.0 `generate_raven_table`]. So:

- **The importer must scan the audio folder** (`--audio-root`, globs per deployment).
  Each audio file → one `recordings` row: `fileName` (basename), `channel` 0 (BirdNET
  analyses one channel per file; how it mixes stereo is **unverified**), `duration_s`
  and `fileHash` (MD5) from the file, `recordingStart` from section 4. Reading headers
  only (soundfile) keeps this fast; MD5 reads every byte, so it is optional
  (`--hash`).
- Cross-checks: every file named in the results must be found (else error); files
  found but not in the results are "analysed with no detections" only if BirdNET read
  them. v3 logs unreadable files but writes no list of them; with `--split_tables`
  every analysed file has its own result file, which is the best evidence. Without
  either, the importer warns that it assumes every scanned file was analysed.
- Without the audio (results only), the importer can still build recordings for files
  with detections when the user gives durations, and must say that empty files are
  missing.
- Effort is not built here: it comes from `deployments` (design 4.3).

## 6. Edge cases

- **Overlapping windows** (`--overlap` > 0): windows of 3 s every 3 − overlap s; one
  call yields several rows. Keep them all; AC13 allows overlapping intervals. Counts of
  rows are not counts of calls; the run's `settings` records the overlap.
- **Several species per window**: one row each (no `alternateLabels`). The final answer
  (4.10) for that interval is all of them.
- **Merged detections** (`--merge_consecutive` > 1): intervals longer than 3 s, with the
  mean confidence (v3: of all merged segments; v2.4: of the top three [3]). Recorded in
  `settings`; review matching must use the merged interval.
- **Last window**: v2.4 clamps the end to the file length and rounds times to 0.01 s;
  v3's behaviour is in the `birdnet` library (**unverified**). Clamp within 0.01 s.
- **`--audio_speed` ≠ 1**: times are already in original-file seconds in v2.4 (the
  chunker multiplies by the speed); assumed the same in v3 (**unverified**).
- **Non-species classes** (`Engine`, `Dog`, `Human vocal` …): `noise` rows with
  `taxonLabel` kept, or dropped (`taxa.nonSpecies: drop`). *Homo sapiens* in 3.0 is a
  species label: map it to `noise` too unless the project wants people recorded.
- **Non-target taxa** (frogs, insects in a `birds` deployment): ordinary `taxon` rows;
  the warehouse filters by group.
- **Large outputs** (millions of rows): stream the csv row by row (csv module, not a
  whole-file DataFrame), read parquet by row group, write `identifications.csv`
  incrementally, keep only the path → recordingID map and taxon map in memory. Taxon
  rows are deduplicated by name. Validation is asynchronous in the portal (design 6).
- **Combined Raven times**: never use `Begin Time (s)` as a within-file time.
- **Custom classifiers**: `Custom classifier path` set → `classifierName` = file name,
  `classifierVersion` = user-given, base version in `settings`. Labels may not be
  `Scientific_Common` (a custom label such as `Ruffed Grouse drumming`): require a
  label map in the YAML; unmapped labels are refused and listed, since guessing a
  taxon is worse than stopping.
- **Perch v2** (via BirdNET-Analyzer): 5-s windows, scientific names only, softmax
  scores. Needs its own score type (`acoustic-score-types` has none); refuse until one
  is added.
- **Mixed versions** in one folder (old per-file results beside new combined ones):
  v3 docs warn of exactly this [3]; refuse if both are present.
- **Paths**: `File`/`Begin Path` are as BirdNET saw them (absolute or relative is
  **unverified**), maybe from another computer or OS. Match on the path relative to the
  common root, falling back to the basename when unique.

## 7. Test plan

Fixtures in `scripts/importers/tests/fixtures/birdnet/`, small and hand-written from the
header formats above (no real audio: tiny generated WAVs of a few seconds, silent, with
known durations and GUANO timestamps):

- `v3-csv-combined/`: `BirdNET_CombinedTable.csv` with additional columns,
  `birdnet.analyze-params.csv` (with BOM), 3 audio files, one with no detections, one
  window with two species, one `Engine_Engine` row.
- `v3-raven-combined/`: same detections as a selection table, cumulative times; must
  import to identical `identifications` (except `verbatimIdentification`).
- `v3-split/`: `--split_tables` per-file csvs including a header-only file.
- `v24-csv-split/` and `v24-raven-split/`: v2.4 per-file files, a `nocall` row, the
  one-row-per-column params file; v2.x Raven has only codes (lookup test).
- `v3-parquet/`: the same detections as parquet.
- `raven-review/`: the v3 table with a `Verified` column (`y`, `n`, a changed species,
  a blank) and one drawn selection → confirmed, rejected, changed, not reviewed, added.
- `sidecar.yaml` variants for each time source.

Expected outputs are full packages that must pass `frictionless validate` and the REWI
checks (AC05, AC06, AC10, AC11, AC13).

Invalid inputs, each with a precise message and no package written:

- unknown header (e.g. v3 Kaleidoscope); audacity file; mixed per-file and combined;
- a result file naming an audio file not under `--audio-root`;
- no `fileClock` and no offset in GUANO; a filename the pattern does not match;
- a recording start outside its deployment (AC05);
- `intervalEnd_s` past `duration_s` by more than 0.01 s;
- a species not in the taxon map when strict; a custom-classifier label without a map;
- two primary runs for the same recordings; a review without `--analyst` (AC12);
- a Raven review row that matches no automated row and has no interval;
- a Perch run.

Round-trip check: import → package → count of identifications equals source rows
(minus dropped non-species and `nocall` rows), per file and in total.

## 8. Open questions

1. **Files with no detections.** Decision 9.3 makes `noID` rows required and `noise`
   optional, but BirdNET never says "an unidentified call", so `noID` does not fit. Should
   an analysed file without detections get one whole-file `noise` row (comment "no
   detection ≥ minimumScore"), so every analysed file has an answer in 4.10 and AC10
   applies, or no row (the recording row plus the run's `minimumScore` say enough)? The
   outline defaults to `noiseRow`; "no detection above a threshold" is weaker than the
   vocabulary's "no call of the target group".
2. **Non-species classes**: `noise` rows, or dropped? Is *Homo sapiens* noise?
3. **Calibration vs AC11**: AC11 makes a calibrated row lose its raw `birdnetConfidence`.
   Separate derived run (proposed), or relax AC11 to allow a probability beside a raw
   score when the run's `settings` names the calibration?
4. **Perch** through BirdNET-Analyzer: add a score type (`perchSoftmax`) or exclude?
5. Should `speciesSet` hold a location-filtered list, which BirdNET does not write out?
   (It could be regenerated with `birdnet_analyzer.species` for the same lat/lon/week and
   geo model, but that is a reconstruction.)
6. `frequencyLow_Hz`/`High_Hz` from Raven: blank (proposed) or the band-pass range?
7. Is a per-file `fileHash` worth reading every byte of terabytes of audio?
8. Unverified, to check against real output before building: v3 path form in
   `File`/`Begin Path`; v3 end of the last window; stereo handling; BirdNET 3.0 sound
   class labels; Raven Pro's columns for newly drawn selections; AudioMoth and Song
   Meter clock conventions; params file in 1.x before 1.3.

## Sources

1. BirdNET-Analyzer repository: <https://github.com/birdnet-team/BirdNET-Analyzer>;
   v3.0.0 writers `birdnet_analyzer/analyze/core.py`, `config.py`, `params.py`:
   <https://github.com/birdnet-team/BirdNET-Analyzer/tree/v3.0.0/birdnet_analyzer>
2. v2.4.0 writers and params: <https://github.com/birdnet-team/BirdNET-Analyzer/blob/v2.4.0/birdnet_analyzer/analyze/utils.py>;
   v1.5.1: <https://github.com/birdnet-team/BirdNET-Analyzer/blob/v1.5.1/birdnet_analyzer/analyze.py>
3. Breaking changes (v3.0.0 vs v2.4.0, and 1.x): <https://github.com/birdnet-team/BirdNET-Analyzer/blob/v3.0.0/docs/breaking-changes.rst>;
   models: <https://github.com/birdnet-team/BirdNET-Analyzer/blob/v3.0.0/docs/models.rst>;
   what's new: <https://github.com/birdnet-team/BirdNET-Analyzer/blob/v3.0.0/docs/whats-new.rst>
   (published at <https://birdnet-team.github.io/BirdNET-Analyzer/>)
4. Segment review: <https://github.com/birdnet-team/BirdNET-Analyzer/blob/v3.0.0/docs/best-practices/segment-review.rst>
5. Releases: <https://github.com/birdnet-team/BirdNET-Analyzer/releases>
6. Wood & Kahl (2024), cited by the BirdNET docs for calibrating confidence per species
   (title not checked here): <https://doi.org/10.1007/s10336-024-02144-5>
7. GUANO specification: <https://github.com/riggsd/guano-spec/blob/master/guano_specification.md>
8. AudioMoth file names (seewave `audiomoth()`): <https://rdrr.io/cran/seewave/man/audiomoth.html>;
   RFCx AudioMoth configuration: <https://help.rfcx.org/devices/field-recorders/configuring-your-audiomoth/>
