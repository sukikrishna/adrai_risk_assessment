#!/usr/bin/env python3
"""Download and unpack the public datasets used by analysis/adrai into data/external/.

Usage:  python3 -I analysis/scripts/fetch_data.py

Standard library only. Files already present are skipped. If an agency portal
blocks scripted downloads (FEMA sometimes does), download the file manually from
the listed URL into the target path and re-run.
"""
from __future__ import annotations

import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

EXT = Path(__file__).resolve().parents[2] / "data" / "external"

DATASETS = [
    # (url, local file, extract-to dir or None, members to extract or None)
    ("https://www.fema.gov/about/reports-and-data/openfema/nri/v120/NRI_Table_Counties.zip",
     "NRI_Table_Counties.zip", "nri", None),                                   # FEMA NRI v1.20
    ("https://www.epa.gov/system/files/documents/2025-06/egrid2023_data_rev2.xlsx",
     "egrid2023_data_rev2.xlsx", None, None),                                  # eGRID2023 rev 2
    ("https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_counties_national.zip",
     "2023_Gaz_counties_national.zip", "gaz", None),                           # Census Gazetteer
    ("https://files.wri.org/aqueduct/aqueduct-4-0-water-risk-data.zip",
     "aqueduct-4-0-water-risk-data.zip", "aqueduct",
     ["Aqueduct40_baseline_annual_y2023m07d05.csv"]),                          # WRI Aqueduct 4.0
    ("https://data.hydrosheds.org/file/HydroBASINS/standard/hybas_na_lev06_v1c.zip",
     "hybas_na_lev06_v1c.zip", "hybas", None),                                 # HydroBASINS lev06
    ("https://www.eia.gov/electricity/data/eia860/archive/xls/eia8602022.zip",
     "eia8602022.zip", "eia860_2022",
     ["3_1_Generator_Y2022.xlsx", "6_1_EnviroAssoc_Y2022.xlsx", "6_2_EnviroEquip_Y2022.xlsx", "LayoutY2022.xlsx"]),
]


def fetch(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  have {dest.name}")
        return
    print(f"  get  {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "adrai-risk-assessment/1.0 (research)"})
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as fh:
        shutil.copyfileobj(r, fh)


def extract(zpath: Path, outdir: Path, members) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            name = Path(info.filename).name
            if info.is_dir() or (members and name not in members):
                continue
            target = outdir / name                   # flatten; never trust archive paths
            if target.exists():
                continue
            with z.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)


SHEET = "https://docs.google.com/spreadsheets/d/1f2JJpbVo4dgUpgr-aLd-2JQ74b8yAWb6wQAcKk8MjL8/gviz/tq?tqx=out:csv&sheet="
PAPER_VERSION = "6/1/2026"
COMPLETE_LIST = EXT.parent / "facilities" / "dc_database_complete_list_2026-06-01.csv"


def fetch_facility_list() -> None:
    """Complete List tab of the public 'US Data Center database & emissions estimates' sheet.
    Not redistributed (contains FracTracker data); see data/facilities/README.md."""
    import csv
    import io
    req = urllib.request.Request(SHEET + "Read%20Me", headers={"User-Agent": "adrai-risk-assessment/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        rows = list(csv.reader(io.StringIO(r.read().decode("utf-8"))))
    updated = next((row[1] for row in rows if row and row[0].strip().startswith("Last Updated")), "?")
    if updated != PAPER_VERSION:
        print(f"  WARNING: facility sheet last updated {updated}; the paper used {PAPER_VERSION}. "
              "Scores will differ from the paper.")
    fetch(SHEET + "Complete%20List", COMPLETE_LIST)


def main() -> int:
    EXT.mkdir(parents=True, exist_ok=True)
    COMPLETE_LIST.parent.mkdir(parents=True, exist_ok=True)
    failed = []
    try:
        fetch_facility_list()
    except Exception as e:  # noqa: BLE001
        print(f"  FAILED facility list: {e}")
        failed.append(SHEET + "Complete%20List")
    for url, fname, outdir, members in DATASETS:
        dest = EXT / fname
        try:
            fetch(url, dest)
            if outdir:
                extract(dest, EXT / outdir, members)
        except Exception as e:  # noqa: BLE001
            print(f"  FAILED {fname}: {e}")
            failed.append(url)
    if failed:
        print("\nDownload these manually into data/external/:\n  " + "\n  ".join(failed))
        return 1
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
