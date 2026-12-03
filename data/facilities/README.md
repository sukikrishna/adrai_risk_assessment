# Facility data (reference set Ω)

Only openly licensed data is committed to this folder. The other files are git-ignored. Each section below explains how to obtain a file.

## Committed

### `im3_atlas_locations.csv`

This file holds name, state, county, square footage and coordinates for 1,395 operating data centers from the IM3 Open Source Data Center Atlas. The analysis uses it only to place reference-set facilities at their own coordinates.

- **Source:** Mongird, K., Vernon, C., Burleyson, C., Akdemir, K. Z., & Rice, J. (2026). *IM3 Open Source Data Center Atlas* (v2026.02.09) [Data set]. MSD-LIVE Data Repository. https://doi.org/10.57931/3017294
- **Licence:** Open Database License (ODbL 1.0). Attribution and share-alike apply to this file and any database derived from it.

## Not committed (download yourself)

### `dc_database_complete_list_2026-06-01.csv` (required)

This is the "Complete List" tab of the public Google Sheet *US Data Center database & emissions estimates*, last updated 1 June 2026, with 2,839 records. It combines three sources:
- the FracTracker Alliance Open U.S. Data Centers Tracker
- the IM3 Atlas
- Oil & Gas Watch behind-the-meter projects

It also adds energy, emissions and health estimates. Because it contains FracTracker data, we don't redistribute it.

**Download:** `python3 -I analysis/scripts/fetch_data.py` fetches it automatically. To fetch it manually, run:

```
curl -L -o data/facilities/dc_database_complete_list_2026-06-01.csv \
  "https://docs.google.com/spreadsheets/d/1f2JJpbVo4dgUpgr-aLd-2JQ74b8yAWb6wQAcKk8MjL8/gviz/tq?tqx=out:csv&sheet=Complete%20List"
```

The sheet is a live document. The script checks the sheet's "Last Updated" date and warns if it is no longer 6/1/2026, because a newer version can change Ω and every score. The paper's numbers were produced from the 6/1/2026 version.

### `fractracker_data_centers.csv` (optional)

This is the FracTracker Alliance *Open U.S. Data Centers Tracker* table, used only for facility coordinates.

- **Source:** https://www.fractracker.org/data-centers/
- **Terms:** non-commercial use with credit to FracTracker. FracTracker retains rights to the compilation. Request or download the data from FracTracker and save it here with columns `facility_name, state, lat, long`.
- **Without it:** about 460 more reference-set facilities fall back to their county's internal point. The robustness analysis shows this leaves every site score unchanged to three decimals ("county centroids only" variant).
