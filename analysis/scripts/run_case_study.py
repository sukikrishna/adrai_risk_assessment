#!/usr/bin/env python3
"""Recompute every number in the paper's worked example.

Usage:  python3 -I analysis/scripts/run_case_study.py [--model FILE] [--sites FILE]

Writes to analysis/output/: results.json, site_indicators.csv, site_scores.csv,
tables.tex (LaTeX tables for the paper) and reconstruction.md (comparison with
the numbers reported in an earlier draft).
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adrai import grid  # noqa: E402
from adrai.framework import (Model, crossover_p, dirichlet_weights, load_config,  # noqa: E402
                             p_sweep, portfolio, rank_order)

OUT = ROOT / "output"

REBUTTAL = {  # numbers reported in the rebuttal / submitted Table 3, for comparison only
    "omega_grid": {"sarpy": 1241, "loudoun": 1648, "maricopa": 1133},
    "S_gen": {"sarpy": 0.308, "loudoun": 0.349, "maricopa": 0.898},
    "S_basin": {"sarpy": 0.055, "tenaska": 0.254, "kearney": 0.921, "loudoun": 0.056, "maricopa": 1.000},
    "R": {"sarpy": 0.524, "tenaska": 0.781, "kearney": 0.644, "loudoun": 0.374, "maricopa": 0.487},
    "W": {"sarpy": 0.125, "tenaska": 0.268, "kearney": 0.310, "loudoun": 0.142, "maricopa": 0.660},
    "E": {"sarpy": 0.433, "tenaska": 0.732, "kearney": 0.335, "loudoun": 0.273, "maricopa": 0.298},
    "G": {"sarpy": 0.820, "tenaska": 0.828, "kearney": 0.865, "loudoun": 0.531, "maricopa": 0.538},
    "C": {"sarpy": 0.647, "tenaska": 0.769, "kearney": 0.623, "loudoun": 0.438, "maricopa": 0.554},
}


def f3(x):
    return "--" if x is None else f"{x:.3f}"


def fmt_int(x):
    return f"{x:,.0f}".replace(",", "{,}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--sites", default=None)
    a = ap.parse_args()
    model = json.loads(Path(a.model).read_text()) if a.model else load_config("model.json")
    sites = json.loads(Path(a.sites).read_text()) if a.sites else load_config("sites.json")
    OUT.mkdir(exist_ok=True)

    m = Model(model, sites)
    res = m.run_sites()
    ids = [r["site"]["id"] for r in res]
    by = {r["site"]["id"]: r for r in res}
    comps = model["aggregation"]["components"]

    # ---------------- sensitivity
    ps = [p if p != "inf" else "inf" for p in model["sensitivity"]["p_values"]]
    sweep = p_sweep(res, model, ps)
    base_rank = rank_order({i: by[i]["score"]["R"] for i in ids})
    crossovers = {}
    for i in ids:
        for j in ids:
            if i < j:
                c = crossover_p(res, model, i, j)
                if c:
                    crossovers[f"{i}~{j}"] = c
    dirich = dirichlet_weights(res, model)

    add = m.run_sites(additive_water=True)
    add_by = {r["site"]["id"]: r for r in add}
    W_mult = [by[i]["score"]["W"] for i in ids]
    W_add = [add_by[i]["score"]["W"] for i in ids]
    add_summary = {
        "W_mult": dict(zip(ids, W_mult)), "W_add": dict(zip(ids, W_add)),
        "max_abs_dR": max(abs(add_by[i]["score"]["R"] - by[i]["score"]["R"]) for i in ids),
        "rank_changes": sum(rank_order({i: add_by[i]["score"]["R"] for i in ids})[i] != base_rank[i] for i in ids),
        "sd_W_mult": statistics.pstdev(W_mult), "sd_W_add": statistics.pstdev(W_add),
    }

    # ---------------- portfolio
    shares = model["portfolio"]["shares"]
    port = portfolio(res, shares, {
        "state": lambda r: r["ind"]["state"],
        "grid_unit": lambda r: r["ind"]["grid_unit"],
        "balancing_authority": lambda r: r["ind"]["ba"],
        "basin": lambda r: r["ind"]["basin"],
        "sponsor": lambda r: r["site"].get("sponsor"),
    })

    # ---------------- reconstruction of grid variables under alternative methods
    variants = {}
    for name, kw in {
        "rebuttal_method (subregion, all-tower, no hydro)": dict(unit="subrgn", include_hydro=False, exclude_saline=False, cooling_source="tower"),
        "default (subregion, EIA-860 cooling, freshwater only, no hydro)": dict(unit="subrgn", include_hydro=False, exclude_saline=True, cooling_source="eia860"),
        "subregion, EIA-860 cooling, incl. saline, no hydro": dict(unit="subrgn", include_hydro=False, exclude_saline=False, cooling_source="eia860"),
        "subregion, EIA-860 cooling, freshwater, with hydro": dict(unit="subrgn", include_hydro=True, exclude_saline=True, cooling_source="eia860"),
        "balancing authority, EIA-860 cooling, freshwater, no hydro": dict(unit="ba", include_hydro=False, exclude_saline=True, cooling_source="eia860"),
    }.items():
        st = grid.grid_stats(**kw)
        variants[name] = {}
        for i in ("sarpy", "loudoun", "maricopa"):
            u = grid.unit_for_county(by[i]["ind"]["fips"], kw["unit"])
            variants[name][i] = {"unit": u, "omega_grid": st[u]["omega_grid_L_per_MWh"], "S_gen": st[u]["S_gen"]}

    # ---------------- outputs
    results = {
        "omega_size": len(m.omega),
        "sites": {i: {"indicators": by[i]["ind"], "scores": by[i]["score"]} for i in ids},
        "p_sweep": sweep, "crossovers_p": crossovers, "dirichlet": dirich,
        "additive_water": add_summary, "portfolio": port, "grid_variants": variants,
        "config": {"model": model},
    }
    (OUT / "results.json").write_text(json.dumps(results, indent=2, default=str))

    ind_keys = list(res[0]["ind"].keys())
    with open(OUT / "site_indicators.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=ind_keys)
        w.writeheader()
        for r in res:
            w.writerow(r["ind"])
    with open(OUT / "site_scores.csv", "w", newline="") as fh:
        keys = ["id", "F", "G", "W", "E", "C", "O", "Rres", "R", "kappa", "flags"]
        w = csv.writer(fh)
        w.writerow(keys)
        for i in ids:
            s = by[i]["score"]
            w.writerow([i] + [s.get(k) for k in keys[1:-1]] + [";".join(s["flags"])])

    # ---------------- LaTeX tables
    L = []
    L.append("% Generated by analysis/scripts/run_case_study.py -- do not edit by hand.")
    L.append(f"% Reference set size |Omega| = {len(m.omega)}")
    L.append("% tab:results")
    for i in ids:
        s = by[i]["score"]
        L.append(f"{by[i]['site']['label']} & {f3(s['F'])} & {f3(s['G'])} & {f3(s['W'])} & {f3(s['E'])} & "
                 f"{f3(s['C'])} & {f3(s['O'])} & {f3(s['R'])} & {('--' if s.get('kappa') is None else format(s['kappa'], '.2f'))} \\\\")
    L.append("% tab:water")
    for i in ("sarpy", "tenaska", "kearney", "loudoun", "maricopa"):
        d = by[i]["ind"]
        L.append(f"{by[i]['site']['label']} & {d['S_basin']:.3f} & {fmt_int(d['omega_grid'])} & {d['S_gen']:.3f} \\\\")
    L.append("% tab:pmean")
    for p, vals in sweep.items():
        lab = {"1": "1 (linear)", "2": "2 (default)", "inf": "$\\infty$ (max)"}.get(p, p)
        L.append(f"{lab} & " + " & ".join(f"{vals[i]:.3f}" for i in ids) + " \\\\")
    L.append("% tab:dirichlet")
    for i in ids:
        d = dirich[i]
        L.append(f"{by[i]['site']['label']} & {d['median']:.3f} & {d['p05']:.3f} & {d['p95']:.3f} & {d['sd']:.3f} & {d['avg_rank_shift']:.3f} \\\\")
    L.append("% tab:portfolio")
    for k, v in port.items():
        L.append(f"{k} & {v:.3f} \\\\")
    (OUT / "tables.tex").write_text("\n".join(L) + "\n")

    # ---------------- reconstruction report
    R = ["# Reconstruction of the rebuttal numbers\n",
         f"Reference set: {len(m.omega)} facilities (facility sheet, de-duplicated on name+county+state, positive energy estimate, county resolved).\n",
         "## Grid water variables under alternative methods\n",
         "| Method | Sarpy ω (L/MWh) | Sarpy S_gen | Loudoun ω | Loudoun S_gen | Maricopa ω | Maricopa S_gen |",
         "|---|---|---|---|---|---|---|",
         "| **Rebuttal (reported)** | 1,241 | .308 | 1,648 | .349 | 1,133 | .898 |"]
    for name, v in variants.items():
        R.append(f"| {name} | {v['sarpy']['omega_grid']:,.0f} | {v['sarpy']['S_gen']:.3f} | {v['loudoun']['omega_grid']:,.0f} | "
                 f"{v['loudoun']['S_gen']:.3f} | {v['maricopa']['omega_grid']:,.0f} | {v['maricopa']['S_gen']:.3f} |")
    R.append("\n## Component scores: rebuttal vs recomputed\n")
    R.append("| Site | " + " | ".join(f"{k} (reb → new)" for k in ("S_basin", "G", "W", "E", "C", "R")) + " |")
    R.append("|---|" + "---|" * 6)
    for i in ids:
        s, d = by[i]["score"], by[i]["ind"]
        cells = []
        for k in ("S_basin", "G", "W", "E", "C", "R"):
            new = d[k] if k == "S_basin" else s[k]
            cells.append(f"{REBUTTAL[k].get(i, float('nan')):.3f} → {new:.3f}")
        R.append(f"| {i} | " + " | ".join(cells) + " |")
    sp = by["sarpy"]["ind"]
    R.append("\n## Sarpy observability gap\n")
    R.append(f"- Direct (reported withdrawal): {sp['direct_water_L']/1e6:,.0f} ML")
    R.append(f"- Electricity-mediated consumption: {sp['mwh']:,.0f} MWh × {sp['omega_grid']:,.0f} L/MWh = {sp['indirect_water_L']/1e6:,.0f} ML "
             f"(ratio {sp['indirect_water_L']/sp['direct_water_L']:.1f}×)")
    R.append(f"- Health damages: {sp['mwh']:,.0f} MWh × EPA BPK {sp['avert_region']} ({sp['bpk_cents_per_kWh']} ¢/kWh, low) = ${sp['health_usd']/1e6:,.1f}M/yr")
    R.append(f"- Average load: {sp['avg_load_MW']:,.0f} MW")
    (OUT / "reconstruction.md").write_text("\n".join(R) + "\n")

    # ---------------- console summary
    print(f"|Omega| = {len(m.omega)}")
    print(f"{'site':10s} " + " ".join(f"{k:>6s}" for k in ["F", "G", "W", "E", "C", "O", "Rres", "R"]) + "  flags")
    for i in ids:
        s = by[i]["score"]
        print(f"{i:10s} " + " ".join(f"{s[k]:6.3f}" for k in ["F", "G", "W", "E", "C", "O", "Rres", "R"]) + "  " + ",".join(s["flags"]))
    print("p sweep:", {p: {i: round(v, 3) for i, v in vals.items()} for p, vals in sweep.items()})
    print("crossovers:", {k: [round(x, 2) for x in v] for k, v in crossovers.items()})
    print("dirichlet:", {i: {k: round(v, 3) for k, v in d.items()} for i, d in dirich.items()})
    print("additive water:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in add_summary.items() if not isinstance(v, dict)},
          {i: (round(add_summary['W_mult'][i], 3), round(add_summary['W_add'][i], 3)) for i in ids})
    print("portfolio:", {k: round(v, 3) for k, v in port.items()})
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
