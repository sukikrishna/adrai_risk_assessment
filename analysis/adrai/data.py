"""Loaders for the public datasets used by the framework (stdlib only).

All paths are relative to the repository's ``data/`` directory. Run
``analysis/scripts/fetch_data.py`` first to download the external files.
"""
from __future__ import annotations

import csv
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "data"
EXT = DATA / "external"
FACILITY_SHEET = DATA / "geographic_vulnerability/data_center_impact_estimator/data/raw/google_sheet_raw.csv"  # older 2,245-row export
FACILITIES = DATA / "facilities"
COMPLETE_LIST = FACILITIES / "dc_database_complete_list_2026-06-01.csv"   # "US Data Center database & emissions estimates", Complete List tab
FRACTRACKER = FACILITIES / "fractracker_data_centers.csv"                  # FracTracker Alliance export
IM3 = FACILITIES / "im3_atlas_locations.csv"  # IM3 Open Source Data Center Atlas (ODbL 1.0): name, state, county, sq ft, coordinates


def num(x) -> float | None:
    if x is None:
        return None
    s = str(x).replace(",", "").replace("$", "").strip()
    if s in ("", "-9999", "nan", "None"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _norm_county(name: str) -> str:
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = name.lower().replace("saint ", "st ").replace("st. ", "st ").replace(".", "")
    name = re.sub(r"\b(county|parish|city and borough|borough|census area|municipality)\b", "", name)
    return re.sub(r"[^a-z ]", "", name).strip()


# --------------------------------------------------------------------- counties
@lru_cache(maxsize=None)
def counties() -> dict[str, dict]:
    """Census 2023 Gazetteer: GEOID -> {state, name, lat, lon}."""
    path = EXT / "gaz/2023_Gaz_counties_national.txt"
    out = {}
    with open(path, encoding="latin-1") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            r = {k.strip(): v.strip() for k, v in r.items()}
            out[r["GEOID"]] = {
                "state": r["USPS"], "name": r["NAME"],
                "lat": float(r["INTPTLAT"]), "lon": float(r["INTPTLONG"]),
            }
    return out


@lru_cache(maxsize=None)
def county_lookup() -> dict[tuple[str, str], str]:
    """(state, normalized county name) -> GEOID. Independent cities keep 'city'."""
    out = {}
    for geoid, c in counties().items():
        nm = c["name"]
        key = _norm_county(nm)
        if nm.lower().endswith(" city") and c["state"] in ("VA", "MD", "MO", "NV"):
            out[(c["state"], key)] = geoid  # independent city
            key = key  # also allow bare name if not taken by a county
        out.setdefault((c["state"], key), geoid)
    return out


def county_fips(state: str, county: str) -> str | None:
    if not state or not county:
        return None
    return county_lookup().get((state.strip().upper(), _norm_county(county)))


# --------------------------------------------------------------------- facilities
@lru_cache(maxsize=None)
def facility_rows(path: str | None = None) -> list[dict]:
    with open(path or FACILITY_SHEET, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _nkey(*parts) -> tuple:
    return tuple(re.sub(r"[^a-z0-9]", "", (p or "").lower()) for p in parts)


@lru_cache(maxsize=None)
def facility_coordinates() -> dict[tuple, tuple[float, float]]:
    """(name, state) -> (lat, lon) from the IM3 and FracTracker source tables.
    Only unambiguous keys are kept (a key mapping to several distant points is dropped)."""
    pts: dict[tuple, list[tuple[float, float]]] = {}
    for path, nm, st, la, lo in ((IM3, "Facility Name", "State", "Latitude", "Longitude"),
                                 (FRACTRACKER, "facility_name", "state", "lat", "long")):
        if not path.exists():
            continue
        for r in facility_rows(str(path)):
            lat, lon = num(r.get(la)), num(r.get(lo))
            if lat is None or lon is None:
                continue
            pts.setdefault(_nkey(r.get(nm), r.get(st)), []).append((lat, lon))
    # IM3 names are often just the operator; add a (name, state, county, sqft) key.
    if IM3.exists():
        for r in facility_rows(str(IM3)):
            lat, lon = num(r.get("Latitude")), num(r.get("Longitude"))
            if lat is not None and lon is not None:
                k = _nkey(r.get("Facility Name"), r.get("State"), r.get("County"), str(int(num(r.get("Square Feet")) or 0)))
                pts.setdefault(k, []).append((lat, lon))
    out = {}
    for k, v in pts.items():
        if max(abs(a[0] - v[0][0]) + abs(a[1] - v[0][1]) for a in v) < 0.05:
            out[k] = v[0]
    return out


def coordinates_for(row: dict) -> tuple[float, float] | None:
    """Coordinates for a Complete-List row, or None (caller falls back to county centroid)."""
    c = facility_coordinates()
    k4 = _nkey(row.get("Facility Name"), row.get("State"), row.get("County"),
               str(int(num(row.get("Sq Footage")) or 0)))
    return c.get(k4) or c.get(_nkey(row.get("Facility Name"), row.get("State")))


# --------------------------------------------------------------------- FEMA NRI
@lru_cache(maxsize=None)
def nri() -> dict[str, dict]:
    path = EXT / "nri/NRI_Table_Counties.csv"
    with open(path, encoding="utf-8-sig") as f:
        return {r["STCOFIPS"]: r for r in csv.DictReader(f)}


# --------------------------------------------------------------------- Aqueduct
@lru_cache(maxsize=None)
def aqueduct_bws() -> dict[int, float]:
    """Aqueduct 4.0 baseline annual water stress (raw ratio) by HydroBASINS PFAF_ID (US rows)."""
    path = EXT / "aqueduct/Aqueduct40_baseline_annual_y2023m07d05.csv"
    out: dict[int, float] = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["gid_0"] != "USA":
                continue
            v = num(r["bws_raw"])
            pf = num(r["pfaf_id"])
            if v is None or pf is None:
                continue
            out[int(pf)] = v
    return out


@lru_cache(maxsize=None)
def basin_index():
    from .geo import PolygonIndex, read_polygon_shapefile
    return PolygonIndex(read_polygon_shapefile(EXT / "hybas/hybas_na_lev06_v1c.shp"))


@lru_cache(maxsize=None)
def basin_at(lon: float, lat: float) -> int | None:
    p = basin_index().lookup(lon, lat)
    return int(p.attrs["PFAF_ID"]) if p else None


def bws_at(lon: float, lat: float) -> float | None:
    pf = basin_at(lon, lat)
    return aqueduct_bws().get(pf) if pf is not None else None


# --------------------------------------------------------------------- xlsx (stdlib)
def read_xlsx_sheet(path: Path, sheet_name: str, header_row: int = 2) -> list[dict]:
    """Read one worksheet of an .xlsx into dicts. ``header_row`` is 1-based."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        relmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        target = None
        for s in wb.find("m:sheets", ns):
            if s.attrib["name"] == sheet_name:
                target = relmap[s.attrib[f"{{{ns['r']}}}id"]]
        if target is None:
            raise KeyError(f"sheet {sheet_name!r} not found")
        target = target.lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        rows: list[list[str]] = []
        with z.open(target) as fh:
            for _, el in ET.iterparse(fh):
                if el.tag == f"{{{ns['m']}}}row":
                    vals: dict[int, str] = {}
                    for c in el.findall("m:c", ns):
                        ref = c.attrib["r"]
                        col = 0
                        for ch in re.match(r"[A-Z]+", ref).group(0):
                            col = col * 26 + (ord(ch) - 64)
                        v = c.find("m:v", ns)
                        t = c.attrib.get("t")
                        if t == "s" and v is not None:
                            vals[col] = shared[int(v.text)]
                        elif t == "inlineStr":
                            vals[col] = "".join(x.text or "" for x in c.iter(f"{{{ns['m']}}}t"))
                        else:
                            vals[col] = v.text if v is not None else ""
                    width = max(vals) if vals else 0
                    rows.append([vals.get(i, "") for i in range(1, width + 1)])
                    el.clear()
    header = rows[header_row - 1]
    out = []
    for r in rows[header_row:]:
        out.append({h: (r[i] if i < len(r) else "") for i, h in enumerate(header) if h})
    return out


@lru_cache(maxsize=None)
def egrid_plants() -> list[dict]:
    return read_xlsx_sheet(EXT / "egrid2023_data_rev2.xlsx", "PLNT23", header_row=2)


@lru_cache(maxsize=None)
def egrid_ba() -> list[dict]:
    return read_xlsx_sheet(EXT / "egrid2023_data_rev2.xlsx", "BA23", header_row=2)


@lru_cache(maxsize=None)
def egrid_subregions() -> list[dict]:
    return read_xlsx_sheet(EXT / "egrid2023_data_rev2.xlsx", "SRL23", header_row=2)
