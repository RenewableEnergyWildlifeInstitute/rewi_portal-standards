# REWI Observational: filling in the Excel workbook

This guide is for the people who type field data into the REWI Observational
Excel workbook, and for the person who turns the filled workbook into a data package. It
covers getting the workbook, the order to fill the sheets in, how to type each kind of
value, the measurements that need a set method, and how to export, check and upload.

The [user guide](user-guide.md) explains the data itself (search effort, distances,
geometry fields by area type and so on). The meaning of every column is in its header
note and on the workbook's *Field guide* sheet.

## 1. Get the workbook

There are two workbooks, in `profiles/rewi-observational/templates/` of this repository:

| File | What it is |
| --- | --- |
| `rewi-observational-template.xlsx` | The blank template: one sheet per table, ready to fill in |
| `rewi-observational-example-tortoise.xlsx` | The same workbook filled with the fictional desert tortoise example, to look at while you work |

The REWI data portal offers the same two files as **Data-entry template (.xlsx)** and
**Filled example (.xlsx)** on the page of the package type *Wildlife field observation
surveys (REWI Observational 1.0.0)*, under **Downloads**.

- Take a fresh copy of the blank template for each dataset.
- Do not use a template from an older version of the standard. The *Start here* sheet
  names the profile version, the REWI core version and a source fingerprint; the
  workbook matches the standard of that version only.
- Do not change the workbook's layout: no renamed, moved, added or deleted columns, no
  rows above the header, no renamed sheets. The workbook is generated from the standard,
  and the export expects the layout unchanged.

## 2. What is in the workbook

| Sheet | What it is for |
| --- | --- |
| **Start here** | What a data package is, the order to fill the tables in, how they link, how to export, and a colour legend |
| **sites** … **opportunistic_observations** | One sheet per table, named exactly as the table. This is where you type the data |
| **Field guide** | Every column of every table in one list: description, unit, type, required or optional, allowed values, vocabulary, keys, example. It has filters, so you can show one table at a time |
| **Vocabularies** | Every allowed value of every coded column, with its label, its definition and the columns that use it |
| **Rules** | The conditions that tie columns and tables together, and whether software checks each one yet |

A hidden, protected sheet called *Lists* holds the values for the dropdowns. Leave it
alone.

The filled example workbook says **Worked example … Fictional data** in red on its
*Start here* sheet. Never submit it or copy its rows into your own data.

## 3. Fill the sheets in this order

The table sheets are already in the order to fill them, left to right. A table that
points at another table comes after it, so the identifiers you need to pick are already
there when you reach it.

| Order | Sheet | Needed? | One row is |
| --- | --- | --- | --- |
| 1 | `sites` | always | a study site: an infrastructure site (solar, wind, transmission) or a reference or other site |
| 2 | `site_facilities` | for every site whose `siteType` is `solarFacility` or `windFacility` (rule D03) | the solar or wind facility at a site |
| 3 | `transmission_lines` | for every site whose `siteType` is `transmission` (rule D36) | a transmission line on a transmission site |
| 4 | `turbines` | when a sampling location is at a wind turbine, or turbines were curtailed (rule D37) | a wind turbine that a sampling location or curtailment regime refers to |
| 5 | `curtailment_regimes` | when turbines were curtailed (rule D39) | one curtailment regime |
| 6 | `turbine_curtailment_regimes` | with `curtailment_regimes` | a turbine that followed a regime |
| 7 | `site_references` | for every reference site | which infrastructure site a reference site is compared with |
| 8 | `taxa` | always | a taxon named anywhere in the workbook |
| 9 | `sampling_locations` | always | an established plot, transect or point |
| 10 | `sampling_location_dimensions` | when the area type needs a dimension (rule D06) | the design dimensions of one sampling location |
| 11 | `sampling_location_groups` | optional | a sampling location's membership in one block, pair or cluster |
| 12 | `sampling_location_habitats` | optional | one habitat class at a sampling location (up to three per sampling location) |
| 13 | `sampling_location_facilities` | optional | ground details at a sampling location on infrastructure |
| 14 | `sampling_location_solar_arrays` | optional | solar-array details at a sampling location inside an array |
| 15 | `sampling_location_turbines` | for sampling locations with `facilityElement` `turbine` (rule D37) | the turbine a sampling location is at |
| 16 | `sampling_location_powerlines` | for sampling locations with `facilityElement` `transmissionStructure` or `rightOfWay` (rule D36) | the line a sampling location is on |
| 17 | `sampling_location_management` | optional | one vegetation management period of a sampling location |
| 18 | `surveys` | always | one survey visit, including visits with no detections |
| 19 | `survey_covariates` | optional | one weather or other condition recorded for a survey |
| 20 | `observations` | always (header only when nothing was detected) | one detection during a survey |
| 21 | `opportunistic_observations` | optional | one sighting made outside a survey |

**How tables link.** Each table has an identifier column, its *key*, underlined in red in
the header (for example `siteID`, `samplingLocationID`, `surveyID`; in `taxa` it is
`scientificName`). Other tables refer to a row by repeating its identifier exactly: a
sampling location names its `siteID`, a survey its `samplingLocationID`, an observation its `surveyID` and
its `scientificName`. Identifiers are case-sensitive, so `LOC-01` and `loc-01` are
different.

Link columns offer a dropdown of the identifiers already typed in the parent sheet. If
you type one that is not there yet, Excel warns you; you can keep it, but the package will
fail validation until the parent row exists. That is why the order matters.

Optional sheets you do not use stay as they are, with the header row only.

## 4. Read the header row

Row 1 of each table sheet holds the exact column names. The first column and the header
row stay in view as you scroll.

| Header looks like | Means |
| --- | --- |
| dark blue, white text | Required: every row needs a value |
| light blue, black text | Optional: leave blank if not recorded, unless the note says when it is needed |
| *italic* name | The column has a defined vocabulary: only the values on its list are accepted (see the *Vocabularies* sheet) |
| red underline | The table's identifier (primary key) |

**Hover over a column name** to read its note. Each note gives, in this order: the column
name; what the value is, how to record it and when to leave it blank, with example values
in quotes (type them without the quotes); the **Unit**; the **Type**; **Required** or
**Optional**; for a column with a defined vocabulary, the **Vocabulary** to use and its
**Values** (listed when the list is short); **Allowed** (ranges, patterns, "greater than
0"); **Key** (identifier, unique combinations, links to other tables); and an
**Example**. Read the notes of every column before the first field day: they are where the
standard is defined.

## 5. Type the values

### Coded values (dropdowns)

A column with a defined vocabulary (a list of allowed values) has its name in *italics*,
its note names the vocabulary, and it has a dropdown in every cell. The dropdown offers
the current (active) values of its vocabulary; their meanings are on the *Vocabularies*
sheet. Excel refuses anything else typed into the cell. Values are case-sensitive: type
`mown`, not `Mown`.

### Several values in one cell

Two coded columns can hold more than one value:

| Column | Example |
| --- | --- |
| `observations.behavior` | `flying;nectaring` (in the order seen) |
| `sampling_location_management.managementMethods` | `prescribedFire;mown` |

Pick one value from the dropdown, or type several values from the same list separated by
`;` with **no spaces**. When you type a list, Excel shows an information message ("Choose
a value from the list, or type several separated by ; …"); choose **OK** to keep what you
typed. Excel does not check the values inside a typed list, so check the spelling against
the *Vocabularies* sheet: validation after export rejects an unknown value, a space, or a
`;` at the start or end.

Observer codes in `surveys.secondaryObserverIDs` are also separated by `;` with no spaces
(for example `TECH-02;TECH-03`); they are codes, not names, and have no dropdown.

### Dates and times

- **Dates** are typed as `YYYY-MM-DD`, for example `2023-03-02`.
- **Date-times** (`eventStart`, `eventEnd`, `eventDate`) are local time with the UTC
  offset in force that day, seconds included: `2023-03-02T07:30:00-08:00`. Use the
  daylight-saving offset in summer (for example `-07:00` instead of `-08:00` in
  California). Never end with `Z`.
- These columns are formatted as Text, so Excel keeps what you type instead of turning it
  into its own date. Keep them as Text. Excel refuses a typed date or date-time in the
  wrong shape.

### Numbers

- Type the number only: no unit, no `%` sign, no thousands separator. The unit is in the
  header note.
- Type decimals with the decimal separator your Excel uses, so that Excel stores a number,
  not text. Option 1 of the export writes a dot whatever your settings; if your Excel uses
  a comma, use Option 1 (see [Export](#8-export-the-workbook-to-a-package)).
- Excel refuses text in a number column and numbers outside the column's range, including
  `0` where the value must be greater than 0 (quantities, lengths, areas, capacities,
  search minutes, `mowingsPerYear`).
- Whole-number columns (for example `rank`, `observerCount`) refuse decimals.

| Kind of value | How to write it |
| --- | --- |
| Column name ends in `_m`, `_m2`, `_s`, `_min`, `_acres` | metres, square metres, seconds, minutes, acres |
| `capacityMW_AC` | megawatts AC (not DC) |
| `latitude`, `longitude` | decimal degrees, WGS84; longitude is negative in the western hemisphere |
| `proportionSearched`, `panelDensity` | a proportion from 0 to 1, not a percent (`0.4`, not `40`) |
| `sampling_location_habitats.percentCover` | a percent from 0 to 100 |
| `mowingsPerYear` | times per year, on average (`0.5` for every other year) |
| `survey_covariates.value` | the unit in that row's `unit` column (see [Survey covariates](#survey-covariates)) |

### true and false

Columns such as `taxa.incidental`, `surveys.detectionsRecorded` and
`sampling_location_facilities.graded` take the words `true` or `false`, from their dropdown.

### Identifiers and codes

`siteID`, `samplingLocationID`, `surveyID` and observer codes use only letters, digits,
underscore, dot or hyphen, with no spaces, for example `SURV-001`; keep your other codes
to the same characters. `countyFIPS` keeps its leading zero (`06071`); the column is Text, so Excel
keeps it.

### Blank, unknown and zero

- Leave a cell **empty** when the value was not recorded. Do not write `NA`, `null`, `-`
  or `0` for "missing".
- `unknown` (in `lifeStage` and `sex`) means you looked but could not tell.
- `0` is a real measurement (for example `skyCover` 0 = clear sky). Only write it when it
  was measured.

### Pasting

Excel checks values as you type them, not values you paste. Pasting ordinary cells can
also remove a column's dropdown and its Text format. When you paste from another sheet,
use **Paste Special → Values**, then check the pasted cells against the header notes.

## 6. Sheet by sheet: values that need care

### sites and site_facilities

- One `site_facilities` row per `solarFacility` or `windFacility` site (none for `transmission` or reference sites). `facilityPhase` is the EIA-860
  generator ID when the site is one phase of a plant, and `1` for a single-phase facility.
- `capacityMW_AC` and `projectFootprintArea_acres` describe **the phase this row
  covers**, not the whole plant (for a single-phase facility, the whole facility). The
  footprint is the land occupied or enclosed by infrastructure: the fenced area for
  solar; pads, roads and other permanent infrastructure for wind, not the wind project
  boundary.
- Fill in `eiaPlantCode` only when `eiaStatus` is `assigned` (rule R05).
- **One type per site.** A plant with both solar and wind is two sites, one
  `solarFacility` and one `windFacility`, each with its own `site_facilities` row; they
  share `eiaPlantCode` and differ in `facilityPhase`.

### transmission_lines and turbines

- A `transmission` site has one `transmission_lines` row per line, and no
  `site_facilities` row. `hifldLineID` is the line's ID in the HIFLD Electric Power
  Transmission Lines dataset, if you know it. A gen-tie line belonging to a solar or wind
  facility is not a transmission site: its sampling locations use `facilityElement` `genTie`.
- List a turbine in `turbines` only when a sampling location refers to it (in
  `sampling_location_turbines`). `uswtdbCaseID` is its `case_id` in the US Wind Turbine Database.

### curtailment_regimes and turbine_curtailment_regimes

One `curtailment_regimes` row per regime: the season (`startDate` to `endDate`, both days
included), the daily window, the cut-in speed and whether blades were feathered below it.
The daily start and end are each a reference point plus minutes: `sunset` and `-30` is
30 minutes before sunset; `sunrise` and `30` is 30 minutes after sunrise. For a fixed
clock time, use `localMidnight` and the minutes after midnight (`1200` is 20:00). List the
turbines that followed each regime in `turbine_curtailment_regimes`, one row per turbine and
regime. Every one of those turbines needs a row in `turbines`.

### site_references (reference sites)

A **reference site** is a site without infrastructure, typed by its land cover or
management in `siteType` (for example `pasture`), that the infrastructure is compared
with. Give it one row per infrastructure site it is a reference for:

- `pairedControl`: chosen to match this infrastructure site and compared with it one to
  one.
- `unpairedControl`: represents its land cover or management type, compared without being
  matched to this site.

Every sampling location on a reference site has `facilityElement` `notOnFacility`. A reference plot
**on the infrastructure site itself** (for example just outside the fence) is not a
reference site. It is a sampling location on that site with `facilityElement` `notOnFacility`,
grouped in a `sampling_location_groups` `pair` with the sampling locations it is compared with.

### sampling_locations

- `latitude` and `longitude` are the plot centre, the survey point, or the **start point**
  of a transect.
- `coordinateUncertainty_m` is how far the true point could be from those coordinates
  (for example the GPS accuracy). It is the accuracy of that one point only, not the size
  of the plot or the length of the transect.
- `historicalLandUse` is the land use before the facility. The natural cover values
  (`prairie`, `shrubland`, `woodland`, `desert`, `wetland`, `riparian`, `openWater`) mean
  the habitat class of that name, as defined below.

### sampling_location_dimensions

- One row per sampling location that has a design dimension: its `samplingLocationID`, then `length_m`,
  `width_m`, `radius_m`, `truncationDistance_m`, `shape` and `designArea_m2`.
- Which of them you fill in depends on the protocol's area type: see the table in the
  [user guide](user-guide.md#location-dimensions-by-area-type). A sampling location whose area type
  needs none of them (for example a `variableRadiusPoint` with no truncation distance) has
  no row.

### sampling_location_groups

One row per sampling location and group; sampling locations with the same `groupType` and `groupID` form one
group, whatever site they are on. A sampling location can be in several groups, even several of one
type (for example a reference plot matched with two facilities).

| groupType | Use it for |
| --- | --- |
| `block` | Sampling locations laid out together so that each treatment or condition being compared (under panels, between rows, reference) appears in the block |
| `pair` | **Two or more** sampling locations matched to be compared with each other, on one site or across sites: for example a plot inside the array and its reference plot outside the fence, or all points of a cluster on the facility plus all points of a cluster on a reference site |
| `cluster` | Sampling locations close enough that their results are likely not independent (spatial dependence), with no design intent: for example points along one transect, plots in one field, or five acoustic detectors within 200 m of each other along one fence line |

### sampling_location_habitats

Up to three rows per sampling location, one per habitat class.

**Classify by the first class that fits.** The classes are listed in a fixed order, on the
*Vocabularies* sheet and in the dropdown. For each part of the sampling location, go down the list
and take the **first** class whose definition fits, even if a later one also fits:

1. `panelRows`: the ground directly beneath the panels, whatever grows there. Aisles
   between rows are classed by their vegetation.
2. `openWater`: standing water with less than 25% vegetation or soil.
3. `riverine`: the channel of a stream or river, including dry washes.
4. `riparian`: vegetation on stream or river banks and floodplain.
5. `wetland`: periodically saturated or flooded vegetation away from a stream or river,
   including pond and lake margins.
6. `agriculture`: tilled and planted to annual crops.
7. `woodland`: trees taller than 5 m with at least 20% canopy cover.
8. `shrubland`: shrubs under 5 m cover at least 20%, trees under 20%.
9. `bareGround`: vegetation covers less than 15%.
10. `desert`: arid-region vegetation covering 15% to less than 20%.
11. `managedHerbaceous`: at least 80% herbaceous, kept short by regular mowing, grazing or
    haying.
12. `prairie`: at least 80% grasses and forbs, not tilled and not regularly mown.

These are short forms; the full definitions, with their NLCD class numbers, are on the
*Vocabularies* sheet.

- `rank` 1 is the class covering the **largest area** of the sampling location, then 2 and 3 in
  decreasing area. Each rank once per sampling location.
- `percentCover` is optional. When given, the classes of one sampling location add up to 100 or
  less (rule D10), and a lower rank never has more cover than a higher one.

### sampling_location_facilities, sampling_location_solar_arrays, sampling_location_turbines, sampling_location_powerlines

- `sampling_location_facilities` is for sampling locations on any infrastructure site (solar, wind or
  transmission) whose `facilityElement` is not `notOnFacility` (rule D08). It also records
  the **fence** between the sampling location and outside the infrastructure: `fenceType`
  (`noFence` where the infrastructure is unfenced, as at many turbines), `fenceHeight_m`,
  and `fenceGaps`: `none`, `intentional` (built in, such as a raised bottom or wildlife
  passages), `unintentional` (washouts, dig-unders, damage, gates left open) or
  `intentionalAndUnintentional`; the size of the largest gap in `fenceGapWidth_m` and
  `fenceGapHeight_m` (in metres); and other gaps in `fenceGapComments`. With `noFence`, leave the
  other fence columns blank (rule D41).
- `sampling_location_solar_arrays` is only for sampling locations with `facilityElement` `pvArray` on a
  `solarFacility` site (rule D38). `panelDensity` is the **ground coverage ratio** (GCR):
  the panel area projected onto the ground divided by the ground area, roughly panel
  width ÷ row spacing. A proportion from 0 to 1, for example `0.4`.
- `sampling_location_turbines` names the turbine for each sampling location with `facilityElement`
  `turbine` (rule D37); `distanceToTurbine_m` is 0 for a sampling location on the turbine itself.
- `sampling_location_powerlines` names the line for each sampling location with `facilityElement`
  `transmissionStructure` or `rightOfWay` (rule D36).

### sampling_location_management

One row per management period of a sampling location. Periods of one sampling location must not overlap
(rule D09).

- `validFrom` is the first day of the period and `validTo` its **last day**; both are
  included. The next period starts the day after `validTo` at the earliest. Leave `validTo`
  empty if the period is still running.
- `managementMethods` lists how the vegetation was managed during the period, from:
  `mown` (cut and left in place), `hayed` (cut and removed), `grazed`, `rowCropped`,
  `prescribedFire`, `herbicide`, `none` (no active management) and `hardSurface` (gravel or
  paving). Several methods go in one cell, separated by `;` with no spaces, for example
  `grazed;herbicide`. List each method once, and use `none` or `hardSurface` on its own
  (rule D32).
- `mowingsPerYear` is how many times a year the vegetation was cut, on average: `3`, or
  `0.5` for every other year. Fill it in **exactly when** `managementMethods` includes
  `mown` or `hayed`, and leave it empty otherwise (rule D31).
- Whether the vegetation is native goes in `seedMixType` (`native`, `nonNative`, `mixed`,
  `notSeeded`), not in the methods.

| managementMethods | mowingsPerYear | |
| --- | --- | --- |
| `mown` | `3` | correct |
| `prescribedFire;mown` | `1` | correct |
| `grazed` | (empty) | correct |
| `none` | (empty) | correct |
| `mown` | (empty) | wrong: mown needs `mowingsPerYear` |
| `grazed` | `2` | wrong: `mowingsPerYear` only with mown or hayed |
| `none;grazed` | (empty) | wrong: `none` goes on its own |
| `mown; hayed` | `2` | wrong: no space after `;` |

### surveys

See the [user guide](user-guide.md#search-effort) for search effort
(`searchDuration_min`, `observerCount`, `proportionSearched` or `searchedArea_m2`).
`detectionsRecorded` is `false` when nothing was detected, and the `observations` sheet
then has no rows for that survey.

### Survey covariates

One row per survey, variable, statistic and source. Each variable has a fixed unit, typed
in the `unit` column:

| variable | unit | allowed value (rule R10) |
| --- | --- | --- |
| `skyCover` | `okta` | a whole number 0–8 |
| `windSpeed` | `m/s` | 0–60 |
| `airTemperature` | `degC` | −40 to 60 |
| `relativeHumidity` | `percent` | 0–100 |
| `globeTemperatureUnderPanels` | `degC` | −40 to 80 |
| `globeTemperatureBetweenRows` | `degC` | −40 to 80 |

`statistic` says what the value summarises: `mean`, `minimum` or `maximum` over the
survey, or `instantaneous` for a single reading. `source` says where it came from, for
example `inSituMeasurement` (measured at the sampling location) or `onSiteWeatherStation`.
`instrument` is the make and model of the meter for values measured at the sampling location;
leave it empty for values from a station or a gridded product.

**Globe temperature.** On solar sites, record the black globe temperature (radiant heat
load) in two places during the same survey:

| | `globeTemperatureUnderPanels` | `globeTemperatureBetweenRows` |
| --- | --- | --- |
| Where | in the shade directly under the panels | in direct sun in the aisle between panel rows |
| Instrument | the black globe of a handheld heat-stress (WBGT) meter | the same |
| Height | centre of the globe 10 cm above the ground surface | the same |
| When to read | once the globe reading has settled | the same |

- Record both or neither. On sites without panels, leave both out.
- Each globe row needs `source` = `inSituMeasurement` and the meter's make and model in
  `instrument`, for example `Kestrel 5400`, because readings differ between meters
  (rule R16).
- A globe in full sun reads well above air temperature, which is why its range goes to
  80 °C.

Example rows for one survey:

| surveyID | variable | statistic | value | unit | source | instrument |
| --- | --- | --- | --- | --- | --- | --- |
| SURV-001 | airTemperature | mean | 31.5 | degC | onSiteWeatherStation | |
| SURV-001 | globeTemperatureUnderPanels | instantaneous | 33.8 | degC | inSituMeasurement | Kestrel 5400 |
| SURV-001 | globeTemperatureBetweenRows | instantaneous | 52.1 | degC | inSituMeasurement | Kestrel 5400 |

### observations and opportunistic_observations

- `observations` holds detections made during a survey under the protocol;
  `opportunistic_observations` holds sightings outside a survey, or outside the plot
  boundary of a fixed-boundary plot. The [user guide](user-guide.md#observations-or-opportunistic_observations)
  explains the difference.
- `behavior` takes one or more values in the order seen, for example `flying;nectaring`.
- `observerID`, `primaryObserverID` and `secondaryObserverIDs` hold observer codes, never
  names.

## 7. Check the rules by hand

The *Rules* sheet lists every condition the data must meet. Its last column says whether
software checks the rule yet; most say **not yet: check by hand**. Before you export, go
through the rules for the sheets you filled in. The ones crews most often miss:

| Rule | Check |
| --- | --- |
| D03 | every solar or wind site has exactly one `site_facilities` row |
| D06, D14, D19 | geometry, searched-area and distance fields fit the area type |
| D09 | management periods of one sampling location do not overlap |
| D10 | habitat cover of one sampling location adds up to 100 or less |
| D13 | `detectionsRecorded` is `true` exactly when the survey has observations |
| D31, D32 | `mowingsPerYear` and `managementMethods` fit together |
| R02 | every date-time has a `±hh:mm` offset, not `Z` |
| R12 | `areaReductionReason` is filled in when `proportionSearched` is below 1 |
| R16 | globe temperature rows have an `instrument` and `source` `inSituMeasurement` |

## 8. Export the workbook to a package

A data package is one CSV file per table plus a `datapackage.json` that describes the
study. There are two ways to make it.

### Option 1 (recommended): `xlsx_to_package.py`

This needs Python 3.10 or later and a copy of this repository:

```
git clone https://github.com/RenewableEnergyWildlifeInstitute/rewi_portal-standards
cd rewi_portal-standards
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

python scripts/xlsx_to_package.py my-data.xlsx my-package/ --descriptor my-datapackage.json
```

- `my-package/` receives one CSV per table that has rows, plus every required table even
  if empty, with every column in schema order, and a `datapackage.json`.
- `--descriptor` is a `datapackage.json` holding your package metadata: title,
  contributors, licences, project, protocol and so on (start from
  `profiles/rewi-observational/examples/example-tortoise/datapackage.json`). Its resources list
  is rebuilt for you. Without `--descriptor`, the example's fictional metadata is copied
  and a warning says to replace it.
- If you have a `sampling_location_geometries.geojson`, copy it into `my-package/` first and list it
  in the descriptor's resources; a resource that is not a table is kept only when its file
  is already in the output folder.
- The script writes whole numbers without `.0`, Excel dates as `YYYY-MM-DD`, `true` and
  `false` in lower case, and trims spaces. It skips rows that are completely empty.
- It **stops**, writing nothing, for: a renamed or repeated column, a value in a column
  with no header, an Excel error such as `#N/A`, a date-time that Excel turned into its own
  date (so the offset is lost; retype it as text), or a cell Excel stored as a duration.
- It **warns** about a missing column (written empty) and about a number in a text column
  (check that no leading zero was lost).

### Option 2: Excel only

For each table sheet that has rows, and for each required sheet (`sites`, `taxa`,
`sampling_locations`, `surveys`, `observations`) even if empty: **File → Save As → CSV UTF-8
(Comma delimited)**, named exactly as the sheet plus `.csv` (for example `surveys.csv`).
Excel saves only the sheet that is open, so repeat for each sheet. Keep every column, even
empty ones: a CSV with a missing column is rejected. Leave out optional sheets with no
rows. Excel writes the CSV with your regional settings, so on a computer that uses a comma
as the decimal separator, use Option 1 instead.

With this option you write no `datapackage.json`: the portal builds the package from the
dataset form and the files you upload.

## 9. Check the package

Plain `frictionless validate my-package/datapackage.json` does not work yet: the schema
addresses in it (`https://standards.rewi.org/…`) are identifiers that are not served yet,
so frictionless cannot fetch them. Until they are, either:

- upload to the REWI data portal, which checks each file and then the whole package (see
  below); or
- check each table against its schema in this repository, for example:

  ```
  frictionless validate my-package/surveys.csv \
      --schema profiles/rewi-observational/table-schemas/surveys-table-schema.json --trusted
  ```

  `sites`, `site_facilities` and `taxa` have their schemas in `core/table-schemas/`. This
  checks columns, types, required values, codes, patterns and ranges, but not the links
  between tables, unique combinations or "greater than 0".

## 10. Upload to the REWI data portal

On the portal, create a dataset with the package type *Wildlife field observation surveys
(REWI Observational 1.0.0)*, fill in the form, then either:

- upload each CSV and give it the matching **Role in the data package** (the role is
  picked from the file name when it can be: `surveys.csv` gets *Surveys*); or
- if you used Option 1, zip `my-package/` and use **Import data package**.

Upload `sampling_location_geometries.geojson`, if you have one, as a **Supplementary file**. The
portal then validates each file and the package as a whole, and shows the problems by
file, row and column. Its *Uploading data* page in the portal documentation describes
each step.
