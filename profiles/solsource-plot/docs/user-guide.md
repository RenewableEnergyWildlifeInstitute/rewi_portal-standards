# SolSource Established Plot: user guide

This guide is for people preparing a SolSource Established Plot data package: field
surveys of wildlife at established plots, transects and points, on or around energy
facilities. Start from `examples/example-tortoise/` and change it to fit your study.

There is no command yet that checks your own package against every REWI rule:
`scripts/check.py` checks only the packages in this repository. Plain `frictionless
validate` catches most problems, but not the two described under "Values that must be
greater than zero" below.

A package is a folder (or zip) with a `datapackage.json` and one CSV per table. The
required tables are `sites`, `taxa`, `locations`, `surveys` and `observations`. The data
dictionary for every column is in the table schemas under `table-schemas/` (and in
`core/table-schemas/` for `sites`, `site_facilities` and `taxa`).

## Excel templates

Teams that enter data in a spreadsheet can start from the workbooks in `templates/`:

| File | What it is |
| --- | --- |
| `solsource-plot-template.xlsx` | Blank template: one sheet per table, ready to fill in |
| `solsource-plot-example-tortoise.xlsx` | The same workbook filled with `examples/example-tortoise/`, as a worked example (fictional data) |

They are generated from the table schemas, vocabularies and rules, so they always match
this version of the profile. Do not edit the layout; take a fresh copy for each dataset.

**What is in the workbook.**

- **Start here:** what the package is, the order to fill the tables in, how they link,
  how to export, and a colour legend. It names the profile and core versions the
  workbook was built from.
- **One sheet per table**, in the order to fill them (`sites` first, `observations`
  near the end). Row 1 holds the exact column names: do not change, reorder or delete
  them. Dark blue headers are required columns, light blue optional; a red underline marks
  the table's identifier. Hover over a header for its description, type, units, allowed
  values and an example.
- **Field guide:** every column of every table in one list (filterable).
- **Vocabularies:** every allowed value of every coded column, with its meaning.
- **Rules:** the conditions that tie columns and tables together (for example "fill in
  `eiaPlantCode` only when `eiaStatus` is `assigned`"). Most are not yet checked by
  software, so check them by hand.

**What Excel checks as you type.** Coded columns have a dropdown and refuse other values.
Link columns (for example `surveys.locationID`) offer the identifiers already entered in
the parent table and warn about others, so fill the parent table first. Number columns
refuse text and values out of range (including 0 where a value must be greater than 0).
`true`/`false` columns offer those two words. Date and date-time columns refuse text in
the wrong shape, including a time ending in `Z`. Excel does not check pasted values, does
not know which columns are required, and does not check the rules, so always validate after
export.

**Export.** Either:

1. With Python and this repository (recommended):

   ```
   python scripts/xlsx_to_package.py my-data.xlsx my-package/ --descriptor my-datapackage.json
   ```

   This writes one CSV per table that has rows (and every required table, even if empty),
   with every column, and `my-package/datapackage.json` with the metadata from
   `--descriptor` and the resources list rebuilt for you. It writes whole numbers without
   `.0`, dates as `YYYY-MM-DD`, `true`/`false` in lower case, and trims spaces; it stops
   with a message for a renamed column, a value under no header, an Excel error such as
   `#N/A`, or a date-time without a UTC offset. Without `--descriptor` it copies the
   example's metadata and says so: replace it before you submit.
2. In Excel only: for each table sheet, File → Save As → **CSV UTF-8 (Comma delimited)**,
   named exactly as the sheet (for example `surveys.csv`). Excel saves only the sheet that
   is open. Keep every column, even empty ones: the portal rejects a CSV that is missing a
   column. Leave out optional tables with no rows.

Then validate the package before you submit it.

## observations or opportunistic_observations?

- **`observations`**: anything detected *during a survey* and recorded under the protocol,
  including detections on a distance-sampled transect or point, with their distance.
- **`opportunistic_observations`**: sightings made when no survey was being carried out,
  and sightings made during a survey but outside the plot boundary of a fixed-boundary
  plot. They need a `siteID`, and a `locationID` only when the sighting was at an
  established location.

`observations.csv` is always included. When nothing was detected, it holds the header row
only, and each survey says `detectionsRecorded` = false.

## incidental

`incidental` in `taxa` describes the **taxon**: true means it is outside the protocol's
target list. It does not mean the sighting was off-protocol (that is what
`opportunistic_observations` is for). There is no default: fill it in for every taxon.

## Distances

- `distance_m` is the **perpendicular** distance from the line on transects, and the
  distance from the observer's point on points.
- For binned data, `distance_m` is the bin midpoint, `distanceUncertainty_m` the half-width
  of the bin, and `distanceUncertaintyType` is `interval`. For a measured distance with a
  known error, use `measurementError`.
- Whether `distance_m` is required, optional or blank depends on the area type (rule D19).

## Detection intervals

`detectionIntervalStart_s` and `detectionIntervalEnd_s` are for timed-removal models: the
interval, in seconds after `eventStart`, in which the animal was first detected. Fill
both or neither; they are required for `timedRemovalSurvey` protocols.

## Search effort

Every survey records how much searching was done, so detections can be turned into rates
and zero-detection surveys still count. Effort has three parts, all in `surveys`:

| Part | Fields | If left blank |
| --- | --- | --- |
| Time | `searchDuration_min`: active search minutes, without travel, breaks or handling animals | `eventEnd` minus `eventStart` |
| People | `observerCount`: everyone searching, including people without an observer code | 1 plus the number of `secondaryObserverIDs` codes |
| Coverage | `proportionSearched` (0 to 1) of the location's design (`designArea_m2`, `length_m` or `radius_m`), or `searchedArea_m2` for `variableAreaPlot` | required (rule D14) |

- `proportionSearched` is the share of the designed unit actually covered: area for plots,
  length for transects, the circle for points. Use 1 for a complete survey. When it is
  below 1, give an `areaReductionReason`.
- For `variableAreaPlot` protocols, leave `proportionSearched` blank and give
  `searchedArea_m2` instead.
- `searchDuration_min` must be greater than zero and no longer than the survey's span;
  `observerCount` must be at least the number of observer codes (rule R15).

From these, a portal can compute person-minutes (time × people) and area or length
searched (coverage × design) for each survey.

## Geometry fields by area type

`length_m`, `width_m`, `radius_m`, `truncationDistance_m`, `shape` and `designArea_m2`
in `locations` are required, optional or blank depending on the protocol's
`observationAreaType` (rule D06):

| Field | fixedWidthTransect | variableWidthTransect | meanderingTransect | fixedRadiusPoint | variableRadiusPoint | fixedAreaPlot | variableAreaPlot |
| --- | --- | --- | --- | --- | --- | --- | --- |
| length_m | required | required | optional | blank | blank | optional | blank |
| width_m | required | blank | blank | blank | blank | optional | blank |
| radius_m | blank | blank | blank | required | blank | blank | blank |
| truncationDistance_m | blank | required | blank | optional | optional | blank | blank |
| shape | blank | blank | blank | blank | blank | required | optional |
| designArea_m2 | required | blank | required | required | blank | required | blank |

## Units

Every measured column states its unit in its description and in `"rewi:unit"` in the
table schema (the "Unit" line of the header note in the workbooks). A unit suffix in a
column name gives the unit: `_m` metres, `_m2` square metres, `_s` seconds, `_min` minutes,
`_acres` acres, `MW_AC` megawatts AC. Coordinates are decimal degrees in WGS84 (EPSG:4326).
`proportionSearched` and `panelDensity` are proportions from 0 to 1;
`location_habitats.percentCover` is a percent from 0 to 100. The unit of
`survey_covariates.value` is in its `unit` column, and the unit of `quantity` is set by
`quantityType`.

## Times and dates

- Times are **local time with a UTC offset**, for example `2023-03-02T07:30:00-08:00`.
  Never use `Z` (rule R02), and use the offset in force that day (daylight saving time).
- Dates are `YYYY-MM-DD`.
- In Excel, format every date and time column as **Text** before typing or pasting, or
  Excel will convert the values and the file will fail validation. The
  [Excel templates](#excel-templates) already do this.

## Blank versus unknown

`unknown` (for `lifeStage` and `sex`) means you looked but could not tell. A blank cell
means it was not recorded. Only an empty cell counts as missing: do not write `NA`,
`null` or `-`.

## Values that must be greater than zero

Quantities, lengths, areas and capacities must be greater than 0. In the table schemas
these fields carry `"rewi:exclusiveMinimum": 0` next to `"minimum": 0`, because the
Frictionless version in use has no "greater than" constraint. Plain `frictionless
validate` accepts a 0 in these fields; the REWI checks (and the portal) reject it.

The same applies to `uniqueKeys`, for example one survey per location and start time:
plain Frictionless ignores them, and the REWI `unique_keys` check enforces them.

## Observers

`primaryObserverID`, `secondaryObserverIDs` and `observerID` hold observer **codes**
(for example `TECH-01`), never names. Separate several secondary observers with `;`
and no spaces.

## Facilities

- `facilityPhase`: use the EIA-860 generator ID when a phase matches one generator, and `1`
  for a single-phase facility.
- `eiaPlantCode` is filled in only when `eiaStatus` is `assigned`. It is treated as
  sensitive and withheld from public outputs.
- `projectFootprintArea_acres` is the land directly occupied or enclosed by facility
  infrastructure: the fenced area for solar; turbine pads, roads and other permanent
  infrastructure for wind. For wind facilities this is much smaller than the project
  boundary, which also includes the land between turbines; do not use the boundary.

## location_geometries

Optional shapes of your plots and transects go in one GeoJSON file,
`location_geometries.geojson`: a FeatureCollection in WGS84 (longitude first), with
`properties.locationID` on every feature. Lines for transects, polygons for plots, points
for points.

- **QGIS:** right-click the layer → Export → Save Features As… → Format *GeoJSON*, CRS
  *EPSG:4326 - WGS 84*. Keep only the `locationID` attribute.
- **ArcGIS Pro:** run *Features To JSON* with *Output to GeoJSON* and *Project to WGS_1984*
  checked.

## Asking for a new keyword theme or vocabulary value

Open a "Vocabulary value" issue on
[the standards repository](https://github.com/RenewableEnergyWildlifeInstitute/rewi_portal-standards/issues/new/choose)
with the value, a label and a definition. Values are added in a new minor version;
existing values are never removed.
