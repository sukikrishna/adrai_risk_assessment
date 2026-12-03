#!/usr/bin/env python3
"""Robustness of the worked-example results to every modelling choice.

Usage:  python3 -I analysis/scripts/robustness.py [--draws N]

1. One-at-a-time (OAT): change one choice from the default and record R and ranks.
2. Joint: draw N random combinations of all discrete choices, Dirichlet(1)
   component weights, and +/-0.10 uniform perturbations of the author-coded
   F and O scores; record rank frequencies and pairwise orderings.

Writes analysis/output/robustness.json, robustness.md and robustness.tex.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adrai.framework import Model, load_config, power_mean, rank_order  # noqa: E402

OUT = ROOT / "output"
HAZ13 = ["CWAV", "ERQK", "HAIL", "HWAV", "HRCN", "ISTM", "IFLD", "LNDS", "LTNG", "SWND", "TRND", "WFIR", "WNTW"]
HAZ17 = HAZ13 + ["AVLN", "CFLD", "TSUN", "VLCN"]
OLD_OMEGA = {"path": "data/geographic_vulnerability/data_center_impact_estimator/data/raw/google_sheet_raw.csv",
             "columns": {"name": "facility_name", "county": "county", "state": "state"},
             "types": [], "statuses": [], "mwh_column": "Energy Consumption (MWh) Low",
             "use_facility_coordinates": False}


def site(sites, sid):
    return next(s for s in sites["sites"] if s["id"] == sid)


# Each choice: name -> list of (label, function(model, sites) mutating in place). First = default.
CHOICES = {
    "reference set": [
        ("operating+expanding, 2026-06 database", lambda m, s: None),
        ("all non-cancelled statuses", lambda m, s: m["omega"].update(statuses=["Operating", "Expanding", "Proposed", "Approved/Permitted/Under construction"])),
        ("county centroids only", lambda m, s: m["omega"].update(use_facility_coordinates=False)),
        ("older 2,245-row export", lambda m, s: m.update(omega=copy.deepcopy(OLD_OMEGA))),
    ],
    "grid unit": [("eGRID subregion", lambda m, s: None), ("balancing authority", lambda m, s: m["grid"].update(unit="ba"))],
    "cooling data": [("EIA-860 reported", lambda m, s: None), ("all-tower assumption", lambda m, s: m["grid"].update(cooling_source="tower", exclude_saline=False))],
    "hydropower": [("excluded", lambda m, s: None), ("included", lambda m, s: m["grid"].update(include_hydro=True))],
    "hazard set": [("13 inland hazards", lambda m, s: None), ("17 hazards (+avalanche, coastal flood, tsunami, volcano)", lambda m, s: m.update(hazards=HAZ17))],
    "health estimate": [("EPA BPK low", lambda m, s: None), ("EPA BPK high", lambda m, s: m["community"].update(bpk_estimate="high"))],
    "default WUE": [("0.36 L/kWh", lambda m, s: None), ("0.48 L/kWh", lambda m, s: m["water"].update(default_wue_L_per_kWh=0.48))],
    "lambda (W,E)": [("(.5,.5)", lambda m, s: None), ("(.75,.25)", lambda m, s: m["resource_stress"].update(lambda_W=0.75, lambda_E=0.25)),
                     ("(.25,.75)", lambda m, s: m["resource_stress"].update(lambda_W=0.25, lambda_E=0.75))],
    "Nebraska cost-allocation score": [("0.5 (LB1010 statute)", lambda m, s: None), ("1.0 (terms not verified)", lambda m, s: m["community"]["tariff_rubric"].update(statute=1.0))],
    "Mesa energy": [("floor-area estimate", lambda m, s: None), ("Meta FY2024 reported (commissioning year)", lambda m, s: site(s, "mesa").update(mwh=24657, direct_water_L=57000000.0))],
    "power-mean p": [("2", lambda m, s: None), ("1", lambda m, s: m["aggregation"].update(p=1.0)), ("4", lambda m, s: m["aggregation"].update(p=4.0))],
    "Sarpy location": [("campus (basin 742941)", lambda m, s: None), ("north Sarpy (basin 742951)", lambda m, s: site(s, "sarpy").update(lat=41.15, lon=-96.04))],
    "Tenaska location": [("NE Gage Co.", lambda m, s: None),
                         ("Otoe Co. internal point", lambda m, s: site(s, "tenaska").update(county_fips="31131", lat=40.637992, lon=-96.131027))],
    "Tenaska size": [("1,000 MW", lambda m, s: None), ("3,000 MW", lambda m, s: site(s, "tenaska").update(mw=3000))],
    "capacity factor (proposed)": [("0.6", lambda m, s: None),
                                   ("0.8", lambda m, s: [site(s, i).update(capacity_factor=0.8) for i in ("tenaska", "kearney")])],
}


# The older export is not redistributed (see data/facilities/README.md); skip that variant if absent.
if not (ROOT.parent / OLD_OMEGA["path"]).exists():
    CHOICES["reference set"] = [o for o in CHOICES["reference set"] if o[0] != "older 2,245-row export"]


def run(model, sites):
    m = Model(model, sites)
    res = m.run_sites()
    return {r["site"]["id"]: r["score"] for r in res}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=400)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    base_m, base_s = load_config("model.json"), load_config("sites.json")
    base = run(base_m, base_s)
    ids = list(base)
    base_rank = rank_order({i: base[i]["R"] for i in ids})
    comps = base_m["aggregation"]["components"]

    # ---------- one at a time
    oat = []
    for cname, opts in CHOICES.items():
        for label, fn in opts[1:]:
            m, s = copy.deepcopy(base_m), copy.deepcopy(base_s)
            fn(m, s)
            sc = run(m, s)
            rk = rank_order({i: sc[i]["R"] for i in ids})
            oat.append({"choice": cname, "option": label, "R": {i: sc[i]["R"] for i in ids}, "rank": rk,
                        "flags": {i: sc[i]["flags"] for i in ids},
                        "W": {i: sc[i]["W"] for i in ids}, "E": {i: sc[i]["E"] for i in ids}})
            print(f"{cname:28s} {label:55s} " + " ".join(f"{i}:{sc[i]['R']:.3f}({rk[i]})" for i in ids), flush=True)

    # ---------- joint random sampling
    rng = random.Random(a.seed)
    rank_counts = {i: [0] * len(ids) for i in ids}
    pair = {(i, j): 0 for i in ids for j in ids if i != j}
    Rs = {i: [] for i in ids}
    flags = {i: 0 for i in ids}
    cache = {}
    for d in range(a.draws):
        m, s = copy.deepcopy(base_m), copy.deepcopy(base_s)
        pick = tuple(rng.randrange(len(opts)) for opts in CHOICES.values())
        # p and lambda are applied after scoring, so cache scored components on the rest
        key = tuple(k for k, c in zip(pick, CHOICES) if c not in ("power-mean p", "lambda (W,E)"))
        for k, opts in zip(pick, CHOICES.values()):
            opts[k][1](m, s)
        if key not in cache:
            cache[key] = run(m, s)
        sc = cache[key]
        lw, le = m["resource_stress"]["lambda_W"], m["resource_stress"]["lambda_E"]
        g = [rng.gammavariate(1.0, 1.0) for _ in comps]
        ws = {k: x / sum(g) for k, x in zip(comps, g)}
        vals = {}
        for i in ids:
            x = dict(sc[i])
            x["Rres"] = lw * x["W"] + le * x["E"]
            for c in ("F", "O"):
                x[c] = min(1.0, max(0.0, x[c] + rng.uniform(-0.1, 0.1)))
            vals[i] = power_mean({c: x[c] for c in comps}, ws, m["aggregation"]["p"])
            flags[i] += bool(sc[i]["flags"])
        rk = rank_order(vals)
        for i in ids:
            rank_counts[i][rk[i] - 1] += 1
            Rs[i].append(vals[i])
        for i in ids:
            for j in ids:
                if i != j and vals[i] > vals[j]:
                    pair[(i, j)] += 1
        if (d + 1) % 50 == 0:
            print(f"joint draw {d+1}/{a.draws} ({len(cache)} distinct data configurations)", flush=True)

    n = a.draws
    joint = {
        "draws": n, "distinct_data_configs": len(cache),
        "rank_freq": {i: [c / n for c in rank_counts[i]] for i in ids},
        "pairwise": {f"{i}>{j}": v / n for (i, j), v in pair.items()},
        "R_quantiles": {i: {"p05": sorted(Rs[i])[int(.05 * n)], "median": statistics.median(Rs[i]),
                            "p95": sorted(Rs[i])[int(.95 * n) - 1]} for i in ids},
        "flag_freq": {i: flags[i] / n for i in ids},
    }
    out = {"base": {i: {"R": base[i]["R"], "rank": base_rank[i]} for i in ids}, "oat": oat, "joint": joint}
    (OUT / "robustness.json").write_text(json.dumps(out, indent=2))

    # ---------- summaries
    L = ["# Robustness of the worked example\n", f"Base ranks: {base_rank}\n", "## One-at-a-time\n",
         "| Choice | Option | " + " | ".join(ids) + " | order |", "|---|---|" + "---|" * (len(ids) + 1)]
    L.append("| (default) | | " + " | ".join(f"{base[i]['R']:.3f}" for i in ids) + " | " + " > ".join(sorted(ids, key=lambda k: base_rank[k])) + " |")
    for o in oat:
        L.append(f"| {o['choice']} | {o['option']} | " + " | ".join(f"{o['R'][i]:.3f}" for i in ids) + " | "
                 + " > ".join(sorted(ids, key=lambda k: o['rank'][k])) + " |")
    L.append(f"\n## Joint ({n} draws, {len(cache)} distinct data configurations; Dirichlet weights; F,O ±0.10)\n")
    L.append("| Site | P(rank 1) | P(2) | P(3) | P(4) | P(5) | R 5th | median | 95th | flagged |")
    L.append("|---|" + "---|" * 9)
    for i in ids:
        q = joint["R_quantiles"][i]
        L.append(f"| {i} | " + " | ".join(f"{x:.2f}" for x in joint["rank_freq"][i]) +
                 f" | {q['p05']:.3f} | {q['median']:.3f} | {q['p95']:.3f} | {joint['flag_freq'][i]:.2f} |")
    L.append("\n### Pairwise P(row ranked above column)\n")
    L.append("| | " + " | ".join(ids) + " |")
    L.append("|---|" + "---|" * len(ids))
    for i in ids:
        L.append(f"| {i} | " + " | ".join("—" if i == j else f"{joint['pairwise'][f'{i}>{j}']:.2f}" for j in ids) + " |")
    (OUT / "robustness.md").write_text("\n".join(L) + "\n")
    T = ["% Generated by analysis/scripts/robustness.py"]
    for i in ids:
        q = joint["R_quantiles"][i]
        lo = min([base[i]["R"]] + [o["R"][i] for o in oat]); hi = max([base[i]["R"]] + [o["R"][i] for o in oat])
        rks = sorted(set([base_rank[i]] + [o["rank"][i] for o in oat]))
        T.append(f"{i} & {base[i]['R']:.3f} & {lo:.3f}--{hi:.3f} & {','.join(map(str, rks))} & "
                 + " & ".join(f"{x:.2f}" for x in joint["rank_freq"][i]) + f" & {q['p05']:.3f}--{q['p95']:.3f} \\\\")
    (OUT / "robustness.tex").write_text("\n".join(T) + "\n")
    print((OUT / "robustness.md").read_text())


if __name__ == "__main__":
    main()
