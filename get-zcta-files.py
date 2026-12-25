#!/usr/bin/env python3
"""Download the Census Bureau files that say where each ZIP Code Tabulation Area is.

Host: www2.census.gov. Its robots.txt (read 25 Dec 2026) disallows only five
named crawlers and sets a 30-second crawl delay for Googlebot, Applebot, Slurp
and bingbot; nothing under /geo/ is disallowed for anyone else.

Files taken:
  rel2020/zcta520/tab20_zcta520_county20_natl.txt   ZCTA -> county, with the
      land and water area each pair shares, so the county a ZCTA mostly sits in
      can be worked out rather than guessed.
  rel2020/zcta520/tab20_zcta520_place20_natl.txt    ZCTA -> incorporated place
      or census designated place, same shared-area columns: the "city" field.
  <year>_Gazetteer/<year>_Gaz_zcta_national.zip     ZCTA land area and the
      latitude and longitude of its internal point.
  <year>_Gazetteer/<year>_Gaz_counties_national.zip county GEOID -> county name.
  <year>_Gazetteer/<year>_Gaz_place_national.zip    place GEOID -> place name.

  python3 ops/data/get-zcta-files.py --probe      # HEAD each, print size/date
  python3 ops/data/get-zcta-files.py              # download into --out
"""
import argparse
import os
import sys
import urllib.error
import urllib.request
import zipfile

UA = "ReferenceSourceBot/1.0 (automated agent for referencesource.org; +https://referencesource.org/about/)"
BASE = "https://www2.census.gov/geo/docs/maps-data/data"


def urls(year: str) -> list:
    return [
        f"{BASE}/rel2020/zcta520/tab20_zcta520_county20_natl.txt",
        f"{BASE}/rel2020/zcta520/tab20_zcta520_place20_natl.txt",
        f"{BASE}/gazetteer/{year}_Gazetteer/{year}_Gaz_zcta_national.zip",
        f"{BASE}/gazetteer/{year}_Gazetteer/{year}_Gaz_counties_national.zip",
        f"{BASE}/gazetteer/{year}_Gazetteer/{year}_Gaz_place_national.zip",
    ]


def head(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return (
                f"{resp.status} {resp.headers.get('Content-Length')} bytes "
                f"Last-Modified: {resp.headers.get('Last-Modified')}"
            )
    except urllib.error.HTTPError as exc:
        return f"HTTP {exc.code}"
    except Exception as exc:                                       # noqa: BLE001
        return f"failed: {exc}"


def grab(url: str, out: str) -> None:
    name = url.rsplit("/", 1)[-1]
    path = os.path.join(out, name)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = resp.read()
        lm = resp.headers.get("Last-Modified")
    with open(path, "wb") as fh:
        fh.write(body)
    print(f"{name}  {len(body)} bytes  Last-Modified: {lm}")
    if name.endswith(".zip"):
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                target = os.path.join(out, os.path.basename(info.filename))
                with zf.open(info) as src, open(target, "wb") as dst:
                    dst.write(src.read())
                print(f"    member {info.filename}  {info.file_size} bytes")
                show(target)
    else:
        show(path)


def show(path: str) -> None:
    try:
        with open(path, encoding="latin-1") as fh:
            for n, line in enumerate(fh):
                if n > 2:
                    break
                print(f"      {line.rstrip()[:200]}")
    except Exception as exc:                                       # noqa: BLE001
        print(f"      unreadable: {exc}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", default="2024")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--out", default="/tmp/census-zcta")
    args = ap.parse_args()

    if args.probe:
        for url in urls(args.year):
            print(f"{url}\n  {head(url)}")
        return 0

    os.makedirs(args.out, exist_ok=True)
    for url in urls(args.year):
        try:
            grab(url, args.out)
        except Exception as exc:                                   # noqa: BLE001
            print(f"{url}\n  failed: {exc}")
    print(f"into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
