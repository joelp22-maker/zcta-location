#!/usr/bin/env python3
"""Build ops/packages/zcta-location/data.json from the Census files.

Input (downloaded by ops/data/get-zcta-files.py into --in):
  tab20_zcta520_county20_natl.txt   ZCTA <-> county, with AREALAND_PART
  tab20_zcta520_place20_natl.txt    ZCTA <-> place, with AREALAND_PART
  <year>_Gaz_zcta_national.txt      ZCTA land area and internal point
  <year>_Gaz_counties_national.txt  county GEOID -> name and state
  <year>_Gaz_place_national.txt     place GEOID -> name and state

The share of a ZCTA inside a county or place is AREALAND_PART divided by the
ZCTA's own land area, so a ZCTA that straddles a county line reports both with
the fraction in each, and the first entry is the one with the largest share.
Shares under 0.5 per cent of the ZCTA's land are dropped: they are slivers
where two boundaries cross, not a place anybody would name.

  python3 ops/data/build-zcta-location.py --in /tmp/census-zcta
"""
import argparse
import collections
import datetime as dt
import json
import os
import sys

MIN_SHARE = 0.005


def read_delim(path: str) -> list:
    """Census ships these files pipe-delimited (2025) or tab-delimited (2024)."""
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        first = fh.readline().rstrip("\r\n")
        sep = "|" if "|" in first else "\t"
        head = [c.strip() for c in first.split(sep)]
        out = []
        for line in fh:
            line = line.rstrip("\r\n")
            if not line:
                continue
            out.append(dict(zip(head, [c.strip() for c in line.split(sep)])))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="indir", default="/tmp/census-zcta")
    ap.add_argument("--year", default="2025")
    ap.add_argument("--out", default="ops/packages/zcta-location/data.json")
    args = ap.parse_args()

    j = lambda n: os.path.join(args.indir, n)                      # noqa: E731

    gaz = read_delim(j(f"{args.year}_Gaz_zcta_national.txt"))
    counties = read_delim(j(f"{args.year}_Gaz_counties_national.txt"))
    places = read_delim(j(f"{args.year}_Gaz_place_national.txt"))
    rel_co = read_delim(j("tab20_zcta520_county20_natl.txt"))
    rel_pl = read_delim(j("tab20_zcta520_place20_natl.txt"))

    # The 2025 gazetteer is the CURRENT list. The relationship file is the 2020
    # one, the same vintage as the ZCTA boundaries, and it carries its own names.
    # They differ: Connecticut replaced its eight counties with nine planning
    # regions in 2022, American Samoa's districts and villages are no longer
    # listed, 336 places have gone and 82 were renamed or reclassified. So every
    # county and place is named as the relationship file names it, and the 2025
    # name is carried beside it when it differs or is gone.
    gaz_co = {c["GEOID"]: c["NAME"] for c in counties}
    gaz_pl = {p["GEOID"]: p["NAME"] for p in places}
    fips_state = {}
    for c in counties:
        fips_state.setdefault(c["GEOID"][:2], c["USPS"])
    # States the 2025 gazetteer no longer lists any county for.
    fips_state.setdefault("60", "AS")
    fips_state.setdefault("66", "GU")
    fips_state.setdefault("69", "MP")
    fips_state.setdefault("78", "VI")

    county_tab = {}
    place_tab = {}
    for r in rel_co:
        gid = r.get("GEOID_COUNTY_20") or ""
        if gid and gid not in county_tab:
            county_tab[gid] = {"name": r["NAMELSAD_COUNTY_20"],
                               "state": fips_state.get(gid[:2], "")}
            now = gaz_co.get(gid)
            if now is None:
                county_tab[gid]["gone2025"] = True
            elif now != county_tab[gid]["name"]:
                county_tab[gid]["now"] = now
    for r in rel_pl:
        gid = r.get("GEOID_PLACE_20") or ""
        if gid and gid not in place_tab:
            place_tab[gid] = {"name": r["NAMELSAD_PLACE_20"],
                              "state": fips_state.get(gid[:2], "")}
            now = gaz_pl.get(gid)
            if now is None:
                place_tab[gid]["gone2025"] = True
            elif now != place_tab[gid]["name"]:
                place_tab[gid]["now"] = now

    zctas = {}
    for g in gaz:
        z = g["GEOID"]
        zctas[z] = {
            "lat": float(g["INTPTLAT"]),
            "lon": float(g["INTPTLONG"]),
            "sqmi": float(g["ALAND_SQMI"]),
            "co": [],
            "pl": [],
        }

    def attach(rows: str, key: str, geoid_col: str, land_col: str) -> int:
        dropped = 0
        parts = collections.defaultdict(list)
        for r in rows:
            z = r.get("GEOID_ZCTA5_20") or ""
            gid = r.get(geoid_col) or ""
            if not z or not gid or z not in zctas:
                if z and z not in zctas:
                    dropped += 1
                continue
            try:
                land = float(r["AREALAND_ZCTA5_20"]) or 0.0
                part = float(r[land_col]) or 0.0
            except ValueError:
                continue
            share = round(part / land, 4) if land else 0.0
            parts[z].append((gid, share))
        for z, lst in parts.items():
            lst = [p for p in lst if p[1] >= MIN_SHARE] or sorted(lst, key=lambda p: -p[1])[:1]
            lst.sort(key=lambda p: -p[1])
            zctas[z][key] = [[gid, share] for gid, share in lst]
        return dropped

    gone_co = attach(rel_co, "co", "GEOID_COUNTY_20", "AREALAND_PART")
    gone_pl = attach(rel_pl, "pl", "GEOID_PLACE_20", "AREALAND_PART")

    # States come from the counties a ZCTA sits in, largest share first.
    no_county = 0
    for z, rec in zctas.items():
        sts = []
        for gid, _share in rec["co"]:
            st = county_tab.get(gid, {}).get("state")
            if st and st not in sts:
                sts.append(st)
        rec["st"] = sts
        if not rec["co"]:
            no_county += 1

    used_co = {gid for rec in zctas.values() for gid, _ in rec["co"]}
    used_pl = {gid for rec in zctas.values() for gid, _ in rec["pl"]}

    data = {
        "meta": {
            "what": "Where each US ZIP Code Tabulation Area is: state, county, "
                    "place and the latitude and longitude of its internal point.",
            "built": dt.date.today().isoformat(),
            "zcta_vintage": "2020 Census ZCTAs (ZCTA5 2020)",
            "gazetteer_year": args.year,
            "sources": [
                {
                    "what": "ZCTA land area, internal point latitude and longitude",
                    "url": "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"
                           f"{args.year}_Gazetteer/{args.year}_Gaz_zcta_national.zip",
                },
                {
                    "what": "which county or counties each ZCTA lies in, and how much of it is in each",
                    "url": "https://www2.census.gov/geo/docs/maps-data/data/rel2020/"
                           "zcta520/tab20_zcta520_county20_natl.txt",
                },
                {
                    "what": "which place or places each ZCTA lies in, and how much of it is in each",
                    "url": "https://www2.census.gov/geo/docs/maps-data/data/rel2020/"
                           "zcta520/tab20_zcta520_place20_natl.txt",
                },
                {
                    "what": f"the {args.year} list of counties and places, used to say "
                            "which 2020 county or place has since gone or been renamed",
                    "url": "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"
                           f"{args.year}_Gazetteer/",
                },
            ],
            "caveat": "A ZCTA is the Census Bureau's area approximation of a USPS ZIP code, "
                      "not the ZIP code itself. ZIP codes that serve only post office boxes or "
                      "a single large customer have no ZCTA, so they are absent here.",
            "min_share": MIN_SHARE,
        },
        "counties": {gid: county_tab[gid] for gid in sorted(used_co) if gid in county_tab},
        "places": {gid: place_tab[gid] for gid in sorted(used_pl) if gid in place_tab},
        "zctas": {z: zctas[z] for z in sorted(zctas)},
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"), sort_keys=False)
        fh.write("\n")

    size = os.path.getsize(args.out)
    print(f"{args.out}  {size/1e6:.1f} MB")
    print(f"  ZCTAs {len(data['zctas'])}, counties named {len(data['counties'])}, "
          f"places named {len(data['places'])}")
    print(f"  ZCTAs with no county row: {no_county}; "
          f"relationship rows for ZCTAs not in the gazetteer: county {gone_co}, place {gone_pl}")
    print(f"  counties gone by {args.year}: "
          f"{sum(1 for c in data['counties'].values() if c.get('gone2025'))}; renamed: "
          f"{sum(1 for c in data['counties'].values() if c.get('now'))}")
    print(f"  places gone by {args.year}: "
          f"{sum(1 for p in data['places'].values() if p.get('gone2025'))}; renamed: "
          f"{sum(1 for p in data['places'].values() if p.get('now'))}")
    multi = sum(1 for r in data["zctas"].values() if len(r["co"]) > 1)
    multi_st = sum(1 for r in data["zctas"].values() if len(r["st"]) > 1)
    no_place = sum(1 for r in data["zctas"].values() if not r["pl"])
    print(f"  in more than one county: {multi}; in more than one state: {multi_st}; "
          f"in no named place: {no_place}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
