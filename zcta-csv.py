#!/usr/bin/env python3
"""Write the two CSV files that go in the zcta-location repository.

A package is for software that imports it; an analyst wants a file. Same data,
same build, two shapes:

  zcta-location.csv       one row per ZCTA: the county and place most of it is
                          in, its state, latitude, longitude and land area, and
                          how many counties it touches.
  zcta-county-shares.csv  one row per ZCTA-county pair, with the share of the
                          ZCTA's land in that county: the 9,790 ZCTAs that
                          straddle a county line, in full.

  python3 ops/data/zcta-csv.py --data ops/packages/zcta-location/npm/data.json \
      --out ops/packages/zcta-location/npm
"""
import argparse
import csv
import json
import os
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="ops/packages/zcta-location/npm/data.json")
    ap.add_argument("--out", default="ops/packages/zcta-location/npm")
    args = ap.parse_args()

    with open(args.data, encoding="utf-8") as fh:
        d = json.load(fh)
    counties, places, zctas = d["counties"], d["places"], d["zctas"]

    main_path = os.path.join(args.out, "zcta-location.csv")
    with open(main_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["zcta", "state", "states", "county_geoid", "county_name",
                    "county_retired", "county_count", "place_geoid", "place_name",
                    "latitude", "longitude", "land_sq_mi"])
        for z in sorted(zctas):
            r = zctas[z]
            co = r["co"][0] if r["co"] else None
            pl = r["pl"][0] if r["pl"] else None
            c = counties.get(co[0], {}) if co else {}
            p = places.get(pl[0], {}) if pl else {}
            w.writerow([
                z, (r["st"] or [""])[0], " ".join(r["st"]),
                co[0] if co else "", c.get("name", ""),
                "yes" if c.get("gone2025") else "no", len(r["co"]),
                pl[0] if pl else "", p.get("name", ""),
                r["lat"], r["lon"], r["sqmi"],
            ])

    share_path = os.path.join(args.out, "zcta-county-shares.csv")
    pairs = 0
    with open(share_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["zcta", "county_geoid", "county_name", "state",
                    "share_of_zcta_land", "county_retired_by_2025"])
        for z in sorted(zctas):
            for geoid, share in zctas[z]["co"]:
                c = counties.get(geoid, {})
                w.writerow([z, geoid, c.get("name", ""), c.get("state", ""), share,
                            "yes" if c.get("gone2025") else "no"])
                pairs += 1

    print(f"{main_path}  {len(zctas)} rows  {os.path.getsize(main_path)/1e6:.1f} MB")
    print(f"{share_path}  {pairs} rows  {os.path.getsize(share_path)/1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
