# Importer outline: SonoBat → REWI Passive Acoustic

Status: **outline, not built** (2026-12-14). Target: `profiles/rewi-passive-acoustic/`,
design in [rewi-passive-acoustic.md](../rewi-passive-acoustic.md) (sections 4.5–4.10, 7).
Code will go in `scripts/importers/sonobat.py` (portal-neutral Python, same output
conventions as `scripts/xlsx_to_package.py`).

Confidence markers used below: **verified** (a cited source shows it), **inferred**
(follows from cited sources but is not stated), **unverified** (not found in any source,
so it needs a real sample file). SonoBat's public documentation is thin, and none of
the sources show a complete raw header row from SonoBat 30. Real files from the user are
needed before any parser is written (section 8).

> **On hold (2026-12-15).** Importer development is paused until the REWI Passive Acoustic
> profile is settled; formats are to be confirmed with real sample files later. Decided
> 2026-12-15: (1) a BirdNET file analysed with no detections gets one whole-file `noise`
> row; (2) a reviewer's taxon for a row the software labelled noise or no ID is
> `changed`, not `added`; (3) calibrated BirdNET scores are written as a separate run, so
> the raw `birdnetConfidence` is kept.

## 1. Inputs

### 1.1 Versions

| Version | Where results live | Confidence |
| --- | --- | --- |
| SonoBat 3.2.x (e.g. 3.2.2) | SonoBatch run writes a **tab-delimited `.txt`** file-by-file sheet, a summary sheet and a site-by-site / night-by-night sheet [S4]; guides describe them as "Batch Summary", "Batch Classify" and "Nightly Summary" [S3]. The FAQ names the outputs `SonoBatch-Classify` and `SonoBatch-Summary` [S5] | verified |
| SonoBat 4.x (4.2.1 in the NABat guide, 4.4.5 in [S9]) | the same SonoBatch sheets with the newer `SppAccp` columns; NABat says the export is `.txt`, to be converted to CSV [S8] | verified for the column names below, unverified for the full header |
| SonoBat 30 (current; builds 2025–2026, the only version still updated [S7]) | batch classification **writes results into the WAV files**; "No spreadsheet output is automatically created" [S1]. Tables come from the SonoVet **Vetting Table** export ("Use Current Layout" → Save to File), with a **user-configurable column layout**. Exports are `.txt` in [S1, S2]; since SonoBat 30.2 "the Vetting Table now exports all reports in .csv" [S6] | verified |

Regional classifier modules are dated codes, e.g. `[c20260607]` for the US west and
`[c20260527]` for the Northeast and Midwest [S6]. Region and sub-region species lists
are at sonobat.com/regions [S1]. In SonoBat 30 the region can be switched in the
vetting table **after** batch classification, to give results from a different species
set [S1]. So the classifier that produced an export is the one selected at export
time, and that may not be the one chosen at batch time (inferred).

### 1.2 File-level classification sheet (SonoBatch / Vetting Table export)

**SonoBat 4.x columns** (descriptions from the README in [S9], SonoBat 4.4.5):
`Path`, `Filename`, `HiF`, `LoF`, `SppAccp`, `Prob`, `#Maj`, `#Accp`, `~Spp`, `~Prob`,
`Fc mean`, `Fc StdDev`, `Dur mean`, `Dur StdDev`, `calls/sec`, `mean HiFreq`,
`mean LoFreq`, `mean UpprSlp`, `mean LwrSlp`, `mean TotalSlp`, `Mean PrecedingIntvl`.
- `SppAccp`: "Species identification accepted based on Prob, #Maj and #Accp".
- `Prob`: "probability of pulses attributed to SppAccp", a discriminant probability, not calibrated.
- `#Maj`: pulses that agree with SppAccp. `#Accp`: pulses accepted for species identification.
- `~Spp` / `~Prob`: "suggested species classification if Prob, #Maj, #Accp are below threshold".
- `HiF` / `LoF`: 0/1 flags, high- or low-frequency call.
Column order and spelling are **verified only as one dataset's README**. Whether the
4.x sheet also carries the settings columns listed below is **unverified**.

**SonoBat 3.2.2 columns** (from the column glossary in [S3]): `Path`, `Filename`, `HiF`, `LoF`,
`Consensus`, `By Vote`, `# Majority`, `# Acceptable` (header spelling **unverified**: the
guide writes "# Majority and # Acceptable"), `Mean Classification`,
`Discriminant Probability`, `Clssn if<Thr`, `DP if<Thr`, `Fc mean`, `Fc StdDev`,
`Dur mean`, `Dur StdDev`, `calls/sec`, `1st`, `2nd`, `3rd`, `4th` (species of single
calls with DP ≥ 0.75, by prevalence), `ParentDir`, `NextDirUp`, `FileLngth` (ms),
`Version`, `Filter`, `Preemphasis`, `MaxSegLngth`, `DP Thr`, `AccpQuality`,
`AccpQualForTally`, `Max#CallsConsidered`. `Consensus` is filled when Mean
Classification and By Vote agree.

**SonoBat 30 Vetting Table export**: the guides name the columns `SppAccp`, `#Accp`,
`#Maj`, `ManID`, `Monitoring Night`, and inserted GUANO columns `SB|Location` and
`SB|SiteCode` [S1, S2]. A saved layout fixes which columns appear, so two projects can
export different headers. Built-in layouts include "Nite-Site Summary" / "Night-site
Summary" and a "NABat summary" [S1, S2, S7].

**Not found anywhere**: a `MaxProb` column, or per-species max-probability columns.
Treat these as **unverified**, and do not parse them until a sample shows them.

### 1.3 Manual vetting

- **SonoBat 30**: a separate **`ManID`** column, filled from configurable vetting buttons
  that can include custom species guilds. It can also be appended to the file name
  "if so configured" [S1, S2]. The auto columns stay in their own columns (inferred:
  the guides sort by `SppAccp` while entering `ManID`).
- **SonoBat 3.x / Summarizer**: the vetter overwrote the species decision cell. The
  Summarizer accepts codes case-insensitively, and a user "may enter 'EPFU' in the
  species decision cell to indicate your manual decision" where SonoBat wrote `Epfu`
  [S4]. **The automated label is lost** in that sheet. Some protocols instead add their
  own columns (`Vetting1`, `Vetting2`, `Classified`, `Comments`) [S3].
- What a blank `ManID` means (not looked at, or agreed) is **unverified**.

### 1.4 Nightly presence (MLE)

- The SonoBatch summary and the Summarizer give MLEs "for null hypothesis of absence,
  i.e., 0 infers probability of presence, 1 infers probability of absence", per species
  known to the classifier, "by night and by site". The Summarizer's files have
  "BatchSummary" and "NightlySummary" in their names [S4]. **Nights run noon to noon**,
  and the Summarizer requires file names `SiteName_YYYYMMDD_hhmmss` [S4].
- SonoBat 30: the SonoVet "Nite-Site Summary" export writes `*ProjectSummary*.txt` one
  folder above the project folder, with MLEs per site and night [S1, S2].
- Re-running the Summarizer on a **vetted** sheet gives MLEs from the vetted labels [S4],
  so the run behind a presence row can be the manual run.
- **Unverified**: the exact layout (wide, with one column per species, or long), the
  header names, the date format of the night label (an example in [S3] shows
  `6/18/2013` under "Night of"), and whether the label is the evening date.

### 1.5 Settings and thresholds

- Per-row settings columns in 3.2.2 (`Version`, `Filter`, `Preemphasis`, `MaxSegLngth`,
  `DP Thr`, `AccpQuality`, `AccpQualForTally`, `Max#CallsConsidered`) [S3]. These are
  **verified** for 3.2.2 and **unverified** for 4.x and 30.
- Settings recommended by the guides: NABat: acceptable call quality 0.80, sequence
  decision threshold 0.90, max calls 16, autofilter or auto-low [S7, S8]. FWS R5 (2016):
  max calls 8, call quality 0.70, quality to tally 0.10, decision threshold 0.90 [S3].
  Single calls are accepted at DP ≥ 0.75 for the `1st`–`4th` columns [S3].
- The classifier region and module are **not shown in any documented column**, so the
  importer must ask for them.

### 1.6 File names and time

- SonoBat's Dated Batch Attributer names files `<prefix> YYYYMMDD_hhmmss.wav` or
  `<prefix> DDMonYY hh,mm,ss.wav` [S10]. NABat attribution gives
  `<GRTS>_<Site>_YYYYMMDD_HHMMSS` [S7]. DataWizard **renames** the working copies, and
  can also "correct time-offsets from mis-programmed detectors" [S1]. File names carry
  local clock time and **no UTC offset**.
- GUANO: SonoBat reads and writes the `SB|` namespace (`SB|Location`, `SB|SiteCode`)
  [S1]. Wildlife Acoustics GUANO `Timestamp` carries the recorder's UTC offset [S12]. A
  copy that SonoBat has attributed may or may not keep that value (**unverified**).
- SonoBat 30 writes classification parameters **into the WAV files** [S1], so a working
  copy's MD5 differs from the archived original (inferred).

## 2. Mapping

| Source | REWI table.field | Transform |
| --- | --- | --- |
| `Filename` | recordings.fileName | the name as SonoBat saw it. If it was renamed by the attributer, resolve the detector's original name through the rename map (section 4); keep the SonoBat name in identificationComments |
| filename timestamp + offset | recordings.recordingStart | parse `YYYYMMDD_hhmmss` (or `DDMonYY hh,mm,ss`), then attach the deployment's ±hh:mm offset. If GUANO `Timestamp` has an offset, it wins; if the two disagree, raise an error. Never write `Z` |
| `FileLngth` (3.x, ms) or the WAV header | recordings.duration_s | ms ÷ 1000. If neither is available, raise an error (duration_s is required) |
| (none) | recordings.channel | `0`: SonoBat works on mono files [S10] |
| WAV, when supplied | recordings.fileHash | MD5 of the **archived original**, never of a SonoBat 30 working copy |
| `SB|Location`, `SB|SiteCode`, filename prefix, `ParentDir`/`NextDirUp` | recordings.deploymentID | through the deployment map in the sidecar, then checked against the deployment's time window (AC05) |
| `SppAccp` (4.x/30) / `Consensus` (3.x) | identifications.taxonLabel, verbatimIdentification, labelType, scientificName | verbatimIdentification = cell as exported. taxonLabel = the code upper-cased (`Epfu` → `EPFU`), so that AC09 compares `Epfu` and `EPFU` as equal. labelType and scientificName come from the code lookup (section 5) |
| `Prob` / `Discriminant Probability` | identifications.classificationScore | unchanged, with classificationScoreType = `sonobatDiscriminantProbability`. classificationProbability stays blank (AC11) |
| `#Accp` / `# Acceptable` | identifications.pulseCount | integer. **Caveat**: this counts calls accepted for identification, not all pulses as Kaleidoscope `PULSES` does; say so in the run's settings JSON |
| `#Maj` / `# Majority` | identifications.matchingPulseCount | integer |
| `~Spp` | identifications.alternateLabels | upper-cased codes joined with `;`. `~Prob` goes into identificationComments as `~Prob=0.62`, never into classificationScore |
| `SppAccp` blank, `HiF`/`LoF` = 1 | labelType `frequencyGroup`, taxonLabel `HIF` / `LOF` | only when exactly one flag is set, otherwise `noID` (AC06: scientificName blank) |
| `SppAccp` blank, both flags 0 | labelType `noID` | every row of the sheet passed the scrubber, so it gets a row (decision 9.3) |
| scrubbed files (folder `Scrubbed Files` / `NOTBAT`) | labelType `noise` | only with `--scrubbed-dir`; optional (decision 9.3) |
| `ManID` | identifications rows of the review run | see 3.2 |
| `MaxSegLngth` < `FileLngth` | intervalStart_s = 0, intervalEnd_s = MaxSegLngth/1000 | SonoBatch classifies only the first max segment [S3]; the label covers that interval, not the whole file |
| NightlySummary / ProjectSummary MLE | presence.pValue | as reported, in 0–1. presenceMethod = `sonobatMle`. nightDate = the evening date (convert if SonoBat labels nights otherwise, which is unverified). deploymentID from the site map |
| nightly count per species | presence.fileCount | if absent, count the run's rows for that deployment, night and taxon |
| `Fc mean`, `Dur mean`, slopes, `calls/sec`, `1st`–`4th`, `Path` | (not imported) | call metrics are out of scope for v1. `Path` holds local, often personal, paths, so it is dropped. The raw sheet can travel as a supplementary file |

## 3. Runs

### 3.1 Automated run (one per distinct `Version` + classifier + settings)

| Field | Value |
| --- | --- |
| classificationRunID | `--run-id` (default `RUN-SB1`); suffixed `-2`, `-3` if the sheet mixes versions or settings |
| classificationMethod | `automated` |
| isPrimary | `--primary` (default **false**: SonoBat is often a second opinion beside Kaleidoscope, as `RUN-SB1` is in `examples/example-bats`). AC10 needs exactly one primary run per recording |
| software | `sonobat` |
| softwareVersion | `Version` column if present, else sidecar `software_version` (e.g. `4.4.5`, `30` build `20260730`) |
| classifierName | sidecar, e.g. `US west` / sub-region name (sonobat.com/regions) |
| classifierVersion | sidecar, e.g. `c20260607` |
| sensitivity | blank (SonoBat has no named sensitivity levels) |
| minimumScore | `DP Thr` column, else the sidecar decision threshold (e.g. 0.90) |
| speciesSet | the sub-region species list mapped to scientific names, `;`-joined, when the sidecar gives it |
| settings | JSON: `{"acceptableCallQuality":0.8,"decisionThreshold":0.9,"maxCallsConsidered":16,"filter":"autofilter","preemphasis":…,"maxSegmentLength_ms":…,"acceptableQualityForTally":…,"pulseCountMeaning":"#Accp: calls accepted for ID"}` |
| runDate | sidecar (SonoBat writes no run date to the sheet: unverified) |

### 3.2 Manual vetting run (when any `ManID` cell is filled)

classificationMethod `manual`; reviewsRunID = the automated run; reviewScope from the
sidecar (the FWS workflow vets site-nights flagged by MLE, so `flaggedFiles` is typical
[S1, S2], or `vouchersPerTaxonNight`); isPrimary `false`; software `sonobat`;
analystID from the sidecar as a code, **never** the NABat "Manual Vetter" name; runDate
from the sidecar.

Rows, comparing `ManID` with the automated row for the same file (after the code lookup):

| Situation | Review row |
| --- | --- |
| same label | `confirmed`; reviewOfIdentificationID = auto row |
| different taxon or group (including auto `noID` / `HIF` → a species) | `changed` |
| ManID is a noise or no-ID button value | `rejected`, labelType `noise` or `noID` |
| ManID lists more species than the auto row | first one confirmed or changed, the rest `added` (reviewOf blank) |
| ManID blank | no row, unless the sidecar says `blank_manid_means: confirmed` |

For a SonoBat 3.x vetted sheet (manual decisions overwrite the auto cell), the importer
needs **both** the original and the vetted sheet. A cell that differs between them is a
review row. A cell that is the same in both cannot be told apart from an unreviewed
one, so the importer asks for the scope.

## 4. What the importer cannot know (ask for it)

CLI:
```
python scripts/importers/sonobat.py \
    --classify SonoBatch_Classify.txt [--classify-original ORIG.txt] \
    [--nightly NightlySummary.txt | ProjectSummary.txt] \
    --config sonobat-import.yaml --base-package DIR_WITH_SITES_LOCATIONS_DEPLOYMENTS \
    [--wav-dir ARCHIVE_DIR] [--scrubbed-dir DIR] --out OUT_DIR
```
Sidecar `sonobat-import.yaml`:
```yaml
run:        {id: RUN-SB1, primary: false, run_date: 2026-07-10,
             software_version: "30 (20260730)", classifier_name: "US west",
             classifier_version: c20260607, sub_region: "...",
             settings: {acceptableCallQuality: 0.80, decisionThreshold: 0.90, maxCallsConsidered: 16, filter: autofilter}}
review:     {id: RUN-SBREV1, analyst_id: TECH-01, run_date: 2026-07-15,
             scope: flaggedFiles, blank_manid_means: notReviewed}
deployments:            # how a row finds its deployment; the first rule that matches wins
  - {match: {SB|SiteCode: STA01}, deploymentID: DEP-01}
  - {match: {filename_prefix: "3773_SW"}, deploymentID: DEP-02}
utc_offset: {DEP-01: "-07:00"}      # or per-deployment from deployments.deploymentStart
rename_map: renames.csv             # SonoBat name -> detector's original name, if attributed
codes: {"Mysp": "Myotis", "Hifq": "frequencyGroup:HIF"}   # local overrides of the lookup
presence_from: automated            # or manual, when MLEs were recomputed from vetted data
```
The importer **never creates** sites, locations or deployments. They come from the
base package or workbook, since detector settings, the end reason and the times are not
in SonoBat output. It adds missing `taxa` rows from the code lookup.

## 5. Code lookup needs

- SonoBat codes are **4-letter, title case** (`Epfu`, `Laci`, `Mylu`, `Myso`, `Pesu`), the
  NABat 4-letter codes in a different case [S3, S4, S9]. Make the lookup case-insensitive,
  and put the upper-case form in taxonLabel.
- Group and non-species values seen in outputs: `Mysp` (Myotis sp.), `Hifq` (high-frequency
  group) and `Noise` [S3, in the Batch Summary example]. **Unverified**: `Lofq`, couplets
  such as `LaboLasi` or `MyluMyso`, the 25k/40k names, and what custom vetting guilds
  look like. These need samples.
- `HiF` / `LoF` (column flags) → frequencyGroup labels `HIF` / `LOF`, with members per
  region from sonobat.com/regions. The members differ by region; e.g. in the East, HiF
  is Myotis, tricolored, evening and eastern red bat, and LoF is big brown,
  silver-haired, hoary and Rafinesque's big-eared bat [S3].
- Needed in `acoustic-taxon-codes.csv` (design 4.9): one entry per code with a `software`
  scope (sonobat / nabat), so `MYSP` and `HIFQ` map to the genus Myotis and the
  frequency group respectively, and so the same code meaning different things in two
  tools is caught.

## 6. Edge cases

- **Renamed files**: an SB run on attributed copies and a Kaleidoscope run on the
  originals name the same recording differently. Without the rename map (or GUANO
  `Original Filename`, which SonoBat may not write: **unverified**), the two runs
  cannot share recordingIDs, and AC10 and design 4.10 break.
- **Hashes**: SonoBat 30 rewrites the WAVs, so hash the archive files only.
- **Region switched at export** (SonoBat 30): the classifier recorded must be the one
  selected at export.
- **Excel round-trips**: guides tell users to open the `.txt` in Excel and save as `.xlsx`
  [S1]. Expect lost leading zeros in GRTS prefixes, reformatted dates, CSV or xlsx
  instead of TSV, and repeated header rows where sheets were pasted together [S3].
  Accept `.txt`, `.csv` and `.xlsx`, and warn when a prefix looks truncated.
- Encodings: Windows-1252 or Mac Roman `.txt` (**unverified**). `inf` in `calls/sec`.
- **Long files**: only the first `MaxSegLngth` is classified (section 2, intervals).
- Night boundary: SonoBat uses noon to noon. A file at 03:00 belongs to the previous
  evening's nightDate, which is consistent with REWI 4.3. **DST**: the detector clock may
  not have changed; the offset comes from the deployment, not the calendar.
- Multi-species `SppAccp` or `ManID` cells (separator **unverified**): split them into
  one row per label.
- A presence row for a group code: the presence table requires a taxon, so map it to a
  genus if the lookup allows, otherwise skip it with a warning.
- MLE values reported as blank or `NA`: skip them. All numeric values are kept, including p = 1.
- Files in the nightly summary that are missing from the classify sheet, or the other way round: warn.

## 7. Test plan

1. Synthetic fixtures (no vendor data in the repo until the licence is cleared): a 4.x sheet,
   a 3.2.2 sheet, a SonoBat 30 vetting export with `ManID`, `SB|SiteCode` and a CSV variant,
   and a NightlySummary. Each is a few rows, built from the documented headers above and
   replaced by real headers once samples arrive.
2. Unit tests: filename time parsing (both formats, with an offset attached and never `Z`);
   the noon-to-noon night; code lookup case-folding; HiF/LoF fallback; the review outcome
   table in 3.2; the 3.x original-vs-vetted diff; the MaxSegLngth interval.
3. Golden test: import the fixtures beside a Kaleidoscope fixture and reproduce
   `examples/example-bats` RUN-SB1 rows (ID-0002, -0006, -0008). Then
   `frictionless validate` and `scripts/check.py` (AC05–AC11, AC13) must pass.
4. Invalid inputs must fail loudly: a missing offset, an unmapped site, a file outside its
   deployment window, an unknown code (with an option to write `noID` plus a warning).
5. Once samples arrive: add anonymised real files (paths, names and GRTS removed) as
   regression fixtures.

## 8. Open questions and samples to request

Ask the user for:
1. A raw SonoBatch classify `.txt` from **each** version in use (3.2.x, 4.x, 30), unopened in
   Excel, with its matching summary and NightlySummary files.
2. A SonoBat 30 vetting-table export with the layout they use, including `ManID`, plus the
   saved layout file, and a NABat-summary export.
3. A `*ProjectSummary*.txt` (Nite-Site Summary), to settle the MLE layout and night dating.
4. Two or three original and attributed WAV pairs, to see whether GUANO keeps `Timestamp`
   with its offset and the original file name.
5. Their vetting conventions: button labels, guild codes, and what a blank `ManID` means.
6. Whether MLEs were recomputed after vetting.
7. Which classifier region, sub-region and module they ran, and where they record it.

Open design questions: should taxonLabel be upper-cased (proposed above) or kept as
written, and should AC09 compare labels case-insensitively instead? Should `~Prob` get
a field? Is the HiF/LoF fallback to `frequencyGroup` wanted, or should those rows always
be `noID`?

## Sources

- [S1] USFWS / Bat Survey Solutions, *Post-processing stationary-point acoustic data with SonoBat for USF&WS surveys* (SonoBat 30, 2025): https://www.fws.gov/rivers/sites/default/files/documents/2025-03/sonobat30-post-processing-acoustic-data-for-usfws-surveys-detailed.pdf
- [S2] USFWS workflow flowchart (SonoBat 30): https://www.fws.gov/rivers/sites/default/files/documents/2025-03/sonobat30-post-processing-for-presence-absence-surveys-flowchart_0.pdf
- [S3] USFWS NWRS/R5 I&M Bat Acoustic Monitoring Protocol, draft July 2016 (SonoBat 3.2.2 column glossary): https://iris.fws.gov/APPS/ServCat/DownloadFile/173157
- [S4] SonoBat Utilities, January 2016 (Batch Summarizer, MLE, noon-to-noon nights): http://www.sonobat.com/download/SonoBatUtilities.pdf
- [S5] SonoBat FAQ: https://sonobat.com/faq/faq-basic1/
- [S6] SonoBat 30.2 updates and classifier modules: https://sonobat.com/updates/
- [S7] NABat, Processing acoustic data in SonoBat (30): https://www.nabatmonitoring.org/processing-acoustics-in-sonobat
- [S8] NABat, Processing acoustic data in SonoBat 4 (final Feb 2025) and its R script: https://www.nabatmonitoring.org/processing-acoustics-in-sonobat4
- [S9] Bernard, *Acoustic surveillance of bats along the Green and Colorado Rivers*, Dryad (SonoBat 4.4.5 column README): https://doi.org/10.5061/dryad.cfxpnvxcw
- [S10] SonoBat Utilities [S4], the Dated Batch Attributer section (file name formats, mono output)
- [S11] Reichert et al. 2018, USGS OFR 2018-1068, NABat processing guide (SonoBat 4.2.1 chapter; full text could not be retrieved, HTTP 403): https://pubs.usgs.gov/publication/ofr20181068
- [S12] Wildlife Acoustics GUANO fields (Timestamp with UTC offset): https://www.wildlifeacoustics.com/uploads/user-guides/html/Mini2_UserGuide/en/oxy_ex-1/topics/8239_guano_metadata_fields.html
- Background on MLE reliability (abstracts only): Ford et al. 2024, https://pubs.usgs.gov/publication/70257392; Hopp et al. 2025, https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11960983/
- UK review of SonoBat 4 (`~Spp` column; search snippet only, the PDF text could not be extracted): https://cdn.bats.org.uk/uploads/pdf/Our%20Work/NBMP/Reviews/SonoBat-4-review.pdf
