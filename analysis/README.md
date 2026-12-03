# Site-level screening model (analysis code for the paper)

This folder recomputes every number in the paper's worked example from public data. It replaces the original analysis scripts, which were lost.

The code uses only the Python standard library (3.10+), with no pandas, numpy or GIS packages, so it runs on any machine.

```bash
python3 -I analysis/scripts/fetch_data.py      # downloads ~1.5 GB into data/external/
python3 -I analysis/scripts/run_case_study.py  # ~10 s; writes analysis/output/
python3 -I analysis/scripts/robustness.py --draws 2000  # ~5 min; robustness.{md,json,tex}
```

Outputs, all in `analysis/output/`:

| File | Contents |
|---|---|
| `site_indicators.csv` | Raw indicators for every site |
| `site_scores.csv` | Component scores, R and flags |
| `results.json` | Everything above, plus the p-sweep, Dirichlet weights, additive-water check, portfolio and grid-method variants |
| `tables.tex` | LaTeX table rows for the paper |
| `reconstruction.md` | Rebuttal numbers next to the recomputed ones |

## Model

| Component | Indicator(s) | Data | Scale |
|---|---|---|---|
| **G** hazard | Mean percentile of 13 NRI annualized loss ratios (building value): CWAV, ERQK, HAIL, HWAV, HRCN, ISTM, IFLD, LNDS, LTNG, SWND, TRND, WFIR, WNTW | FEMA NRI v1.20, county | percentile in Ω |
| **W** water | Percentile of `β1·WUE·S_basin + β2·ω_grid·S_gen` (stress-weighted L per MWh) | Aqueduct 4.0 `bws_raw` (cap 1) at the site's HydroBASINS lev-6 basin; ω_grid and S_gen from `grid.py` | percentile in Ω |
| **E** electricity | Mean percentile of (facility MWh / grid-unit net generation) and (all Ω data-center MWh in the unit / unit net generation) | eGRID2023 SRL23/BA23 | percentile in Ω |
| **C** community | Mean of: cost-allocation rubric (EEI large-load tariff approved .25; EEI pending, or a state statute enabling public-power cost allocation such as Nebraska's LB1010, .5; neither 1.0); percentile of NRI SOVI score; percentile of health damages = MWh × EPA benefits-per-kWh (low) | EEI July 2026; NRI; EPA BPK 3rd ed. by AVERT region | mixed |
| **F** opacity | Mean of intermediation (0 / 0.5 / 1) and disclosure deficit (share of 7 fields not in operator disclosures or government records) | operator reports, permits, hearings | absolute |
| **O** mismatch | Mean of contract coverage (0 / 0.5 / 1), counterparty strength (investment-grade rating 0, else 1) and completion risk (0 if operating; else share of: no land-use approval, no secured power, county moratorium) | fact sheets, ratings, permits, moratorium reports | absolute |
| **R_res** | λ_W·W + λ_E·E | | |
| **R** | Weighted power mean of F, G, R_res, C, O (default p = 2, equal weights) | | |

Grid variables (`adrai/grid.py`):
- **ω_grid** is the generation-weighted water-consumption intensity of all eGRID2023 plants in the grid unit. Each plant's factor depends on fuel, technology and cooling:
  - Technology (combined cycle, steam or simple cycle) comes from EIA-860 2022 prime movers.
  - Cooling comes from the EIA-860 2022 cooling systems: tower, once-through, pond, dry, and hybrid via the percent dry-cooling field.
  - Factors are the Macknick et al. (2012) median consumption values.
  - Plants cooled only by saline or brackish water are excluded by default.
  - Hydropower evaporation is excluded by default and can be switched on.
- **S_gen** is the consumption-weighted Aqueduct stress of the basins hosting those plants.
- **Grid unit** is the eGRID subregion by default, or the balancing authority (`grid.unit` in `model.json`). Counties are assigned to the unit with the largest in-county generation; counties without plants take the unit of the nearest county that has plants.

The reference set Ω is built from `data/facilities/dc_database_complete_list_2026-06-01.csv`. That file is the "Complete List" tab of the *US Data Center database & emissions estimates* workbook (last updated 1 June 2026, 2,839 records), which combines three sources:
- the FracTracker Alliance *Open U.S. Data Centers Tracker*
- the PNNL *IM3 Open Source Data Center Atlas*
- Oil & Gas Watch behind-the-meter projects

The workbook's source notes are saved in `data/facilities/dc_database_readme.csv`.

Ω keeps facilities with status Operating or Expanding, de-duplicates on name + county + state, and requires a positive energy estimate and a resolvable county. That leaves **1,386 facilities**. The same filter without the energy and county requirements gives 1,589 facilities, which matches the rebuttal's "1,592" to within 3.

Facilities take their coordinates from `im3_atlas_locations.csv` (committed) and, if you have it, `fractracker_data_centers.csv` (not committed) where the names match. With both files 694 facilities are placed exactly; the rest use their county's internal point. Without the FracTracker file, scores are unchanged to three decimals. The older 2,245-row export is used only as a robustness variant, and only if you have a local copy.

Note that the facility energy estimates come from the workbook, which sizes facilities without a reported MW at 10 kW per 33 sq ft rack with capacity factor 0.6. These estimates are only used as ranks. Their absolute sums (e.g. a cluster's share of subregional generation) are inflated and should not be quoted.

Flags are listed in `model.json`. The default flag fires when host-basin water stress is at or above the 80th percentile of Ω. Flags are reported regardless of R.

## Robustness (`scripts/robustness.py`)

The script runs two analyses:
1. **One-at-a-time.** Each modelling choice is switched away from the default while everything else stays fixed. The choices are:
   - reference set
   - grid unit
   - cooling data
   - hydropower
   - hazard set
   - health estimate
   - WUE
   - λ
   - Nebraska cost-allocation score (LB1010 statute .5 or unverified 1.0)
   - Mesa energy use (floor-area estimate or Meta's commissioning-year figure)
   - p
   - Sarpy location
   - Tenaska location (Gage or Otoe County)
   - Tenaska size
   - capacity factor
2. **Joint.** Random combinations of all those choices, plus Dirichlet(1) component weights and ±0.10 perturbations of the coded F and O. The output reports rank frequencies, pairwise orderings, R intervals and flag frequencies.

## Data licensing

- **IM3 Atlas.** Released under ODbL 1.0, which requires attribution and share-alike. A location-only extract is committed.
- **FracTracker data and the compilation that includes it.** These are not committed. `fetch_data.py` downloads the public compilation, and `data/facilities/README.md` explains how to obtain the FracTracker table.
- **U.S. federal data.** Public domain.
- **WRI Aqueduct and HydroBASINS.** Downloaded by `fetch_data.py` under their own attribution licences; not committed.

## Screening a new site

Add an entry to `config/sites.json`. The minimum is `id`, `label`, `state`, `county_fips`, `lat`, `lon`, plus either `mwh` or `mw` and `capacity_factor`.

Optional fields are `direct_water_L` (otherwise the default WUE of 0.36 L/kWh from LBNL 2024 is used), `F` (`intermediation`, `disclosure_deficit`), `O` (`contract`, `counterparty`, `completion`) and `sponsor`. The coding rules are in the `_doc_F` and `_doc_O` fields of `sites.json`; record the evidence for each field and its source.

## Tuning

Every modelling choice is a field in `config/model.json`:
- hazard list
- β and λ
- default WUE
- grid unit, hydropower, saline handling and cooling source
- tariff rubric
- health estimate (low or high)
- component weights and p
- flag thresholds
- Dirichlet settings
- portfolio shares

Pass an alternative file with `--model my_model.json` and/or `--sites my_sites.json`.

Setting `grid.cooling_source: "tower"` and `exclude_saline: false` reproduces the rebuttal's ω_grid to within 1–3% and S_gen to within 0.02–0.03 (see `output/reconstruction.md`). That suggests the original analysis assumed tower cooling for every thermal plant.

## Assumptions to check before publication

All of these are marked ASSUMPTION in `adrai/factors.py`.
- **BA → AVERT region map.** Compiled by the authors; verify it against the current AVERT region definitions.
- **Simple-cycle turbines and engines.** Treated as using no cooling water.
- **Oil and other fossil steam units.** These use the natural-gas steam factors.
- **F and O.** Coded by the authors from each site's public documents under the fixed rules in `sites.json`, with evidence and sources recorded per field. Asset adaptability is omitted from O for lack of a public measure.
