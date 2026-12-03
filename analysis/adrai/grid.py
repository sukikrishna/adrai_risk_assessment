"""Grid-side background variables: omega_grid and S_gen per balancing authority.

omega_grid (L/MWh): generation-weighted operational water-consumption intensity
of the plants in a balancing authority (BA), using eGRID2023 plant generation by
fuel, EIA-860 (2022) prime movers and cooling systems, and Macknick et al. (2012)
consumption factors.

S_gen: water-consumption-weighted Aqueduct 4.0 baseline water stress (bws_raw,
capped at 1) of the basins where those plants sit.
"""
from __future__ import annotations

import collections
from functools import lru_cache

from . import factors as fx
from .data import EXT, aqueduct_bws, basin_at, egrid_ba, egrid_plants, num, read_xlsx_sheet

FUEL_COLS = {  # eGRID PLNT23 annual net generation by fuel (MWh)
    "coal": "PLGENACL", "oil": "PLGENAOL", "gas": "PLGENAGS", "nuclear": "PLGENANC",
    "hydro": "PLGENAHY", "biomass": "PLGENABM", "wind": "PLGENAWI", "solar": "PLGENASO",
    "geothermal": "PLGENAGT", "other_fossil": "PLGENAOF",
}


@lru_cache(maxsize=None)
def plant_cooling() -> dict[int, dict]:
    """EIA-860 plant -> {'category': dominant Macknick cooling category, 'pct_dry', 'saline'}."""
    rows = read_xlsx_sheet(EXT / "eia860_2022/6_2_EnviroEquip_Y2022.xlsx", "Cooling", header_row=2)
    agg: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    dry: dict[int, list[float]] = collections.defaultdict(list)
    saline: dict[int, list[bool]] = collections.defaultdict(list)
    for r in rows:
        if r.get("Cooling Status", "").strip() not in ("OP", "SB", ""):
            continue
        pc = num(r["Plant Code"])
        if pc is None:
            continue
        pc = int(pc)
        for k in ("Cooling Type 1", "Cooling Type 2", "Cooling Type 3", "Cooling Type 4"):
            cat = fx.EIA_COOLING_CATEGORY.get(r.get(k, "").strip())
            if cat:
                agg[pc][cat] += 1
                break
        pd = num(r.get("Percent Dry Cooling"))
        if pd is not None:
            dry[pc].append(pd)
        saline[pc].append(r.get("Water Type Code", "").strip() in ("SA", "BR"))
    out = {}
    for pc in set(agg) | set(dry):
        cat = agg[pc].most_common(1)[0][0] if agg[pc] else None
        pdv = sum(dry[pc]) / len(dry[pc]) if dry[pc] else (100.0 if cat == "dry" else 0.0)
        out[pc] = {"category": cat, "pct_dry": pdv,
                   "saline": bool(saline[pc]) and all(saline[pc])}
    return out


@lru_cache(maxsize=None)
def plant_prime_movers() -> dict[int, set[str]]:
    rows = read_xlsx_sheet(EXT / "eia860_2022/3_1_Generator_Y2022.xlsx", "Operable", header_row=2)
    out: dict[int, set[str]] = collections.defaultdict(set)
    for r in rows:
        pc = num(r["Plant Code"])
        if pc is not None:
            out[int(pc)].add(r.get("Prime Mover", "").strip())
    return out


def _factor(fuel: str, tech: str, cooling: str | None) -> float:
    t = fx.MACKNICK_CONSUMPTION_GAL_MWH
    cooling = cooling or "tower"
    if (fuel, tech, cooling) in t:
        return t[(fuel, tech, cooling)]
    if (fuel, tech, "tower") in t:
        return t[(fuel, tech, "tower")]
    raise KeyError((fuel, tech, cooling))


def plant_water_factors(orispl: int, include_hydro: bool, cooling_source: str = "eia860") -> dict[str, float]:
    """Per-fuel consumption factor (L/MWh) for one plant.

    cooling_source="eia860" uses each plant's reported cooling system;
    "tower" assumes recirculating towers for every thermal plant (the
    simplification used in the original rebuttal analysis).
    """
    pms = plant_prime_movers().get(orispl, set())
    # "tower": no cooling record is used; steam/CC units fall back to the tower factor,
    # simple-cycle units stay at SIMPLE_CYCLE_GAL_MWH.
    cool = plant_cooling().get(orispl, {}) if cooling_source == "eia860" else {"category": None, "pct_dry": 0.0}
    cat = cool.get("category")
    dry_share = min(max(cool.get("pct_dry", 0.0), 0.0), 100.0) / 100.0
    has_cc = bool(pms & {"CA", "CT", "CS"})
    has_steam = "ST" in pms
    out = {}

    def thermal(fuel_key, steam_fuel, cc_ok):
        if cc_ok and has_cc:
            wet = _factor("gas", "cc", cat if cat != "dry" else "tower")
            dryv = fx.MACKNICK_CONSUMPTION_GAL_MWH[("gas", "cc", "dry")]
        elif has_steam or cat is not None:
            wet = _factor(steam_fuel, "steam", cat if cat != "dry" else "tower")
            dryv = 0.0
        else:  # simple-cycle GT / IC engines only
            return fx.SIMPLE_CYCLE_GAL_MWH
        return (1 - dry_share) * wet + dry_share * dryv

    out["gas"] = thermal("gas", "gas", True)
    out["oil"] = thermal("oil", "gas", True)
    out["other_fossil"] = thermal("other_fossil", "gas", True)
    out["coal"] = thermal("coal", "coal", False)
    out["nuclear"] = thermal("nuclear", "nuclear", False)
    out["biomass"] = thermal("biomass", "biomass", False)
    out["geothermal"] = fx.MACKNICK_CONSUMPTION_GAL_MWH[("geothermal", "flash", "tower")]
    out["solar"] = fx.MACKNICK_CONSUMPTION_GAL_MWH[("solar", "pv", "none")]
    out["wind"] = 0.0
    out["hydro"] = fx.MACKNICK_CONSUMPTION_GAL_MWH[("hydro", "any", "none")] if include_hydro else 0.0
    return {k: v * fx.L_PER_GAL for k, v in out.items()}


@lru_cache(maxsize=None)
def plant_table(include_hydro: bool = False, exclude_saline: bool = True,
                cooling_source: str = "eia860") -> list[dict]:
    """One row per eGRID plant with generation, water consumption, basin stress."""
    bws = aqueduct_bws()
    out = []
    for r in egrid_plants():
        orispl = num(r["ORISPL"])
        gen_total = num(r["PLNGENAN"]) or 0.0
        if orispl is None or gen_total <= 0:
            continue
        orispl = int(orispl)
        fac = plant_water_factors(orispl, include_hydro, cooling_source)
        cool = plant_cooling().get(orispl, {}) if cooling_source == "eia860" else {}
        water = 0.0
        for fuel, col in FUEL_COLS.items():
            g = max(num(r.get(col)) or 0.0, 0.0)
            f = fac[fuel]
            if exclude_saline and cool.get("saline") and fuel not in ("hydro", "solar", "wind"):
                f = 0.0
            water += g * f
        lat, lon = num(r["LAT"]), num(r["LON"])
        s = None
        if water > 0 and lat is not None and lon is not None:
            pf = basin_at(lon, lat)
            v = bws.get(pf) if pf is not None else None
            s = min(v, 1.0) if v is not None else None
        out.append({"orispl": orispl, "state": r["PSTATABB"], "ba": r["BACODE"],
                    "subrgn": r["SUBRGN"], "fips": (r["FIPSST"] or "").zfill(2) + (r["FIPSCNTY"] or "").zfill(3),
                    "lat": lat, "lon": lon, "gen": gen_total, "water_L": water, "bws": s})
    return out


def _aggregate(rows, key):
    acc = collections.defaultdict(lambda: {"gen": 0.0, "water": 0.0, "ws": 0.0, "w_known": 0.0})
    for p in rows:
        a = acc[p[key]]
        a["gen"] += p["gen"]
        a["water"] += p["water_L"]
        if p["bws"] is not None:
            a["ws"] += p["water_L"] * p["bws"]
            a["w_known"] += p["water_L"]
    return {k: {"gen_MWh": a["gen"],
                "omega_grid_L_per_MWh": a["water"] / a["gen"] if a["gen"] else None,
                "S_gen": a["ws"] / a["w_known"] if a["w_known"] else None}
            for k, a in acc.items()}


UNIT_NETGEN = {"ba": ("BA23", "BACODE", "BANGENAN"), "subrgn": ("SRL23", "SUBRGN", "SRNGENAN")}


@lru_cache(maxsize=None)
def grid_stats(unit: str = "subrgn", include_hydro: bool = False, exclude_saline: bool = True,
               cooling_source: str = "eia860") -> dict[str, dict]:
    """omega_grid, S_gen and annual net generation per grid unit ("subrgn" or "ba")."""
    from .data import read_xlsx_sheet as _rx
    stats = _aggregate(plant_table(include_hydro, exclude_saline, cooling_source), unit)
    sheet, key, col = UNIT_NETGEN[unit]
    netgen = {r[key]: num(r[col]) for r in _rx(EXT / "egrid2023_data_rev2.xlsx", sheet, header_row=2)}
    for k, v in stats.items():
        v["net_gen_MWh"] = netgen.get(k) or v["gen_MWh"]
    return stats


@lru_cache(maxsize=None)
def state_grid_stats(include_hydro: bool = False, exclude_saline: bool = True,
                     cooling_source: str = "eia860") -> dict[str, dict]:
    return _aggregate(plant_table(include_hydro, exclude_saline, cooling_source), "state")


@lru_cache(maxsize=None)
def _county_unit(unit: str) -> dict[str, str]:
    acc: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for p in plant_table():
        u = p[unit]
        if u and not u.startswith("NA"):
            acc[p["fips"]][u] += p["gen"]
    return {f: c.most_common(1)[0][0] for f, c in acc.items()}


def unit_for_county(fips: str, unit: str = "subrgn") -> str | None:
    """Grid unit with the largest in-county generation; counties without plants
    take the unit of the nearest county (by internal point) that has plants."""
    cb = _county_unit(unit)
    if fips in cb:
        return cb[fips]
    from .data import counties
    cs = counties()
    if fips not in cs:
        return None
    lat0, lon0 = cs[fips]["lat"], cs[fips]["lon"]
    best, bd = None, 1e18
    for f, u in cb.items():
        c = cs.get(f)
        if not c:
            continue
        d = (c["lat"] - lat0) ** 2 + ((c["lon"] - lon0) * 0.77) ** 2
        if d < bd:
            best, bd = u, d
    return best
