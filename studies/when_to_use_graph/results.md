# Pilot results: is the full study feasible?

**Read `questions.md` first** if you want to judge the questions before seeing outcomes.
All generated tables are in `tables.md`; the run record is in `LOG.md`.

This pilot checks the process and the cost. With 5 questions per type it **does not show which method
is better**, and no such conclusion is drawn here.

## Answer

The pipeline works, but the full study should not start with this question design and budget as they are.

| Check | Result |
|---|---|
| Old indexes open | Yes: Qdrant 813 points, GraphRAG output, C graph. No rebuild. |
| Models still served | Yes: all 8 gateway aliases tested answered. |
| Old retrieval reproduced (3 questions) | Top 10 identical for A+, B-local and C. Small order changes elsewhere, listed below. |
| Scoring | Works for types 1, 2 and 4. One type 3 question (p11) exposed a flaw in the list rule. |
| Cost known | Yes. B-global measured 0.98 to 1.10 times its offline projection. |
| Full plan fits the 20M cap | **No**, unless B-global is cut (options below). |
| Questions separate the methods | **Barely, outside type 3.** Most of types 1, 2 and 4 were answered correctly by every method that ran. |

Tokens used: 2,875,252 of 3,000,000. 641 model calls, none failed.

## Coverage

| Method | Answered | Runs | Not run |
|---|---|---|---|
| A+ | 20 / 20 | 3 | |
| B-local | 20 / 20 | 3 | |
| C | 20 / 20 | 1 | |
| A+filter | 5 / 5 (type 4 only) | 1 | |
| B-global, community level 1 | 9 / 20: all of type 3, then p01, p06, p16, p07 | 1 | p02-p05, p08-p10, p17-p20: the 124,748 tokens left are fewer than one question costs (about 160,000) |

The filter was parsed correctly from the question text on 5 of 5 questions.

## What the full study needs to decide

### 1. B-global budget

The pilot counts towards the 20M cap, so 17.1M tokens are left. A+, A+filter, B-local and C need about
8.1M for 160 questions with 3 generation runs each. That leaves about 9.0M for B-global:

| Option | B-global tokens | Total | Fits 17.1M | Cost of the choice |
|---|---|---|---|---|
| As planned: level 1, 160 questions x 3 | 76.8M | 84.9M | No | |
| **Level 1, 40 type 3 questions x 1 (suggested)** | 6.4M | 14.5M | Yes | no majority vote for B-global; no evidence for types 1, 2, 4 |
| Level 1, 18 type 3 questions x 3 | 8.6M | 16.8M | Yes, narrowly | fewer than half of the planned type 3 questions |
| Level 0, 160 questions x 1 | 3.3M | 11.4M | Yes | reads only 32 top-level reports; level 0 was not run, its cost is a projection |
| Level 0, 160 questions x 3 | 9.9M | 18.0M | No | |

The level is part of what is tested: a result for level 1 does not carry over to level 2, which is what
B-local uses for its reports.

### 2. The questions are too easy to tell methods apart

- Type 1: only C missed one (p02). This is the control group, so a high score is expected.
- Type 2: of the methods that ran each question, all missed p09, none missed p06, p08 or p10, and only B-global missed p07.
  The rest of the question often identifies the article without the link. On p07, A+ and C answered
  correctly although the article that names the hidden publisher never reached their context.
- Type 4: A+ without a filter already answered 5 of 5, so these questions cannot show a gain from the filter.
  Three of the five filters also left only 1 to 3 articles, which makes the search trivial.

For the full study, type 2 needs a check that the second article cannot be found from the question alone,
and type 4 needs more look-alike articles inside and outside the constraint. That check must not use the
methods under test, or the selection would favour one of them.

### 3. The list rule for type 3

The 0.8 thresholds were kept. Two points to settle before the full study:

- p11: the gold item is "state attorneys general". A+, B-local and B-global listed New York, California and
  Colorado one by one. These states are plaintiffs in the articles (`d077`), but the rule counts each as a
  wrong item. All 7 of those answers score 0 and would score 1 if the states were read as the gold item.
  **This is a scoring mistake, not a wrong answer.** The recorded scores were not changed.
- With 5 gold names, one may be missing. A+, B-local and C all pass p13 without naming OpenAI.
- p15 asks about article titles. B-global reads summaries that hold no titles, so it cannot answer it by design.

## Scoring review

Every scored answer was read. Apart from p11 above, no score was found to be wrong. One lenient match:
B-local wrote "Paradigm Capital" for Paradigm on p14 and it was accepted by the name rule.

## Evidence in context

- Straight double quotes and apostrophes are counted as the same character, because C's graph stores `"` as `'`.
  Against the exact comparison this changes **one** case: p06 with C, from 1 of 2 facts to 2 of 2.
- The check looks for the exact sentence. B-local and B-global mostly pass on summaries, so a low count does not
  mean the fact was missing: B-local answered p06 correctly, citing graph items, with 0 of 2 sentences found.
  It is 0 for every B-global question. It cannot be used to call a graph answer a guess.

## Variation over three runs (same retrieval)

| Method | Same score in all runs | Same answer line | Same full text |
|---|---|---|---|
| A+ | 19 / 20 (p12 changed: 0, 0, 1) | 18 / 20 | 4 / 20 |
| B-local | 20 / 20 | 17 / 20 | 0 / 20 |

Temperature 0 does not give identical output. Variation reached the score only on a type 3 question.

## Cost per question

| Method | Retrieval tokens | Generation tokens | Retrieval s (median) | Generation s (median) |
|---|---|---|---|---|
| A+ | 11,823 (almost all reranking) | 3,510 | 1.25 | 1.00 |
| A+filter | 7,865 | 2,762 | 1.94 | 1.28 |
| B-local | 46 | 3,149 | 0.51 | 1.02 |
| C | 39, plus 632,278 once per retrieval run | 3,662 | 5.72, plus about 13 minutes once | 1.68 |
| B-global, level 1 | - | 159,924 (map and reduce together) | - | 11.2 |

Index building is not included; see the finished study. Times were measured while the machine was also
running other work, so they are indicative only.

## B-global: tokens one query reads, by community level (offline)

| Level | Reports | Map calls | Report tokens | Projected total |
|---|---|---|---|---|
| 0 | 32 | 2 | 12,648 | 19,983 |
| 1 | 330 | 11 | 122,544 | 154,782 |
| 2 | 1,443 | 43 | 502,491 | 595,713 |
| 3 | 2,514 | 72 | 847,725 | 994,510 |
| 4 | 2,667 | 76 | 897,929 | 1,052,102 |
| 5 | 2,680 | 76 | 902,520 | 1,056,693 |

Level 1 is the highest level at which the five type 3 questions fit the pilot cap.

## Limits

- **Gold lists.** The type 3 lists come from pattern searches over the full text of all 150 articles, with every
  matching sentence read. The articles were not all read from start to finish, so a name written in a way that no
  pattern covers could be missing. No method returned a name that suggests one is.
- **Narrow topics.** Four of the five type 3 questions concern FTX or US antitrust cases. The full study needs more variety.
- **B-global is not on equal terms.** It has no 3,000-token cap and uses its own prompts. The answer-format request
  is added to the reduce step only. It is also the only method that reads about 120,000 tokens of reports per question.
- **Same author.** The questions, the matching rule and the review of the scores come from one author.
