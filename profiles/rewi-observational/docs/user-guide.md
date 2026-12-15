# REWI Observational: user guide

This guide is for people preparing a REWI Observational data package: field
surveys of wildlife at established plots, transects and points, on or around energy
facilities. Start from `examples/example-tortoise/` and change it to fit your study.

There is no command yet that checks your own package against every REWI rule:
`scripts/check.py` checks only the packages in this repository. Plain `frictionless
validate` cannot check a whole package yet, because the schema URLs in it are not served
(see `release-hosting` in [open items](../../../docs/open-items.md)); check each table
against its schema file instead, as
[Filling in the Excel workbook](data-entry-workbook.md#9-check-the-package) shows, or
upload to the REWI data portal. Neither catches the two problems described under "Values
that must be greater than zero" below, which the portal does check.

A package is a folder (or zip) with a `datapackage.json` and one CSV per table. The
required tables are `sites`, `taxa`, `sampling_locations`, `surveys` and `observations`. The data
dictionary for every column is in the table schemas: `core/table-schemas/` for the tables
REWI profiles share (sites and their infrastructure and references, `taxa`, `sampling_locations`
and the sampling location tables), and this profile's `table-schemas/` for the rest
(`sampling_location_dimensions`, surveys and observations).

## Excel templates

Teams that enter data in a spreadsheet can start from the workbooks in `templates/`:

| File | What it is |
| --- | --- |
| `rewi-observational-template.xlsx` | Blank template: one sheet per table, ready to fill in |
| `rewi-observational-example-tortoise.xlsx` | The same workbook filled with `examples/example-tortoise/`, as a worked example (fictional data) |

They are generated from the table schemas, vocabularies and rules, so they always match
this version of the profile. Do not edit the layout; take a fresh copy for each dataset.
Each has a *Start here* sheet, one sheet per table (in the order to fill them), a *Field
guide*, the *Vocabularies* with every allowed value and its meaning, and the *Rules*. Every
column header carries a note with its description, unit, type and allowed values. Excel
checks some values as you type (dropdowns, number ranges, the shape of dates), but not
pasted values, required columns or the rules, so always validate after export.
`scripts/xlsx_to_package.py` turns a filled workbook into a package.

**[Filling in the Excel workbook](data-entry-workbook.md)** is the step-by-step guide for
data-entry crews: the sheet order, reading the header notes, dropdowns and the `;`
multi-value columns, dates and numbers, the globe-temperature method, the habitat-class
order, management methods, then export, checks and upload.

## observations or opportunistic_observations?

- **`observations`**: anything detected *during a survey* and recorded under the protocol,
  including detections on a distance-sampled transect or point, with their distance.
- **`opportunistic_observations`**: sightings made when no survey was being carried out,
  and sightings made during a survey but outside the plot boundary of a fixed-boundary
  plot. They need a `siteID`, and a `samplingLocationID` only when the sighting was at an
  established sampling location.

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
| Coverage | `proportionSearched` (0 to 1) of the sampling location's design (`designArea_m2`, `length_m` or `radius_m`), or `searchedArea_m2` for `variableAreaPlot` | required (rule D14) |

- `proportionSearched` is the share of the designed unit actually covered: area for plots,
  length for transects, the circle for points. Use 1 for a complete survey. When it is
  below 1, give an `areaReductionReason`.
- For `variableAreaPlot` protocols, leave `proportionSearched` blank and give
  `searchedArea_m2` instead.
- `searchDuration_min` must be greater than zero and no longer than the survey's span;
  `observerCount` must be at least the number of observer codes (rule R15).

From these, a portal can compute person-minutes (time × people) and area or length
searched (coverage × design) for each survey.

## Sampling location dimensions by area type

`length_m`, `width_m`, `radius_m`, `truncationDistance_m`, `shape` and `designArea_m2`
are in `sampling_location_dimensions`, one row per sampling location, not in `sampling_locations`: `sampling_locations` is
shared with the other REWI profiles, and these fields only make sense for plots,
transects and points. They are required, optional or blank depending on the protocol's
`observationAreaType` (rule D06). A sampling location that needs any of them has a
`sampling_location_dimensions` row:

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
`sampling_location_habitats.percentCover` is a percent from 0 to 100; `mowingsPerYear` is times per
year. The unit of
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

The same applies to `uniqueKeys`, for example one survey per sampling location and start time:
plain Frictionless ignores them, and the REWI `unique_keys` check enforces them.

## Observers

`primaryObserverID`, `secondaryObserverIDs` and `observerID` hold observer **codes**
(for example `TECH-01`), never names. Separate several secondary observers with `;`
and no spaces.

## Several values in one cell

`observations.behavior` and `sampling_location_management.managementMethods` may hold more than one
value from their vocabulary, separated by `;` with no spaces, for example
`flying;nectaring` (behaviours in the order seen) or `prescribedFire;mown`. In the table
schema these fields carry `"rewi:separator": ";"` and a pattern that accepts only
vocabulary values joined that way, so a space, an empty value or an unknown value fails
validation. In the Excel workbook their dropdown offers single values and lets a typed
list through.

## Facilities

- `facilityPhase`: use the EIA-860 generator ID when a phase matches one generator, and `1`
  for a single-phase facility.
- `eiaPlantCode` is filled in only when `eiaStatus` is `assigned`. It is treated as
  sensitive and withheld from public outputs.
- `capacityMW_AC` and `projectFootprintArea_acres` describe the phase the row covers
  (`facilityPhase`); for a single-phase facility, the whole facility. Summing a plant's
  rows gives the plant total.
- `projectFootprintArea_acres` is the land directly occupied or enclosed by facility
  infrastructure: the fenced area for solar; turbine pads, roads and other permanent
  infrastructure for wind. For wind facilities this is much smaller than the project
  boundary, which also includes the land between turbines; do not use the boundary.
- `sampling_location_solar_arrays.panelDensity` is the ground coverage ratio (GCR): the panel area
  projected onto the ground divided by the ground area, roughly panel width ÷ row spacing,
  as a proportion from 0 to 1.
- A site has exactly one `siteType`. A plant with both solar and wind is two sites (one
  `solarFacility`, one `windFacility`) sharing `eiaPlantCode`, with different
  `facilityPhase` values.
- `transmission` sites have no `site_facilities` row; their lines are in
  `transmission_lines` (rule D36). Wind turbines that sampling locations refer to are in `turbines`
  (rule D37). Sampling locations link to them through `sampling_location_turbines` and
  `sampling_location_powerlines`.

## Reference sites

Surveys take place at infrastructure sites (`solarFacility`, `windFacility`,
`transmission`) and at reference sites they are compared with. A reference site is typed by
its land cover or management (`pasture`, `protectedNaturalArea`, …), not as a "reference"
type, and `site_references` says which infrastructure site it is a reference for:
`pairedControl` (matched to that site, compared one to one) or `unpairedControl`
(representative of its land cover or management type, not matched). A reference site may
serve several infrastructure sites. Every sampling location on it has `facilityElement`
`notOnFacility` (rules D34, D35).

A reference sampling location on the infrastructure site itself, for example just outside the
fence, is a sampling location on that site with `facilityElement` `notOnFacility`, grouped with
the sampling location it is compared with in `sampling_location_groups`.

## Sampling location coordinates

`sampling_locations.latitude` and `longitude` are the plot centre, the survey point, or the start
point of a transect. `coordinateUncertainty_m` (in `sites`, `sampling_locations` and
`opportunistic_observations`) is how far the true point could be from those coordinates,
for example the GPS accuracy. It is the accuracy of the point only, not the size of the
plot or the length of the transect, so it is not Darwin Core
`coordinateUncertaintyInMeters`.

## Sampling location groups

`sampling_location_groups` puts sampling locations into groups for analysis. A `block` holds sampling locations laid
out so that each treatment or condition being compared appears in it; a `pair` is two or
more sampling locations matched to be compared with each other; a `cluster` holds sampling locations close
enough that their results are likely not independent (spatial dependence), e.g. five
acoustic detectors within 200 m of each other along one fence line. A group may span sites, and a sampling location
may be in several groups, including several of one type (one row per sampling location and group).

Comparisons need no other table. For example, to compare a cluster of points on a
facility with a cluster of points on a restored-habitat reference site: give each set its
own `cluster` group, and put every point of both in one `pair` group. Which members are
references follows from their site (a reference site listed in `site_references`) or from
`facilityElement` `notOnFacility`.

## Habitat classes

`sampling_location_habitats` gives up to three habitat classes per sampling location. The `habitat-classes`
vocabulary is in a fixed order: `panelRows`, `openWater`, `riverine`, `riparian`,
`wetland`, `agriculture`, `woodland`, `shrubland`, `bareGround`, `desert`,
`managedHerbaceous`, `prairie`. Classify each part of a sampling location by the **first** class
in that order whose definition fits; the definitions, with NLCD-style cover thresholds,
are in `core/vocabularies/habitat-classes.csv` and on the workbook's Vocabularies sheet.
For example, ground under the panels is `panelRows` whatever grows there, and a pond
margin is `wetland`, not `riparian`.

`rank` 1 is the class covering the largest area of the sampling location, then 2 and 3 in
decreasing area. When `percentCover` is given, the classes of a sampling location add up to 100 or
less (rule D10) and a lower rank never has more cover than a higher one.
`sampling_locations.historicalLandUse` uses the same definitions for `prairie`, `shrubland`,
`woodland`, `desert`, `wetland`, `riparian` and `openWater`, applied to the land before
the facility.

## Vegetation management

`sampling_location_management` has one row per management period of a sampling location. `validFrom` and
`validTo` are both inclusive: `validTo` is the last day of the period, so the next period
starts the day after at the earliest, and periods must not overlap (rule D09). A blank
`validTo` means the period is still in effect.

- `managementMethods` lists one or more of `mown`, `hayed`, `grazed`, `rowCropped`,
  `prescribedFire`, `herbicide`, `none` and `hardSurface`, separated by `;`. Each method
  appears once, and `none` or `hardSurface` stands on its own (rule D32).
- `mowingsPerYear` is the average number of cuts a year, for example `3`, or `0.5` for
  every other year. It is filled in exactly when the methods include `mown` or `hayed`
  (rule D31).
- Whether the vegetation is native is recorded in `seedMixType`, not in the methods.

## Survey covariates and globe temperature

`survey_covariates` has one row per survey, variable, statistic and source. Each variable
has a fixed unit (`okta` for `skyCover`, `m/s` for `windSpeed`, `degC` for the
temperatures, `percent` for `relativeHumidity`) and a range (rule R10). `instrument` names
the make and model of the meter for values measured at the sampling location.

On solar sites, the radiant heat load is recorded as two black globe temperatures from the
same survey: `globeTemperatureUnderPanels`, in the shade directly under the panels, and
`globeTemperatureBetweenRows`, in direct sun in the aisle between rows. Both are taken
with the globe of a handheld heat-stress (WBGT) meter, its centre 10 cm above the ground
surface, read once the globe has settled. Their rows have `source` `inSituMeasurement` and
the meter model in `instrument`, because readings differ between meters (rule R16). The
range is −40 to 80 °C, since a black globe in full sun runs well above air temperature. On
sites without panels, leave both out.

## sampling_location_geometries

Optional shapes of your plots and transects go in one GeoJSON file,
`sampling_location_geometries.geojson`: a FeatureCollection in WGS84 (longitude first), with
`properties.samplingLocationID` on every feature. Lines for transects, polygons for plots, points
for points.

- **QGIS:** right-click the layer → Export → Save Features As… → Format *GeoJSON*, CRS
  *EPSG:4326 - WGS 84*. Keep only the `samplingLocationID` attribute.
- **ArcGIS Pro:** run *Features To JSON* with *Output to GeoJSON* and *Project to WGS_1984*
  checked.

## Asking for a new keyword theme or vocabulary value

Open a "Vocabulary value" issue on
[the standards repository](https://github.com/RenewableEnergyWildlifeInstitute/rewi_portal-standards/issues/new/choose)
with the value, a label and a definition. Values are added in a new minor version;
existing values are never removed.
