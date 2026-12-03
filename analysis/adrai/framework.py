"""Site-level screening framework: indicators, components, aggregation, flags,
sensitivity and portfolio measures. Standard library only.

Pipeline
--------
1. Build the reference set Omega from the facility sheet (``build_omega``).
2. Compute raw indicators for Omega facilities and for configured sites
   (``indicators_for``); Omega facilities are located at their county's
   internal point, configured sites at their own coordinates.
3. Percentile-rank data-driven indicators within Omega (mid-rank).
4. Components: G, W, E, C from data; F, O from the site's rubric inputs.
5. R_res = lambda_W W + lambda_E E; R(p) = weighted power mean of F,G,R_res,C,O.
"""
from __future__ import annotations

import bisect
import collections
import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

from . import factors as fx
from . import grid
from .data import aqueduct_bws, basin_at, counties, county_fips, facility_rows, nri, num

CONFIG = Path(__file__).resolve().parents[1] / "config"


def load_config(name: str) -> dict:
    return json.loads((CONFIG / name).read_text())


# ----------------------------------------------------------------- percentiles
class Ranker:
    """Mid-rank percentile of a value against a reference sample."""

    def __init__(self, values):
        self.v = sorted(x for x in values if x is not None)

    def __call__(self, x):
        if x is None or not self.v:
            return None
        lo = bisect.bisect_left(self.v, x)
        hi = bisect.bisect_right(self.v, x)
        return (lo + 0.5 * (hi - lo)) / len(self.v)


def power_mean(xs: dict, ws: dict, p) -> float:
    keys = [k for k in ws if xs.get(k) is not None]
    wsum = sum(ws[k] for k in keys)
    if p == "inf" or p == math.inf:
        return max(xs[k] for k in keys if ws[k] > 0)
    return (sum(ws[k] / wsum * xs[k] ** p for k in keys)) ** (1.0 / p)


# ----------------------------------------------------------------- reference set
@dataclass
class Facility:
    id: str
    label: str
    state: str
    fips: str
    lat: float
    lon: float
    mwh: float
    direct_water_L: float | None = None
    sponsor: str | None = None
    extra: dict = field(default_factory=dict)


def build_omega(model: dict) -> list[Facility]:
    """Reference set from the facility table configured in model['omega']."""
    from .data import REPO, coordinates_for
    cfg = model["omega"]
    col = cfg.get("columns", {"name": "facility_name", "county": "county", "state": "state"})
    path = REPO / cfg["path"] if cfg.get("path") else None
    statuses = set(cfg.get("statuses") or [])
    types = set(cfg.get("types") or [])
    seen = set()
    out = []
    cs = counties()
    for r in facility_rows(str(path) if path else None):
        if types and r.get("Type", "").strip() not in types:
            continue
        if statuses and r.get("Status", "").strip() not in statuses:
            continue
        key = tuple((r.get(col[k]) or "").strip().lower() for k in ("name", "county", "state"))
        if key in seen:
            continue
        mwh = num(r.get(cfg["mwh_column"]))
        st = (r.get(col["state"]) or "").strip()
        fips = county_fips(st, r.get(col["county"]) or "")
        if not mwh or mwh <= 0 or not fips or fips not in cs:
            continue
        seen.add(key)
        c = cs[fips]
        xy = coordinates_for(r) if cfg.get("use_facility_coordinates", True) else None
        lat, lon = xy if xy else (c["lat"], c["lon"])
        out.append(Facility(id=f"omega{len(out)}", label=r.get(col["name"], ""), state=st,
                            fips=fips, lat=lat, lon=lon, mwh=mwh,
                            extra={"exact_location": bool(xy), "status": r.get("Status", ""),
                                   "source": r.get("Source", "")}))
    return out


# Author-coded components are the unweighted mean of these documented sub-indicators (see config/sites.json).
SUBINDICATORS = {"F": ("intermediation", "disclosure_deficit"), "O": ("contract", "counterparty", "completion")}


# ----------------------------------------------------------------- indicators
def _bpk_region(fips: str, state: str) -> str | None:
    ba = grid.unit_for_county(fips, "ba")
    return fx.BA_TO_AVERT.get(ba)


def indicators_for(facs: list[Facility], model: dict, cluster_load: dict | None = None) -> list[dict]:
    g = model["grid"]
    unit = g["unit"]
    gstats = grid.grid_stats(unit, g["include_hydro"], g["exclude_saline"], g["cooling_source"])
    w = model["water"]
    cap = w["stress_cap"]
    bws = aqueduct_bws()
    N = nri()
    est = 0 if model["community"]["bpk_estimate"] == "low" else 1
    out = []
    for f in facs:
        u = grid.unit_for_county(f.fips, unit)
        gs = gstats.get(u, {})
        pf = basin_at(f.lon, f.lat)
        sb = bws.get(pf) if pf is not None else None
        sb = min(sb, cap) if sb is not None else None
        wue = (f.direct_water_L / (f.mwh * 1000.0)) if f.direct_water_L else w["default_wue_L_per_kWh"]
        omega = gs.get("omega_grid_L_per_MWh")
        sgen = gs.get("S_gen")
        direct = wue * 1000.0 * sb if sb is not None else None          # L/MWh x stress
        indirect = omega * sgen if omega is not None and sgen is not None else None
        wint = (w["beta_direct"] * direct + w["beta_indirect"] * indirect) if direct is not None and indirect is not None else None
        nr = N.get(f.fips, {})
        # NRI leaves ALRB blank where a hazard is not applicable: treat as zero expected loss.
        haz = {h: (num(nr.get(f"{h}_ALRB")) or 0.0) if nr else None for h in model["hazards"]}
        region = _bpk_region(f.fips, f.state)
        bpk = fx.EPA_BPK_CENTS_PER_KWH.get(region, (None, None))[est]
        health = f.mwh * 1000.0 * bpk / 100.0 if bpk is not None else None
        netgen = gs.get("net_gen_MWh")
        out.append({
            "id": f.id, "label": f.label, "state": f.state, "fips": f.fips,
            "grid_unit": u, "ba": grid.unit_for_county(f.fips, "ba"), "basin": pf,
            "mwh": f.mwh, "wue_L_per_kWh": wue,
            "S_basin": sb, "omega_grid": omega, "S_gen": sgen,
            "direct_stress_L_per_MWh": direct, "indirect_stress_L_per_MWh": indirect,
            "water_intensity_stress": wint,
            "direct_water_L": wue * f.mwh * 1000.0, "indirect_water_L": (omega or 0) * f.mwh,
            "facility_share": f.mwh / netgen if netgen else None,
            "cluster_share": (cluster_load or {}).get(u, 0.0) / netgen if netgen else None,
            "avg_load_MW": f.mwh / 8760.0,
            "tariff_status": fx.tariff_status(f.state),
            "sovi": num(nr.get("SOVI_SCORE")),
            "avert_region": region, "bpk_cents_per_kWh": bpk, "health_usd": health,
            **{f"haz_{h}": v for h, v in haz.items()},
        })
    return out


# ----------------------------------------------------------------- scoring
class Model:
    def __init__(self, model: dict | None = None, sites: dict | None = None):
        self.cfg = model or load_config("model.json")
        self.sites_cfg = sites or load_config("sites.json")
        self.omega = build_omega(self.cfg)
        unit = self.cfg["grid"]["unit"]
        self.cluster = collections.Counter()
        for f in self.omega:
            self.cluster[grid.unit_for_county(f.fips, unit)] += f.mwh
        self.omega_ind = indicators_for(self.omega, self.cfg, self.cluster)
        keys = (["S_basin", "water_intensity_stress", "facility_share", "cluster_share", "sovi", "health_usd",
                 "wue_L_per_kWh", "omega_grid", "S_gen", "direct_stress_L_per_MWh", "indirect_stress_L_per_MWh"]
                + [f"haz_{h}" for h in self.cfg["hazards"]])
        self.rank = {k: Ranker([r[k] for r in self.omega_ind]) for k in keys}

    # -- site facilities from config
    def site_facilities(self) -> list[Facility]:
        out = []
        for s in self.sites_cfg["sites"]:
            mwh = s.get("mwh")
            if mwh == "omega_county_median":
                vals = sorted(f.mwh for f in self.omega if f.fips == s["county_fips"])
                mwh = vals[len(vals) // 2] if len(vals) % 2 else 0.5 * (vals[len(vals) // 2 - 1] + vals[len(vals) // 2])
            elif mwh is None:
                mwh = s["mw"] * 8760.0 * s.get("capacity_factor", 0.6)
            out.append(Facility(id=s["id"], label=s["label"], state=s["state"], fips=s["county_fips"],
                                lat=s["lat"], lon=s["lon"], mwh=float(mwh),
                                direct_water_L=s.get("direct_water_L"), sponsor=s.get("sponsor"), extra=s))
        return out

    def score(self, ind: dict, site_cfg: dict | None = None, additive_water: bool = False) -> dict:
        cfg = self.cfg
        R = self.rank
        haz_p = [R[f"haz_{h}"](ind[f"haz_{h}"]) for h in cfg["hazards"]]
        haz_p = [x for x in haz_p if x is not None]
        G = sum(haz_p) / len(haz_p) if haz_p else None
        if additive_water:
            parts = [R["wue_L_per_kWh"](ind["wue_L_per_kWh"]), R["S_basin"](ind["S_basin"]),
                     R["omega_grid"](ind["omega_grid"]), R["S_gen"](ind["S_gen"])]
            W = sum(parts) / 4
        else:
            W = R["water_intensity_stress"](ind["water_intensity_stress"])
        E_parts = [R[k](ind[k]) for k in cfg["electricity"]["subindicators"]]
        E = sum(E_parts) / len(E_parts)
        cc = cfg["community"]
        C_parts = {"cost_allocation": cc["tariff_rubric"][ind["tariff_status"]],
                   "vulnerability": R["sovi"](ind["sovi"]),
                   "health": R["health_usd"](ind["health_usd"])}
        C = sum(C_parts[k] for k in cc["channels"]) / len(cc["channels"])
        lam = cfg["resource_stress"]
        Rres = lam["lambda_W"] * W + lam["lambda_E"] * E
        out = {"G": G, "W": W, "E": E, "C": C, "Rres": Rres,
               "C_parts": C_parts, "E_parts": dict(zip(cfg["electricity"]["subindicators"], E_parts)),
               "hazard_pct": {h: R[f"haz_{h}"](ind[f"haz_{h}"]) for h in cfg["hazards"]},
               "S_basin_pct": R["S_basin"](ind["S_basin"])}
        if site_cfg:
            for comp in ("F", "O"):
                c = site_cfg.get(comp, {})
                if "score" in c:
                    out[comp] = c["score"]
                else:
                    keys = SUBINDICATORS[comp]
                    subs = [c[k] for k in keys if isinstance(c.get(k), (int, float))]
                    out[comp] = sum(subs) / len(keys) if len(subs) == len(keys) else None
        ag = cfg["aggregation"]
        comps = {k: out.get(k) for k in ag["components"]}
        if all(v is not None for v in comps.values()):
            out["R"] = power_mean(comps, ag["weights"], ag["p"])
        out["flags"] = [fl["name"] for fl in cfg["flags"]
                        if R[fl["indicator"]](ind[fl["indicator"]]) is not None
                        and R[fl["indicator"]](ind[fl["indicator"]]) >= fl["percentile"]]
        return out

    def run_sites(self, additive_water: bool = False) -> list[dict]:
        facs = self.site_facilities()
        inds = indicators_for(facs, self.cfg, self.cluster)
        res = []
        for f, ind in zip(facs, inds):
            sc = self.score(ind, f.extra, additive_water)
            res.append({"site": f.extra, "ind": ind, "score": sc})
        return res


# ----------------------------------------------------------------- sensitivity
def p_sweep(results, cfg, ps):
    ag = cfg["aggregation"]
    out = {}
    for p in ps:
        out[str(p)] = {r["site"]["id"]: power_mean({k: r["score"][k] for k in ag["components"]}, ag["weights"], p)
                       for r in results}
    return out


def rank_order(vals: dict) -> dict:
    order = sorted(vals, key=lambda k: -vals[k])
    return {k: i + 1 for i, k in enumerate(order)}


def crossover_p(results, cfg, a: str, b: str, lo=1.0, hi=1000.0, n=4000):
    """All p in [lo, hi] at which the order of sites a and b flips (bisection-refined)."""
    ag = cfg["aggregation"]
    comp = {r["site"]["id"]: {k: r["score"][k] for k in ag["components"]} for r in results}

    def d(p):
        return power_mean(comp[a], ag["weights"], p) - power_mean(comp[b], ag["weights"], p)

    ps = [lo * (hi / lo) ** (i / n) for i in range(n + 1)]
    out = []
    for x0, x1 in zip(ps, ps[1:]):
        s0 = d(x0) > 0
        if (d(x1) > 0) != s0:
            for _ in range(60):
                m = 0.5 * (x0 + x1)
                if (d(m) > 0) == s0:
                    x0 = m
                else:
                    x1 = m
            out.append(0.5 * (x0 + x1))
    return out


def dirichlet_weights(results, cfg):
    sc = cfg["sensitivity"]
    ag = cfg["aggregation"]
    rng = random.Random(sc["seed"])
    ids = [r["site"]["id"] for r in results]
    comp = {r["site"]["id"]: {k: r["score"][k] for k in ag["components"]} for r in results}
    base = rank_order({i: power_mean(comp[i], ag["weights"], ag["p"]) for i in ids})
    draws = {i: [] for i in ids}
    shifts = {i: 0.0 for i in ids}
    n = sc["dirichlet_draws"]
    for _ in range(n):
        g = [rng.gammavariate(sc["dirichlet_alpha"], 1.0) for _ in ag["components"]]
        t = sum(g)
        ws = {k: x / t for k, x in zip(ag["components"], g)}
        vals = {i: power_mean(comp[i], ws, ag["p"]) for i in ids}
        rk = rank_order(vals)
        for i in ids:
            draws[i].append(vals[i])
            shifts[i] += abs(rk[i] - base[i])
    out = {}
    for i in ids:
        v = sorted(draws[i])
        m = sum(v) / n
        out[i] = {"median": v[n // 2], "p05": v[int(0.05 * n)], "p95": v[int(0.95 * n) - 1],
                  "sd": math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)),
                  "avg_rank_shift": shifts[i] / n}
    return out


# ----------------------------------------------------------------- portfolio
def portfolio(results, shares: dict, grouping_keys: dict) -> dict:
    a = shares
    assert abs(sum(a.values()) - 1) < 1e-9, "shares must sum to 1"
    Rj = {r["site"]["id"]: r["score"]["R"] for r in results}
    out = {"mu_P": sum(a[i] * Rj[i] for i in a), "N_eff": 1.0 / sum(x * x for x in a.values())}
    for g, keyf in grouping_keys.items():
        acc = collections.Counter()
        for r in results:
            i = r["site"]["id"]
            if i in a:
                acc[keyf(r)] += a[i]
        out[f"HHI_{g}"] = sum(v * v for v in acc.values())
    return out
