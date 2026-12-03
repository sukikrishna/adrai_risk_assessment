# Reconstruction of the rebuttal numbers

Reference set: 1386 facilities (facility sheet, de-duplicated on name+county+state, positive energy estimate, county resolved).

## Grid water variables under alternative methods

| Method | Sarpy ω (L/MWh) | Sarpy S_gen | Loudoun ω | Loudoun S_gen | Maricopa ω | Maricopa S_gen |
|---|---|---|---|---|---|---|
| **Rebuttal (reported)** | 1,241 | .308 | 1,648 | .349 | 1,133 | .898 |
| rebuttal_method (subregion, all-tower, no hydro) | 1,231 | 0.324 | 1,702 | 0.316 | 1,170 | 0.882 |
| default (subregion, EIA-860 cooling, freshwater only, no hydro) | 887 | 0.339 | 969 | 0.351 | 1,120 | 0.895 |
| subregion, EIA-860 cooling, incl. saline, no hydro | 887 | 0.339 | 1,067 | 0.328 | 1,120 | 0.895 |
| subregion, EIA-860 cooling, freshwater, with hydro | 1,591 | 0.237 | 1,293 | 0.356 | 1,574 | 0.677 |
| balancing authority, EIA-860 cooling, freshwater, no hydro | 965 | 0.256 | 1,132 | 0.254 | 1,639 | 1.000 |

## Component scores: rebuttal vs recomputed

| Site | S_basin (reb → new) | G (reb → new) | W (reb → new) | E (reb → new) | C (reb → new) | R (reb → new) |
|---|---|---|---|---|---|---|
| sarpy | 0.055 → 0.084 | 0.820 → 0.689 | 0.125 → 0.234 | 0.433 → 0.710 | 0.647 → 0.693 | 0.524 → 0.521 |
| tenaska | 0.254 → 0.254 | 0.828 → 0.677 | 0.268 → 0.526 | 0.732 → 0.742 | 0.769 → 0.832 | 0.781 → 0.778 |
| kearney | 0.921 → 0.921 | 0.865 → 0.714 | 0.310 → 0.247 | 0.335 → 0.657 | 0.623 → 0.659 | 0.644 → 0.629 |
| loudoun | 0.056 → 0.056 | 0.531 → 0.518 | 0.142 → 0.407 | 0.273 → 0.651 | 0.438 → 0.364 | 0.374 → 0.414 |
| maricopa | 1.000 → 1.000 | 0.538 → 0.414 | 0.660 → 0.979 | 0.298 → 0.775 | 0.554 → 0.450 | 0.487 → 0.542 |

## Sarpy observability gap

- Direct (reported withdrawal): 142 ML
- Electricity-mediated consumption: 1,258,239 MWh × 887 L/MWh = 1,116 ML (ratio 7.9×)
- Health damages: 1,258,239 MWh × EPA BPK Central (4.63 ¢/kWh, low) = $58.3M/yr
- Average load: 144 MW
