# Infrastructure-aware risk screening for AI data centers

This repository holds the code and data for the preprint *Towards Infrastructure-Aware AI Governance: Observability and Risk Screening for AI Data Center Investments*. It screens individual data-center sites using only public data, across five components: resource stress (water and electricity), geographic hazard, community cost, financial opacity and market mismatch. It also produces non-overridable flags, an observability score and portfolio concentration measures.

## Quick start

The code uses only the Python standard library (3.10+).

```bash
python3 -I analysis/scripts/fetch_data.py               # download public inputs (~1.5 GB)
python3 -I analysis/scripts/run_case_study.py           # recompute every number in the paper (~10 s)
python3 -I analysis/scripts/robustness.py --draws 2000  # robustness analysis (~5 min)
```

The outputs go to `analysis/output/`. The method, settings and how to screen a new site are described in [`analysis/README.md`](analysis/README.md).

## Layout

| Path | Contents |
|---|---|
| `analysis/adrai/` | Model code: data loaders, grid water intensity, scoring, sensitivity, portfolio |
| `analysis/config/` | `model.json` (all modelling choices) and `sites.json` (site inputs with sources) |
| `analysis/scripts/` | Data download, case study, robustness |
| `analysis/output/` | Generated results and LaTeX tables |
| `data/facilities/` | Facility data. Only openly licensed files are committed; see its README for the rest |
| `data/*/` | Earlier download scripts and U.S. government datasets for each risk component |

## Data and licences

The code is under the MIT License (`LICENSE`). The data keep their own terms:

- **U.S. federal datasets are in the public domain.** These are EPA eGRID and EPA benefits-per-kWh, EIA-860/923, FEMA National Risk Index, the Census Gazetteer, NOAA Storm Events, BLS and SEC EDGAR.
- **WRI Aqueduct 4.0** is CC BY 4.0. **HydroBASINS** comes with its own free licence that requires attribution. Neither is redistributed here; `fetch_data.py` downloads both.
- **IM3 Open Source Data Center Atlas** (`data/facilities/im3_atlas_locations.csv`) is ODbL 1.0: Mongird et al. (2026), https://doi.org/10.57931/3017294.
- **Not redistributed:** the FracTracker Alliance Open U.S. Data Centers Tracker, and the *US Data Center database & emissions estimates* compilation that includes it. `data/facilities/README.md` explains how to obtain them.

## Citation

If you use this code, please cite the preprint above.
