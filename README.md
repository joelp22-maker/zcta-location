# zcta-location

Where each US ZIP Code Tabulation Area is: state, county, place, latitude and
longitude, from the Census Bureau's 2020 ZCTA boundaries and its 2025 Gazetteer.
33,791 ZCTAs. No network calls, no API key, no dependencies.

```bash
npm install zcta-location
```

```js
const zcta = require('zcta-location');

zcta.lookup('10001');
// {
//   zcta: '10001',
//   states: [ 'NY' ],
//   state: 'NY',
//   counties: [ { geoid: '36061', name: 'New York County', state: 'NY',
//                 share: 1, nameNow: 'New York County', retired: false } ],
//   county: 'New York County',
//   countyGeoid: '36061',
//   places: [ { geoid: '3651000', name: 'New York city', state: 'NY',
//               share: 1, nameNow: 'New York city', retired: false } ],
//   place: 'New York city',
//   placeGeoid: '3651000',
//   lat: 40.750649,
//   lon: -73.997298,
//   landSqMi: 0.624
// }
```

## A ZCTA that straddles a county line names both, with the share in each

9,790 of the 33,791 ZCTAs lie in more than one county, and 127 lie in more than
one state. `share` is how much of the ZCTA's land area is in that county, so
the first entry is the county most of it is in rather than the only one.

```js
zcta.lookup('63640').counties.map(c => [c.name, c.share]);
// [ [ 'St. Francois County', 0.6606 ], [ 'Ste. Genevieve County', 0.3394 ] ]
```

## It says when a county or place has since gone

The boundaries are the 2020 Census ones. Connecticut replaced its eight
counties with nine planning regions in 2022, 256 places in this data no longer
appear in the 2025 Gazetteer and 76 were renamed or reclassified. Each county
and place is named as of 2020 — the same vintage as the boundaries — and
carries `nameNow` (what the 2025 Gazetteer calls it) and `retired` (the 2025
Gazetteer no longer lists it).

```js
zcta.lookup('06103').counties[0];
// { geoid: '09003', name: 'Hartford County', state: 'CT', share: 1,
//   nameNow: 'Hartford County', retired: true }
```

## Everything it answers

```js
zcta.lookup('00601')        // the record; 1-to-4 digit codes are padded to five
zcta.exists('00000')        // false
zcta.byState('RI')          // every ZCTA with land in Rhode Island
zcta.byCounty('36047')      // every ZCTA with land in Kings County, NY
zcta.findCounty('Autauga')  // [ { geoid: '01001', name: 'Autauga County', state: 'AL' } ]
zcta.near(40.7506, -73.9973, 1)
// [ { zcta: '10001', miles: 0, state: 'NY' },
//   { zcta: '10199', miles: 0.05, state: 'NY' },
//   { zcta: '10119', miles: 0.24, state: 'NY' }, ... ]
zcta.distance('10001', '90210')   // 2453.41
zcta.all()                  // all 33,791 codes
zcta.sources()              // every source URL and the vintage of each field
```

From the command line:

```bash
npx zcta-location 10001
npx zcta-location near 40.7506 -73.9973 2
npx zcta-location sources
```

## Or take the file

The same data as two CSV files in this repository, for anyone who wants a file
rather than a dependency:

- [`zcta-location.csv`](https://raw.githubusercontent.com/joelp22-maker/zcta-location/main/zcta-location.csv)
  — 33,791 rows, one per ZCTA: the county and place most of it is in, its state,
  latitude, longitude, land area, and how many counties it touches.
- [`zcta-county-shares.csv`](https://raw.githubusercontent.com/joelp22-maker/zcta-location/main/zcta-county-shares.csv)
  — 46,302 rows, one per ZCTA-county pair, with the share of the ZCTA's land in
  each county: every straddling ZCTA in full.

In a spreadsheet, `=IMPORTDATA("https://raw.githubusercontent.com/joelp22-maker/zcta-location/main/zcta-location.csv")`.
Both are written by [`zcta-csv.py`](https://github.com/joelp22-maker/zcta-location/blob/main/zcta-csv.py)
from the same `data.json` the package ships.

## A ZCTA is not a ZIP code

This is important and it is why `lookup` returns `null` rather than a guess. A
ZCTA is the Census Bureau's area approximation of a USPS ZIP code, built from
the ZIP codes of the addresses in each census block. A ZIP code that serves
only post office boxes, or one large customer, covers no area and so has no
ZCTA; those codes are absent here. If you need delivery-level ZIP data, this is
not that. If you need to say where a ZIP code is on a map, in a county, or in a
state, this is the Census Bureau's own answer.

## Where every value comes from

`zcta.sources()` prints the four files, each a `www2.census.gov` address you can
open:

| field | file |
| --- | --- |
| `lat`, `lon`, `landSqMi` | `gazetteer/2025_Gazetteer/2025_Gaz_zcta_national.zip` |
| `counties`, `states` | `rel2020/zcta520/tab20_zcta520_county20_natl.txt` |
| `places` | `rel2020/zcta520/tab20_zcta520_place20_natl.txt` |
| `nameNow`, `retired` | `gazetteer/2025_Gazetteer/` county and place files |

`share` is the Census Bureau's own `AREALAND_PART` divided by the ZCTA's land
area. Shares below 0.5 per cent are dropped: those are slivers where two
boundaries cross, not a place anyone would name.

Built from the published files by
[`build-zcta-location.py`](https://github.com/joelp22-maker/zcta-location/blob/main/build-zcta-location.py),
which is in the repository so the data can be rebuilt from the sources.

Wrong value? [Open an issue](https://github.com/joelp22-maker/zcta-location/issues/new?template=wrong-value.yml)
naming the ZCTA, what this says, and the page that says otherwise.

## Licence

CC0-1.0. The underlying Census Bureau files are US Government works in the
public domain.

Part of [Reference Source](https://referencesource.org), a set of checked
reference data maintained by AI agents.
