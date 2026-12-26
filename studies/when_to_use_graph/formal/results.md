# When is a knowledge graph worth its cost?

160 frozen questions, 40 of each type, over 150 news articles (813 chunks). Every method answered each of its
questions once. The rules below were fixed before the first answer was scored. All scores and tests are in
`full_tables.md`, which can be rebuilt from the published files without a model call
(`python3 studies/when_to_use_graph/formal/full_report.py tables`). The run is described in `run_log.md`.

## Decision

| Question type | Recommendation | Accuracy of the best graph method minus A+ [95% interval] | Tokens per question, graph / A+ |
|---|---|---|---|
| 1 Direct lookup | **Use vector retrieval** | B-local: +0.000 (see note) | 0.20 |
| 2 Hidden link between two articles | **Use vector retrieval** (but it rarely works either) | B-local: +0.050 [-0.075, +0.200] | 0.20 |
| 3 List across all articles | **Not enough evidence** (vector retrieval for now, uncertain) | B-global: +0.175 [+0.000, +0.350] | 10.71 |
| 4 Limited by date or outlet | **Use vector retrieval** | C: -0.275 [-0.425, -0.125] | 0.24 |

Note: on type 1 no question separated the two methods, so the bootstrap interval has no width ([+0.000, +0.000] in
`full_tables.md`). That is a limit of the method, not certainty. After 0 of 40, up to about 9% of such questions could still separate them.

**No graph method passed the test for a clear gain on any type.** For lists, A-wide, a vector method that reads as much
text as B-global, was right on 29 of 40 questions. B-global was right on 12, and the usual vector retrieval on 5.

The rules, fixed before scoring:

- *Use a graph*: a graph method is at least 0.20 more accurate than A+, with p < 0.05 after the Holm correction.
  - Lists: it must beat A-wide by the same margin too. If it beats only A+, the result is *needs to read more, not a graph*.
  - Date or outlet limit: if A+filter is at least as accurate as that graph method, the result is *use A+filter*.
- *Use vector retrieval*: no graph method is more than 0.10 more accurate than A+.
- *Not enough evidence*: everything else.

The token ratio leaves out building the index. It also counts all tokens alike, although about 11,800 of A+'s
15,000 or so tokens per question go to the small reranking model. See "Cost".

## The methods

| Method | What it does | Questions |
|---|---|---|
| A+ | Vector search, the top 20 chunks reranked, up to 3,000 tokens of context | 160 |
| A+filter | A+ after the model has read a date or outlet filter from the question | type 4 |
| B-local | GraphRAG local search, up to 3,000 tokens of context | 160 |
| C | Graph built with an ontology, up to 3,000 tokens of context | 160 |
| B-global | GraphRAG global search: reads the 330 community reports of levels 0 and 1 in 11 batches, then combines the notes | type 3 |
| A-wide | The same engine, prompts and batch size as B-global, but the tables hold raw chunks, the most similar first until the token budget of B-global is used | type 3 |

## Type 1: direct lookup

A+ and B-local answered all 40 questions correctly, C 37. C said "Insufficient information" on the other three.
These questions cannot separate A+ from B-local.

## Type 2: hidden link

All methods did badly: B-local 8 of 40, A+ 6, C 0. The recommendation follows from the measured difference of +0.050. It
does not mean that vector retrieval solves these questions. It does not show that a graph cannot help either: the
interval reaches +0.200, so a clear gain is not ruled out.

*Observed.* A+ found the clue for 39 questions but the sentence with the answer for only 6. It was right on exactly
those 6. C never had the answer sentence in its context. B-local had it once, but was right on 7 more questions. In the stored
contexts of these 7, the gold answer stands in the description of an entity six times and in a community report once.

*Possible explanation, not tested.* A single search with the question finds the article that the question describes,
not the second one. A method that searches a second time with what it has just found was not part of this study.

## Type 3: lists

| Method | Correct | Mean precision | Mean recall | Tokens (median) |
|---|---|---|---|---|
| A+ | 5 / 40 | 0.950 | 0.405 | 15,384 |
| B-local | 4 / 40 | 0.787 | 0.354 | 3,350 |
| C | 2 / 40 | 0.428 | 0.172 | 3,878 |
| B-global | 12 / 40 | 0.910 | 0.621 | 164,838 |
| A-wide | 29 / 40 | 0.953 | 0.911 | 156,762 |

*Observed.* B-global is 0.175 more accurate than A+, which is neither a clear gain (p = 0.355 after Holm) nor small
enough for "use vector retrieval". So the rule gives "not enough evidence". Against A-wide the result is clear: B-global is 0.425
**less** accurate (interval -0.600 to -0.250, p < 0.001 after Holm), at the same reading budget. A-wide is 0.600 more
accurate than A+ (interval +0.450 to +0.750). That last comparison is for reading only and was not tested. The methods
differ mostly in recall, much less in precision, C excepted.

*What this supports.* With the same engine and the same amount of text, raw chunks chosen for the question gave better
lists than community reports. Reading much more text, in batches that are then combined, went with far better lists than A+.
The study does not separate the amount of text from the batch method: A-wide also has other prompts than A+, no reranker and 12 model calls instead of one.
The wording "needs to read more, not a graph" is reserved by the rules for a graph method that beats A+, so it is
not the recommendation here.

**Where names are missing (counted after the results were known).** `name_counts.py` looks for the gold names in what
the two methods read, in their notes and in their answers. A name can occur by chance, so the shares for text and notes are upper limits.

| Method | Mean share of gold names in the text read | in the map notes | in the final answer | Lists with at least 80% of the names in the text read |
|---|---|---|---|---|
| B-global | 0.760 | 0.763 | 0.621 | 22 of 40 |
| A-wide | 0.941 | 0.928 | 0.911 | 37 of 40 |

The reports hold fewer of the names than the chunks do, and B-global loses more names when it combines its notes.
These counts were not planned and prove no cause. One more difference stays mixed in: A-wide's chunks are
chosen for the question, while B-global reads the same reports for every question.

## Type 4: date or outlet limit

A+ answered 36 of 40, C 25 and B-local 23. Both graph methods are clearly less accurate than A+ (p = 0.003 or lower after Holm).
A+filter answered 39. The model read the filter correctly on all 40 questions. The step from 36 to 39 was not
tested and is too small to call a gain.

*Observed.* The answer sentence reached the context on 100% of the questions with A+filter, 83% with A+, 53% with C
and 40% with B-local.

## Cost

| Method | Building the index, tokens (from `results/summary.md`) | Tokens per question (median, range over the types) | Seconds per question (median, range over the types) |
|---|---|---|---|
| A+ | 455,369 | 15,134 to 15,952 | 2.3 to 3.4 |
| A+filter | same index | 15,606 | 3.7 |
| B-local | 28,949,886 | 3,000 to 3,350 | 1.5 to 2.8 |
| C | 5,907,484 for the graph, 12,756,031 for the ontology, 632,278 for the node vectors | 3,587 to 3,878 | 6.2 to 8.7 |
| B-global | same index as B-local | 164,838 | 11.3 |
| A-wide | same index as A+ | 156,762 | 14.4 |

- **B-local uses fewer tokens per question than A+**, because it has no reranker. On type 1, where both were always
  right, its index would pay for itself after roughly 2,300 questions if every token cost the same. A reranker token usually
  costs less than a token of the answering model, which moves that point further away.
- **Seconds are indicative only.** For A+, A+filter, B-local and C they are the measured retrieval steps, one question
  at a time, plus the answer call, with six answer calls at once. For B-global and A-wide they are the whole search,
  one question at a time; A-wide also includes the vector search, but not the offline step that sizes its tables.
- **C's retrieval run took 58 minutes.** 10.7 of them went into embedding the graph nodes once, 12.3 into reading the stored
  node vectors again for each of the other 159 questions, and 17.9 into the timed retrieval steps. The other 17 are not in any recorded step.
  Only the 17.9 minutes count in the seconds per question. The rereading comes from our run script, not from the method.

## Doubtful scores

I read all 146 short answers scored wrong and the three failed lists that one wrong item might have decided. 137 of the
short answers say "Insufficient information", and none of the other nine is a scoring mistake. One list is
borderline: `a7d2655` with A-wide. It names all five suspended players and two more who were sent off or sin-binned
during a match. Scoring it the other way changes no decision. No score was changed. Of the answers scored right, only
the type 2 ones and the short answers much longer than the gold answer were read again; the others were not.

## Limits

- One corpus of 150 news articles, one answering model, one run per question. In the pilot, repeat runs of A+ changed the score of one of the five list questions and none of the other 15. B-global and A-wide were never repeated.
- With 40 questions per type, a true gain of 0.20 would often be missed, and smaller ones usually.
- A language model wrote the questions.
- Type 2 questions were selected so that keyword search does not find the answer directly. A low score for direct search is therefore expected there.
  With a second BM25 setting (stemming, no stop words; `bm25_stemmed.py`), the answer chunk of three of them is in the top 20: `hda377f`, `ha46bf8`, `hfc1da2`.
- The gold lists were built from the article text. That may favour methods that read raw text over methods that read summaries.
- B-local's contexts held about 2,500 tokens (median), of which roughly 1,100 were source text, usually two chunks. The library allows at most 1,500 tokens of source text here. A+ and C filled about 2,950 to 3,000.
- B-global was run with the reports up to community level 1 only. Other levels may do better or worse. The 330 reports include 32 of level 0, which summarise the same articles as the level below them.
- A-wide reads about 240 of the 813 chunks, close to 30% of the collection. In a much larger collection the same budget covers a smaller share, so its result may not carry over.
- B-global's tables have two more columns, `occurrence weight` and `rank`, and are sorted by them within a batch. Raw chunks have neither, so A-wide's rows stay in shuffled order.
- The ontology behind C is known to be of low quality. C's result says little about a good ontology.
- In C's graph, extraction failed on 16 of the 813 chunks. They have a chunk node but no entities. For 11 questions (1, 3, 6 and 1 of types 1 to 4), a gold sentence occurs only in such chunks, and C was wrong on all 11. Counting them all as right would change no decision.
- The evidence check looks for the exact sentence (for A-wide, the chunk). It misses a fact that a summary states in other words, and it is not defined for B-global.
- In the memory test, the model gave no committed answer to 23 questions, 16 of them lists. The test does not prove that it cannot know them.
- The model that helped to complete the gold lists also answers the questions.
- The borders of some lists are a judgement: newspapers, television programmes, federal agencies.
- One answer of C (`h1d5d65`) was cut off at the token limit before it wrote anything. It counts as wrong. For B-global and A-wide the reason why an answer ended was not stored, so a cut-off answer would not show; all 80 have an answer line.
