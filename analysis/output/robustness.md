# Robustness of the worked example

Base ranks: {'tenaska': 1, 'kearney': 2, 'maricopa': 3, 'sarpy': 4, 'loudoun': 5}

## One-at-a-time

| Choice | Option | sarpy | tenaska | kearney | loudoun | maricopa | order |
|---|---|---|---|---|---|---|---|
| (default) | | 0.521 | 0.778 | 0.629 | 0.414 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| reference set | all non-cancelled statuses | 0.489 | 0.757 | 0.602 | 0.399 | 0.495 | tenaska > kearney > maricopa > sarpy > loudoun |
| reference set | county centroids only | 0.521 | 0.777 | 0.629 | 0.414 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| reference set | older 2,245-row export | 0.507 | 0.774 | 0.614 | 0.405 | 0.493 | tenaska > kearney > sarpy > maricopa > loudoun |
| grid unit | balancing authority | 0.500 | 0.757 | 0.612 | 0.392 | 0.560 | tenaska > kearney > maricopa > sarpy > loudoun |
| cooling data | all-tower assumption | 0.517 | 0.763 | 0.626 | 0.431 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| hydropower | included | 0.516 | 0.757 | 0.625 | 0.409 | 0.539 | tenaska > kearney > maricopa > sarpy > loudoun |
| hazard set | 17 hazards (+avalanche, coastal flood, tsunami, volcano) | 0.504 | 0.767 | 0.614 | 0.408 | 0.547 | tenaska > kearney > maricopa > sarpy > loudoun |
| health estimate | EPA BPK high | 0.521 | 0.778 | 0.629 | 0.415 | 0.541 | tenaska > kearney > maricopa > sarpy > loudoun |
| default WUE | 0.48 L/kWh | 0.520 | 0.778 | 0.628 | 0.412 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| lambda (W,E) | (.75,.25) | 0.502 | 0.769 | 0.616 | 0.399 | 0.559 | tenaska > kearney > maricopa > sarpy > loudoun |
| lambda (W,E) | (.25,.75) | 0.545 | 0.787 | 0.646 | 0.431 | 0.526 | tenaska > kearney > sarpy > maricopa > loudoun |
| unverified tariff score | 0.75 | 0.500 | 0.760 | 0.613 | 0.414 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| power-mean p | 1 | 0.489 | 0.771 | 0.623 | 0.401 | 0.510 | tenaska > kearney > maricopa > sarpy > loudoun |
| power-mean p | 4 | 0.569 | 0.790 | 0.641 | 0.438 | 0.615 | tenaska > kearney > maricopa > sarpy > loudoun |
| Sarpy location | north Sarpy (basin 742951) | 0.521 | 0.778 | 0.629 | 0.414 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| Tenaska location | Otoe Co. internal point | 0.521 | 0.738 | 0.629 | 0.414 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| Tenaska size | 3,000 MW | 0.521 | 0.779 | 0.629 | 0.414 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |
| capacity factor (proposed) | 0.8 | 0.521 | 0.778 | 0.633 | 0.414 | 0.542 | tenaska > kearney > maricopa > sarpy > loudoun |

## Joint (2000 draws, 1774 distinct data configurations; Dirichlet weights; F,O ±0.10)

| Site | P(rank 1) | P(2) | P(3) | P(4) | P(5) | R 5th | median | 95th | flagged |
|---|---|---|---|---|---|---|---|---|---|
| sarpy | 0.00 | 0.01 | 0.37 | 0.49 | 0.13 | 0.347 | 0.485 | 0.605 | 0.00 |
| tenaska | 0.89 | 0.11 | 0.00 | 0.00 | 0.00 | 0.600 | 0.733 | 0.842 | 0.00 |
| kearney | 0.00 | 0.70 | 0.28 | 0.02 | 0.00 | 0.486 | 0.603 | 0.678 | 1.00 |
| loudoun | 0.00 | 0.00 | 0.01 | 0.15 | 0.83 | 0.322 | 0.398 | 0.486 | 0.00 |
| maricopa | 0.11 | 0.18 | 0.33 | 0.34 | 0.03 | 0.414 | 0.516 | 0.734 | 1.00 |

### Pairwise P(row ranked above column)

| | sarpy | tenaska | kearney | loudoun | maricopa |
|---|---|---|---|---|---|
| sarpy | — | 0.00 | 0.02 | 0.87 | 0.38 |
| tenaska | 1.00 | — | 1.00 | 1.00 | 0.89 |
| kearney | 0.98 | 0.00 | — | 0.98 | 0.71 |
| loudoun | 0.13 | 0.00 | 0.01 | — | 0.04 |
| maricopa | 0.62 | 0.11 | 0.29 | 0.96 | — |
