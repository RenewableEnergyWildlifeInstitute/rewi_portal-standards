# Dataset tags

The tags a portal shows on datasets, from REWI's metadata dictionary (v2, December
2026). Each category is a vocabulary in `core/vocabularies/`. Where the data already say
which tag applies, the portal **derives** the tag. Owners **add** the tags the data cannot
give, through the package properties named below. A derived tag is never typed in: the
same rule gives the same tags in every portal and export.

| Category | Vocabulary | How a dataset gets it | Package property (added by hand) |
| --- | --- | --- | --- |
| Taxa groups (hierarchical) | `taxa-groups` | Derived from `taxa` through `taxa-tag-members`, with every broader group | `taxaGroups` |
| Special interest taxa | `special-interest-taxa` | Derived from `taxa` through `taxa-tag-members` | `specialInterestTaxa` |
| Technology type | `technology-types` | Derived from `sites.siteType` (`fromSiteType`) | `technologyTypes` |
| FWS region | `fws-regions` | Derived from `sites.stateCode` (`us-states.fwsRegion`) | none |
| Continent | `continents` | Derived from `sites.stateCode` (`us-states.continent`) | none |
| Themes: hot topics, solar and wind interaction summaries | `keyword-themes` (`category` column) | Chosen by hand | `themes` |

## Taxa groups

`taxa-groups` is a hierarchy. Each group's `broader` column names its parent; SKOS
`broader`/`narrower` is the same structure.

```text
animals
  vertebrates
    birds
    mammals
      terrestrialMammals
      aquaticMammals
      bats
    reptiles
    amphibians
    fish
  invertebrates
vegetation
soilsAndBiocrust
microclimates
```

The dictionary lists the eleven groups from Birds to Vegetation. `animals`, `vertebrates`
and `mammals` were added (`source` says so) so that the dictionary's groups have parents.
A dataset with bats is then also tagged mammals, vertebrates and animals.
`soilsAndBiocrust` and `microclimates` have no member taxa, so owners tag them by hand.

## Special interest taxa

`special-interest-taxa` is a separate, flat category: taxa of conservation concern to
stakeholders, such as Migratory Tree Bats, Eagles and Desert Tortoise. It is not part of
the taxa-group hierarchy, so a dataset with a hoary bat gets both the Bats taxa group and
the Migratory Tree Bats special interest tag.

## Which taxa a tag covers

`taxa-tag-members.csv` has one row per taxon and tag. Its columns:

- `tag`: a value of either vocabulary;
- `relation`: `include` or `exclude`;
- `taxonRank` and `scientificName`;
- `comments`.

A taxon has the tag when at least one `include` row of the tag matches it and no `exclude`
row does. A row matches a `taxa` row as follows:

- **kingdom to genus:** the `taxa` column of that rank (`kingdom`, `phylum`, `class`,
  `order`, `family`, `genus`) equals `scientificName`. `taxa` rows without their higher
  classification match only species rows, so a portal should fill the higher ranks from
  its taxonomic backbone first.
- **species:** `taxa.scientificName` equals it, or starts with it plus a space (its
  subspecies).
- **subspecies:** `taxa.scientificName` equals it.
- **`tag`:** `scientificName` names another tag, and every taxon that tag covers matches.
  For example, `terrestrialMammals` excludes the tag `aquaticMammals`.

A dataset has a tag when any of its taxa has it. For taxa groups it also has every broader
group. Some groups list the same taxa under several names, because class and order names
differ between taxonomic backbones (e.g. whales in order Cetacea or Artiodactyla).

## Technology type, FWS region and continent

- **Technology type:** each site whose `siteType` is a `fromSiteType` gets that technology:
  `solarFacility` → `pvSolar`, `windFacility` → `landBasedWind`, `transmission` →
  `transmission`. Owners correct or add technologies with `technologyTypes`, for
  example `cspSolar`, `offshoreWind`, `geothermal` or `battery`, which no `siteType`
  implies. A reference site takes the technology of the infrastructure site it is paired
  with (`site_references`).
- **FWS region and continent:** from each site's `stateCode`, through `us-states.csv`
  (every US state, DC and the five inhabited territories). The dictionary's Region 5
  list omits Connecticut; `us-states` puts it in Region 5 and marks that as inferred.
