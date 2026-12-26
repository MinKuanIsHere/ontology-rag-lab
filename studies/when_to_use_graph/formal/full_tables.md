# Tables of the full study

Built from `answers.jsonl` and `doubtful.jsonl` by `full_report.py tables`, without a model call.

## Decision

The accuracy difference is that of the graph method that did best against A+. Cost ratio: its median tokens per question divided by those of A+, without building the index.

| Question type | Recommendation | Accuracy difference [95% interval] | Cost ratio |
|---|---|---|---|
| 1 direct lookup | **Use vector retrieval** | B-local minus A+: +0.000 [+0.000, +0.000] | 0.20 |
| 2 hidden link | **Use vector retrieval** | B-local minus A+: +0.050 [-0.075, +0.200] | 0.20 |
| 3 list across articles | **Not enough evidence (vector retrieval for now, uncertain)** | B-global minus A+: +0.175 [+0.000, +0.350] | 10.71 |
| 4 date or outlet limit | **Use vector retrieval** | C minus A+: -0.275 [-0.425, -0.125] | 0.24 |

## Accuracy and cost per question

| Type | Method | Correct | Accuracy [95% Wilson] | Mean precision | Mean recall | Tokens (median) | Seconds (median) |
|---|---|---|---|---|---|---|---|
| 1 direct lookup | A+ | 40/40 | 1.000 [0.912, 1.000] |  |  | 15,134 | 2.3 |
| 1 direct lookup | B-local | 40/40 | 1.000 [0.912, 1.000] |  |  | 3,000 | 1.5 |
| 1 direct lookup | C | 37/40 | 0.925 [0.801, 0.974] |  |  | 3,587 | 6.2 |
| 2 hidden link | A+ | 6/40 | 0.150 [0.071, 0.291] |  |  | 15,952 | 2.6 |
| 2 hidden link | B-local | 8/40 | 0.200 [0.105, 0.348] |  |  | 3,112 | 1.8 |
| 2 hidden link | C | 0/40 | 0.000 [0.000, 0.088] |  |  | 3,722 | 8.4 |
| 3 list across articles | A+ | 5/40 | 0.125 [0.055, 0.261] | 0.950 | 0.405 | 15,384 | 3.4 |
| 3 list across articles | B-local | 4/40 | 0.100 [0.040, 0.231] | 0.787 | 0.354 | 3,350 | 2.8 |
| 3 list across articles | C | 2/40 | 0.050 [0.014, 0.165] | 0.428 | 0.172 | 3,878 | 8.7 |
| 3 list across articles | B-global | 12/40 | 0.300 [0.181, 0.454] | 0.910 | 0.621 | 164,838 | 11.3 |
| 3 list across articles | A-wide | 29/40 | 0.725 [0.572, 0.839] | 0.953 | 0.911 | 156,762 | 14.4 |
| 4 date or outlet limit | A+ | 36/40 | 0.900 [0.769, 0.960] |  |  | 15,310 | 2.4 |
| 4 date or outlet limit | A+filter | 39/40 | 0.975 [0.871, 0.996] |  |  | 15,606 | 3.7 |
| 4 date or outlet limit | B-local | 23/40 | 0.575 [0.422, 0.715] |  |  | 3,120 | 2.3 |
| 4 date or outlet limit | C | 25/40 | 0.625 [0.470, 0.758] |  |  | 3,738 | 8.0 |

## Tests

Exact McNemar test on paired questions, Holm correction within each type. Interval: percentile bootstrap, 10,000 resamples. Clear gain: at least 0.20 more accurate and corrected p below 0.05.

### Type 1 direct lookup

| Comparison | Questions | Correct | Only the first / only the second correct | Difference | 95% interval | p | p (Holm) | Clear gain |
|---|---|---|---|---|---|---|---|---|
| B-local minus A+ | 40 | 40 / 40 | 0 / 0 | +0.000 | [+0.000, +0.000] | 1.000 | 1.000 | no |
| C minus A+ | 40 | 37 / 40 | 0 / 3 | -0.075 | [-0.175, +0.000] | 0.250 | 0.500 | no |

### Type 2 hidden link

| Comparison | Questions | Correct | Only the first / only the second correct | Difference | 95% interval | p | p (Holm) | Clear gain |
|---|---|---|---|---|---|---|---|---|
| B-local minus A+ | 40 | 8 / 6 | 5 / 3 | +0.050 | [-0.075, +0.200] | 0.727 | 0.727 | no |
| C minus A+ | 40 | 0 / 6 | 0 / 6 | -0.150 | [-0.275, -0.050] | 0.031 | 0.062 | no |

### Type 3 list across articles

| Comparison | Questions | Correct | Only the first / only the second correct | Difference | 95% interval | p | p (Holm) | Clear gain |
|---|---|---|---|---|---|---|---|---|
| B-global minus A+ | 40 | 12 / 5 | 11 / 4 | +0.175 | [+0.000, +0.350] | 0.118 | 0.355 | no |
| B-global minus A-wide | 40 | 12 / 29 | 2 / 19 | -0.425 | [-0.600, -0.250] | < 0.001 | < 0.001 | no |
| B-local minus A+ | 40 | 4 / 5 | 4 / 5 | -0.025 | [-0.175, +0.125] | 1.000 | 1.000 | no |
| C minus A+ | 40 | 2 / 5 | 2 / 5 | -0.075 | [-0.200, +0.050] | 0.453 | 0.906 | no |

Corrected apart; these can only take a recommendation away:

| Comparison | Questions | Correct | Only the first / only the second correct | Difference | 95% interval | p | p (Holm) | Clear gain |
|---|---|---|---|---|---|---|---|---|
| B-local minus A-wide | 40 | 4 / 29 | 0 / 25 | -0.625 | [-0.775, -0.475] | < 0.001 | < 0.001 | no |
| C minus A-wide | 40 | 2 / 29 | 0 / 27 | -0.675 | [-0.825, -0.525] | < 0.001 | < 0.001 | no |

A-wide minus A+, for reading only: +0.600 [+0.450, +0.750].

### Type 4 date or outlet limit

| Comparison | Questions | Correct | Only the first / only the second correct | Difference | 95% interval | p | p (Holm) | Clear gain |
|---|---|---|---|---|---|---|---|---|
| B-local minus A+ | 40 | 23 / 36 | 1 / 14 | -0.325 | [-0.475, -0.175] | < 0.001 | 0.002 | no |
| C minus A+ | 40 | 25 / 36 | 1 / 12 | -0.275 | [-0.425, -0.125] | 0.003 | 0.003 | no |

## Type 2: what reached the context

Correct answers / questions in each case.

| Method | Clue reached | Answer sentence reached | both | clue only | answer only | neither |
|---|---|---|---|---|---|---|
| A+ | 39 | 6 | 6 / 6 | 0 / 33 | 0 / 0 | 0 / 1 |
| B-local | 34 | 1 | 1 / 1 | 6 / 33 | 0 / 0 | 1 / 6 |
| C | 28 | 0 | 0 / 0 | 0 / 28 | 0 / 0 | 0 / 12 |

## Evidence sentences that reached the context

Mean share per question. Not defined for B-global, which reads summaries. A-wide is checked by chunk, the others by sentence.

| Method | 1 direct lookup | 2 hidden link | 3 list across articles | 4 date or outlet limit |
|---|---|---|---|---|
| A+ | 1.000 | 0.562 | 0.305 | 0.825 |
| A+filter |  |  |  | 1.000 |
| B-local | 0.975 | 0.438 | 0.108 | 0.400 |
| C | 0.875 | 0.350 | 0.091 | 0.525 |
| A-wide |  |  | 0.903 |  |

## Token parity of B-global and A-wide

| Question | B-global table tokens | A-wide table tokens | Difference | Batches | Chunks read by A-wide | Empty map answers |
|---|---|---|---|---|---|---|
| a641e41 | 122,544 | 122,008 | -0.437% | 11 / 11 | 242 | 0 / 0 |
| a2895df | 122,544 | 122,416 | -0.104% | 11 / 11 | 246 | 0 / 0 |
| a49a643 | 122,544 | 122,429 | -0.094% | 11 / 11 | 242 | 0 / 0 |
| ad37f58 | 122,544 | 122,348 | -0.160% | 11 / 11 | 244 | 0 / 0 |
| a6548f0 | 122,544 | 122,445 | -0.081% | 11 / 11 | 245 | 0 / 0 |
| ae5f43c | 122,544 | 122,347 | -0.161% | 11 / 11 | 241 | 0 / 0 |
| a3711fa | 122,544 | 122,419 | -0.102% | 11 / 11 | 245 | 0 / 0 |
| a3fd5cf | 122,544 | 122,089 | -0.371% | 11 / 11 | 240 | 0 / 0 |
| aa73abb | 122,544 | 122,489 | -0.045% | 11 / 11 | 245 | 0 / 0 |
| a605253 | 122,544 | 122,221 | -0.264% | 11 / 11 | 249 | 0 / 0 |
| ae8d935 | 122,544 | 122,059 | -0.396% | 11 / 11 | 246 | 0 / 0 |
| a7ce8a2 | 122,544 | 122,272 | -0.222% | 11 / 11 | 239 | 0 / 0 |
| a026b43 | 122,544 | 122,148 | -0.323% | 11 / 11 | 240 | 0 / 0 |
| a552bd0 | 122,544 | 122,267 | -0.226% | 11 / 11 | 245 | 0 / 0 |
| a00fc12 | 122,544 | 122,175 | -0.301% | 11 / 11 | 241 | 0 / 0 |
| a8f8b30 | 122,544 | 122,047 | -0.406% | 11 / 11 | 242 | 0 / 0 |
| a082af4 | 122,544 | 122,322 | -0.181% | 11 / 11 | 243 | 0 / 0 |
| a6c5cd9 | 122,544 | 122,517 | -0.022% | 11 / 11 | 242 | 0 / 0 |
| aa72b31 | 122,544 | 122,461 | -0.068% | 11 / 11 | 245 | 0 / 0 |
| ad9d9db | 122,544 | 122,057 | -0.397% | 11 / 11 | 239 | 0 / 0 |
| a7d2655 | 122,544 | 122,272 | -0.222% | 11 / 11 | 239 | 0 / 0 |
| aef2195 | 122,544 | 122,444 | -0.082% | 11 / 11 | 241 | 0 / 0 |
| a822a54 | 122,544 | 122,511 | -0.027% | 11 / 11 | 249 | 0 / 0 |
| a6561ba | 122,544 | 122,448 | -0.078% | 11 / 11 | 243 | 0 / 0 |
| ab99253 | 122,544 | 122,060 | -0.395% | 11 / 11 | 250 | 0 / 0 |
| a13f3a7 | 122,544 | 122,111 | -0.353% | 11 / 11 | 240 | 0 / 0 |
| a7674bd | 122,544 | 122,500 | -0.036% | 11 / 11 | 242 | 0 / 0 |
| a10dc42 | 122,544 | 122,066 | -0.390% | 11 / 11 | 248 | 0 / 0 |
| a4ffc2d | 122,544 | 122,425 | -0.097% | 11 / 11 | 241 | 0 / 0 |
| a87dbf5 | 122,544 | 122,195 | -0.285% | 11 / 11 | 245 | 0 / 0 |
| ac50f0d | 122,544 | 122,272 | -0.222% | 11 / 11 | 245 | 0 / 0 |
| af15a70 | 122,544 | 122,264 | -0.228% | 11 / 11 | 240 | 0 / 0 |
| a2f534d | 122,544 | 122,243 | -0.246% | 11 / 11 | 246 | 0 / 0 |
| a975325 | 122,544 | 122,507 | -0.030% | 11 / 11 | 242 | 0 / 0 |
| a65bcf7 | 122,544 | 122,176 | -0.300% | 11 / 11 | 244 | 0 / 0 |
| a237c41 | 122,544 | 122,036 | -0.415% | 11 / 11 | 247 | 0 / 0 |
| a545bac | 122,544 | 122,129 | -0.339% | 11 / 11 | 243 | 0 / 0 |
| a1b57d9 | 122,544 | 122,095 | -0.366% | 11 / 11 | 247 | 0 / 0 |
| adc5832 | 122,544 | 122,202 | -0.279% | 11 / 11 | 239 | 0 / 0 |
| a006b7b | 122,544 | 122,351 | -0.157% | 11 / 11 | 243 | 0 / 0 |

## Coverage

| Method | Answers | Without an answer line (count as wrong) | Empty or unreadable map answers |
|---|---|---|---|
| A+ | 160 | 0 |  |
| A+filter | 40 | 0 |  |
| B-local | 160 | 0 |  |
| C | 160 | 1 |  |
| B-global | 40 | 0 | 0 of 440 |
| A-wide | 40 | 0 | 0 of 440 |

The model read the filter as expected on 40 of 40 questions; on 40 the filter left the same articles as the expected one.

## Doubtful scores

No score was changed.

| Question | Method | Score | Answer line | Reason |
|---|---|---|---|---|
| a7d2655 | A-wide | 0 | Najwa Allen; Conor Gallagher; Alvas Powell; Sam Cane; Cheslin Kolbe; Draymond Green; Reece James; Tomas Aviles | Borderline, not a clear mistake. All five gold players are named. The two wrong items, Sam Cane and Cheslin Kolbe, were shown cards and had to leave the pitch during a match (d074); a generous reader could call that a suspension. If one of them counted as right, the list would pass. |

With all of them scored the other way: no decision changes.

## Every question

1 = correct, 0 = wrong.

| Question | Type | A+ | A+filter | B-local | C | B-global | A-wide |
|---|---|---|---|---|---|---|---|
| d15770f | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| dcbec4c | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| dda5a79 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| de005b9 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d8866bc | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| db601c9 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| de7a6fe | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d861d8c | 1 direct lookup | 1 |  | 1 | 0 |  |  |
| dcf6c90 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d3b5690 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| da9ba60 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d8538df | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| dc30785 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| ddd320c | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d659ff6 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d1d57c7 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d775afd | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d8c82b4 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| da5b2e7 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d97bf3d | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d92d27a | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d6e94d6 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| dfe1b15 | 1 direct lookup | 1 |  | 1 | 0 |  |  |
| d90f070 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d403470 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d3c3108 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d99e5f7 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| ddc5359 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| da08974 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d2b5d93 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d52d760 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d118004 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| daeb06a | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d1d32b4 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d50d044 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d61e612 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| d8b9d74 | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| da49820 | 1 direct lookup | 1 |  | 1 | 0 |  |  |
| de2425c | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| dc3993f | 1 direct lookup | 1 |  | 1 | 1 |  |  |
| h54fc40 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h17d56e | 2 hidden link | 0 |  | 1 | 0 |  |  |
| h1d9f1a | 2 hidden link | 1 |  | 1 | 0 |  |  |
| hb81b5e | 2 hidden link | 0 |  | 1 | 0 |  |  |
| h7b34b9 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| ha3ff67 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hccda45 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h8e7160 | 2 hidden link | 1 |  | 1 | 0 |  |  |
| h444980 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hd5b748 | 2 hidden link | 0 |  | 1 | 0 |  |  |
| h153bd5 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h7df839 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h83dab5 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h287421 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hf1edb7 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hda377f | 2 hidden link | 0 |  | 1 | 0 |  |  |
| hed85d3 | 2 hidden link | 1 |  | 0 | 0 |  |  |
| h0e1431 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h2085a1 | 2 hidden link | 1 |  | 1 | 0 |  |  |
| h8b1f6a | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hbcb1fd | 2 hidden link | 0 |  | 0 | 0 |  |  |
| ha46bf8 | 2 hidden link | 1 |  | 0 | 0 |  |  |
| h3364c7 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h6c483a | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h1d5d65 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h7202cf | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hb33bc8 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hd63c7d | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h9a4fc1 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h00359f | 2 hidden link | 0 |  | 0 | 0 |  |  |
| he0f94c | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h562183 | 2 hidden link | 1 |  | 0 | 0 |  |  |
| h8718fa | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hb2eabd | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h529188 | 2 hidden link | 0 |  | 1 | 0 |  |  |
| h0a154d | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hcf306a | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hb8a457 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| hfc1da2 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| h344cb6 | 2 hidden link | 0 |  | 0 | 0 |  |  |
| a641e41 | 3 list across articles | 0 |  | 0 | 0 | 1 | 1 |
| a2895df | 3 list across articles | 1 |  | 0 | 0 | 1 | 1 |
| a49a643 | 3 list across articles | 0 |  | 0 | 1 | 1 | 1 |
| ad37f58 | 3 list across articles | 1 |  | 0 | 0 | 0 | 1 |
| a6548f0 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| ae5f43c | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a3711fa | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a3fd5cf | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| aa73abb | 3 list across articles | 0 |  | 1 | 0 | 0 | 1 |
| a605253 | 3 list across articles | 0 |  | 0 | 0 | 1 | 0 |
| ae8d935 | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| a7ce8a2 | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| a026b43 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a552bd0 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a00fc12 | 3 list across articles | 1 |  | 0 | 0 | 0 | 1 |
| a8f8b30 | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| a082af4 | 3 list across articles | 0 |  | 1 | 1 | 1 | 1 |
| a6c5cd9 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| aa72b31 | 3 list across articles | 0 |  | 0 | 0 | 1 | 1 |
| ad9d9db | 3 list across articles | 1 |  | 0 | 0 | 0 | 1 |
| a7d2655 | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| aef2195 | 3 list across articles | 0 |  | 0 | 0 | 1 | 1 |
| a822a54 | 3 list across articles | 0 |  | 1 | 0 | 1 | 1 |
| a6561ba | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| ab99253 | 3 list across articles | 0 |  | 0 | 0 | 1 | 1 |
| a13f3a7 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a7674bd | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a10dc42 | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| a4ffc2d | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a87dbf5 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| ac50f0d | 3 list across articles | 0 |  | 0 | 0 | 1 | 0 |
| af15a70 | 3 list across articles | 0 |  | 0 | 0 | 1 | 1 |
| a2f534d | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a975325 | 3 list across articles | 0 |  | 1 | 0 | 0 | 1 |
| a65bcf7 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a237c41 | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| a545bac | 3 list across articles | 1 |  | 0 | 0 | 0 | 1 |
| a1b57d9 | 3 list across articles | 0 |  | 0 | 0 | 0 | 0 |
| adc5832 | 3 list across articles | 0 |  | 0 | 0 | 0 | 1 |
| a006b7b | 3 list across articles | 0 |  | 0 | 0 | 1 | 1 |
| c73ab7d | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| cc7d433 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c56ccd0 | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| c9e0789 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c89a5d4 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c61f57c | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| ca252f0 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c804501 | 4 date or outlet limit | 1 | 1 | 1 | 0 |  |  |
| c60d6f0 | 4 date or outlet limit | 1 | 1 | 1 | 0 |  |  |
| c7e1766 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c8a9595 | 4 date or outlet limit | 1 | 1 | 1 | 0 |  |  |
| ca7f71e | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| cf8a2fd | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c2ba67c | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| ce2c951 | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| c3c116a | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| cbfa4c2 | 4 date or outlet limit | 1 | 1 | 0 | 1 |  |  |
| c5612b2 | 4 date or outlet limit | 1 | 0 | 1 | 1 |  |  |
| c197fe1 | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| c2022d2 | 4 date or outlet limit | 0 | 1 | 0 | 0 |  |  |
| c9d1d44 | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| c729330 | 4 date or outlet limit | 1 | 1 | 1 | 0 |  |  |
| cdc8c9a | 4 date or outlet limit | 1 | 1 | 0 | 0 |  |  |
| c761cc4 | 4 date or outlet limit | 1 | 1 | 0 | 1 |  |  |
| c5243f2 | 4 date or outlet limit | 1 | 1 | 0 | 1 |  |  |
| cac3228 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| cacddc2 | 4 date or outlet limit | 1 | 1 | 0 | 1 |  |  |
| cbea931 | 4 date or outlet limit | 1 | 1 | 0 | 1 |  |  |
| c02eba2 | 4 date or outlet limit | 0 | 1 | 1 | 1 |  |  |
| c474668 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c574333 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| ca00fae | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| cbac6e2 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c88ad32 | 4 date or outlet limit | 1 | 1 | 0 | 1 |  |  |
| c7789c0 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| c756984 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| cbe594d | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| ca93028 | 4 date or outlet limit | 1 | 1 | 1 | 1 |  |  |
| cca86e1 | 4 date or outlet limit | 0 | 1 | 0 | 0 |  |  |
| ca91ea3 | 4 date or outlet limit | 0 | 1 | 0 | 0 |  |  |
