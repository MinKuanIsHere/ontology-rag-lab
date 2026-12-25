## Outcomes per question

1 = correct, 0 = wrong; three values are three generation runs. P / R = list precision / recall (type 3).

| Question | Type | A+ | A+filter | B-local | C | B-global |
|---|---|---|---|---|---|---|
| p01 | 1 direct lookup | 1/1/1 | n/a | 1/1/1 | 1 | 1 |
| p02 | 1 direct lookup | 1/1/1 | n/a | 1/1/1 | 0 | not run |
| p03 | 1 direct lookup | 1/1/1 | n/a | 1/1/1 | 1 | not run |
| p04 | 1 direct lookup | 1/1/1 | n/a | 1/1/1 | 1 | not run |
| p05 | 1 direct lookup | 1/1/1 | n/a | 1/1/1 | 1 | not run |
| p06 | 2 hidden link | 1/1/1 | n/a | 1/1/1 | 1 | 1 |
| p07 | 2 hidden link | 1/1/1 | n/a | 1/1/1 | 1 | 0 |
| p08 | 2 hidden link | 1/1/1 | n/a | 1/1/1 | 1 | not run |
| p09 | 2 hidden link | 0/0/0 | n/a | 0/0/0 | 0 | not run |
| p10 | 2 hidden link | 1/1/1 | n/a | 1/1/1 | 1 | not run |
| p11 | 3 aggregation | 0/0/0 (P 0.57/0.57/0.57; R 0.80/0.80/0.80) | n/a | 0/0/0 (P 0.57/0.57/0.57; R 0.80/0.80/0.80) | 1 (P 1.00; R 0.80) | 0 (P 0.50; R 0.60) |
| p12 | 3 aggregation | 0/0/1 (P 1.00/1.00/1.00; R 0.60/0.60/0.80) | n/a | 0/0/0 (P 1.00/1.00/1.00; R 0.60/0.60/0.60) | 0 (P 1.00; R 0.40) | 1 (P 1.00; R 1.00) |
| p13 | 3 aggregation | 1/1/1 (P 1.00/1.00/1.00; R 0.80/0.80/0.80) | n/a | 1/1/1 (P 1.00/1.00/1.00; R 0.80/0.80/0.80) | 1 (P 1.00; R 0.80) | 1 (P 1.00; R 1.00) |
| p14 | 3 aggregation | 0/0/0 (P 1.00/1.00/1.00; R 0.67/0.67/0.67) | n/a | 1/1/1 (P 1.00/1.00/1.00; R 0.83/0.83/0.83) | 0 (P 1.00; R 0.50) | 1 (P 1.00; R 1.00) |
| p15 | 3 aggregation | 0/0/0 (P 1.00/1.00/1.00; R 0.50/0.50/0.50) | n/a | 0/0/0 (P 1.00/1.00/1.00; R 0.25/0.50/0.75) | 0 (P 1.00; R 0.50) | 0 (P 0.00; R 0.00) |
| p16 | 4 date / outlet | 1/1/1 | 1 | 0/0/0 | 1 | 0 |
| p17 | 4 date / outlet | 1/1/1 | 1 | 1/1/1 | 0 | not run |
| p18 | 4 date / outlet | 1/1/1 | 1 | 1/1/1 | 1 | not run |
| p19 | 4 date / outlet | 1/1/1 | 1 | 1/1/1 | 1 | not run |
| p20 | 4 date / outlet | 1/1/1 | 1 | 1/1/1 | 1 | not run |

## Evidence facts that reached the context (verbatim)

| Question | A+ | A+filter | B-local | C | B-global |
|---|---|---|---|---|---|
| p01 | 1/1 | - | 1/1 | 1/1 | 0/1 |
| p02 | 1/1 | - | 1/1 | 0/1 | - |
| p03 | 1/1 | - | 1/1 | 1/1 | - |
| p04 | 1/1 | - | 1/1 | 1/1 | - |
| p05 | 1/1 | - | 1/1 | 1/1 | - |
| p06 | 2/2 | - | 0/2 | 2/2 | 0/2 |
| p07 | 1/2 | - | 1/2 | 1/2 | 0/2 |
| p08 | 1/2 | - | 2/2 | 2/2 | - |
| p09 | 1/2 | - | 0/2 | 0/2 | - |
| p10 | 2/2 | - | 1/2 | 1/2 | - |
| p11 | 2/5 | - | 1/5 | 1/5 | 0/5 |
| p12 | 1/5 | - | 0/5 | 0/5 | 0/5 |
| p13 | 3/5 | - | 2/5 | 2/5 | 0/5 |
| p14 | 3/5 | - | 1/5 | 1/5 | 0/5 |
| p15 | 1/4 | - | 0/4 | 1/4 | 0/4 |
| p16 | 1/1 | 1/1 | 0/1 | 1/1 | 0/1 |
| p17 | 1/1 | 1/1 | 1/1 | 0/1 | - |
| p18 | 1/1 | 1/1 | 0/1 | 1/1 | - |
| p19 | 1/1 | 1/1 | 0/1 | 0/1 | - |
| p20 | 1/1 | 1/1 | 1/1 | 1/1 | - |

Straight double quotes and apostrophes count as the same character. Changed against the exact comparison: p06 C [0, 1] -> [1, 1].

## Variation over three generation runs

| Method | Questions with the same score in all runs | Questions with the same answer line | Questions with the same full answer |
|---|---|---|---|
| A+ | 19/20 | 18/20 | 4/20 |
| B-local | 20/20 | 17/20 | 0/20 |

## Measured tokens

| Item | Tokens | Per question (or per answer) |
|---|---|---|
| A+ generation | 210,582 | 3,510 |
| A+ retrieval | 236,462 | 11,823 |
| A+filter generation | 13,812 | 2,762 |
| A+filter retrieval | 39,326 | 7,865 |
| B-global | 1,439,319 | 159,924 |
| B-local generation | 188,969 | 3,149 |
| B-local retrieval | 1,050 | 46 |
| C generation | 73,243 | 3,662 |
| C node embedding | 632,278 | fixed per retrieval run |
| C retrieval | 785 | 39 |
| All calls in the pilot, checks included | 2,875,252 | |

## Measured time per question (seconds, median)

| Method | Retrieval | Generation |
|---|---|---|
| A+ | 1.25 | 1.00 |
| A+filter | 1.94 | 1.28 |
| B-local | 0.51 | 1.02 |
| C | 5.72 | 1.68 |
| B-global (map and reduce together) | - | 11.2 |

## B-global: projected and measured tokens

| Question | Level | Projected | Measured | Ratio | Map calls | Empty map answers |
|---|---|---|---|---|---|---|
| p11 | 1 | 154,782 | 165,711 | 1.07 | 11 | 0 |
| p12 | 1 | 154,782 | 162,164 | 1.05 | 11 | 0 |
| p13 | 1 | 154,782 | 170,653 | 1.10 | 11 | 0 |
| p14 | 1 | 154,782 | 160,855 | 1.04 | 11 | 0 |
| p15 | 1 | 154,782 | 158,564 | 1.02 | 11 | 0 |
| p06 | 1 | 154,782 | 158,578 | 1.02 | 11 | 0 |
| p01 | 1 | 154,782 | 151,413 | 0.98 | 11 | 0 |
| p16 | 1 | 154,782 | 152,485 | 0.99 | 11 | 0 |
| p07 | 1 | 154,782 | 158,896 | 1.03 | 11 | 0 |

## Projection for the full study (160 questions, 3 runs)

Cap 20,000,000, minus the pilot: 17,124,748 left. "Fits" below means within what is left.

| Item | Tokens |
|---|---|
| A+ | 3,576,352 |
| A+filter (type 4 only) | 646,096 |
| B-local | 1,519,056 |
| C, all questions in one retrieval run | 2,396,390 |
| Subtotal without B-global | 8,137,894 |

B-global options, scaled by the measured / projected ratio at level 1 (1.03):

| Community level | Tokens per question | 160 q x 3 runs | Total | 160 q x 1 run | Total | 40 type 3 q x 3 runs | Total | 40 type 3 q x 1 run | Total |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 20,647 | 9.9M | 18.0M over | 3.3M | 11.4M fits | 2.5M | 10.6M fits | 0.8M | 9.0M fits |
| 1 | 159,924 | 76.8M | 84.9M over | 25.6M | 33.7M over | 19.2M | 27.3M over | 6.4M | 14.5M fits |
| 2 | 615,504 | 295.4M | 303.6M over | 98.5M | 106.6M over | 73.9M | 82.0M over | 24.6M | 32.8M over |
| 3 | 1,027,551 | 493.2M | 501.4M over | 164.4M | 172.5M over | 123.3M | 131.4M over | 41.1M | 49.2M over |
| 4 | 1,087,056 | 521.8M | 529.9M over | 173.9M | 182.1M over | 130.4M | 138.6M over | 43.5M | 51.6M over |
| 5 | 1,091,800 | 524.1M | 532.2M over | 174.7M | 182.8M over | 131.0M | 139.2M over | 43.7M | 51.8M over |
