# Robustness of the worked example

Base ranks: {'tenaska': 1, 'kearney': 2, 'mesa': 3, 'henrico': 4, 'sarpy': 5}

## One-at-a-time

| Choice | Option | sarpy | tenaska | kearney | henrico | mesa | order |
|---|---|---|---|---|---|---|---|
| (default) | | 0.460 | 0.651 | 0.581 | 0.473 | 0.551 | tenaska > kearney > mesa > henrico > sarpy |
| reference set | all non-cancelled statuses | 0.427 | 0.627 | 0.554 | 0.444 | 0.493 | tenaska > kearney > mesa > henrico > sarpy |
| reference set | county centroids only | 0.459 | 0.650 | 0.580 | 0.473 | 0.551 | tenaska > kearney > mesa > henrico > sarpy |
| reference set | older 2,245-row export | 0.444 | 0.645 | 0.566 | 0.458 | 0.485 | tenaska > kearney > mesa > henrico > sarpy |
| grid unit | balancing authority | 0.435 | 0.625 | 0.562 | 0.448 | 0.552 | tenaska > kearney > mesa > henrico > sarpy |
| cooling data | all-tower assumption | 0.455 | 0.633 | 0.578 | 0.495 | 0.550 | tenaska > kearney > mesa > henrico > sarpy |
| hydropower | included | 0.453 | 0.626 | 0.576 | 0.469 | 0.547 | tenaska > kearney > mesa > henrico > sarpy |
| hazard set | 17 hazards (+avalanche, coastal flood, tsunami, volcano) | 0.440 | 0.638 | 0.564 | 0.474 | 0.555 | tenaska > kearney > mesa > henrico > sarpy |
| health estimate | EPA BPK high | 0.459 | 0.651 | 0.581 | 0.473 | 0.546 | tenaska > kearney > mesa > henrico > sarpy |
| default WUE | 0.48 L/kWh | 0.458 | 0.652 | 0.580 | 0.470 | 0.551 | tenaska > kearney > mesa > henrico > sarpy |
| lambda (W,E) | (.75,.25) | 0.438 | 0.640 | 0.567 | 0.455 | 0.554 | tenaska > kearney > mesa > henrico > sarpy |
| lambda (W,E) | (.25,.75) | 0.486 | 0.661 | 0.599 | 0.493 | 0.548 | tenaska > kearney > mesa > henrico > sarpy |
| Nebraska cost-allocation score | 1.0 (terms not verified) | 0.502 | 0.688 | 0.613 | 0.473 | 0.551 | tenaska > kearney > mesa > sarpy > henrico |
| Mesa energy | Meta FY2024 reported (commissioning year) | 0.460 | 0.651 | 0.581 | 0.473 | 0.450 | tenaska > kearney > henrico > sarpy > mesa |
| power-mean p | 1 | 0.395 | 0.645 | 0.572 | 0.407 | 0.449 | tenaska > kearney > mesa > henrico > sarpy |
| power-mean p | 4 | 0.518 | 0.660 | 0.598 | 0.529 | 0.670 | mesa > tenaska > kearney > henrico > sarpy |
| Sarpy location | north Sarpy (basin 742951) | 0.459 | 0.651 | 0.581 | 0.473 | 0.551 | tenaska > kearney > mesa > henrico > sarpy |
| Tenaska location | Otoe Co. internal point | 0.460 | 0.609 | 0.581 | 0.473 | 0.551 | tenaska > kearney > mesa > henrico > sarpy |
| Tenaska size | 3,000 MW | 0.460 | 0.652 | 0.581 | 0.473 | 0.551 | tenaska > kearney > mesa > henrico > sarpy |
| capacity factor (proposed) | 0.8 | 0.460 | 0.651 | 0.584 | 0.473 | 0.551 | tenaska > kearney > mesa > henrico > sarpy |

## Joint (2000 draws, 1881 distinct data configurations; Dirichlet weights; F,O ±0.10)

| Site | P(rank 1) | P(2) | P(3) | P(4) | P(5) | R 5th | median | 95th | flagged |
|---|---|---|---|---|---|---|---|---|---|
| sarpy | 0.00 | 0.01 | 0.34 | 0.25 | 0.40 | 0.263 | 0.448 | 0.599 | 0.00 |
| tenaska | 0.66 | 0.28 | 0.06 | 0.00 | 0.00 | 0.512 | 0.626 | 0.729 | 0.00 |
| kearney | 0.16 | 0.56 | 0.18 | 0.10 | 0.01 | 0.468 | 0.575 | 0.661 | 1.00 |
| henrico | 0.01 | 0.06 | 0.19 | 0.48 | 0.27 | 0.286 | 0.457 | 0.573 | 1.00 |
| mesa | 0.18 | 0.10 | 0.23 | 0.17 | 0.32 | 0.282 | 0.471 | 0.719 | 1.00 |

### Pairwise P(row ranked above column)

| | sarpy | tenaska | kearney | henrico | mesa |
|---|---|---|---|---|---|
| sarpy | — | 0.00 | 0.02 | 0.49 | 0.44 |
| tenaska | 1.00 | — | 0.81 | 0.96 | 0.81 |
| kearney | 0.98 | 0.19 | — | 0.88 | 0.72 |
| henrico | 0.51 | 0.04 | 0.12 | — | 0.38 |
| mesa | 0.56 | 0.19 | 0.28 | 0.62 | — |
