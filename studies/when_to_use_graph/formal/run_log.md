# Run log of the full study (2026-12-26)

## How to run

`SECRETS_DIR` is the checkout that holds the local secrets file. Compose injects it; no script reads it.

**The run needs `work/`, which is not published**: the Qdrant collection, the GraphRAG output and C's graph of the first
study. Build them with the steps in the main `README.md`, or copy the folder (without env files) into this checkout.
The retrieval records and raw answers of this run are in `work/pilot/full/` and are not published either. Without `work/`, these commands work:

```bash
F=studies/when_to_use_graph/formal
python3 $F/check.py; python3 $F/bm25_stemmed.py        # question rules; second keyword search
python3 $F/full_report.py tables                       # rebuilds full_tables.md from answers.jsonl
for t in scoring check model_checks full_analysis; do python3 -m unittest $F/test_$t.py; done
```

The whole run:

```bash
export SECRETS_DIR=/path/to/checkout
S=studies/when_to_use_graph; F=$S/formal; R="$S/dc.sh run --rm -T --no-deps"
python3 -m unittest $F/test_scoring.py                 # also test_check.py, test_model_checks.py, test_full_analysis.py
$R lab      python3 $F/test_full_run.py                # and the same in the graphrag container
$S/dc.sh up -d --no-build --no-deps gateway qdrant
$R lab      python3 $F/full_retrieve.py aplus
$R lab      python3 $F/full_retrieve.py filter
$R graphrag python3 $F/full_retrieve.py blocal
$R lab      python3 $F/full_answer.py A+,A+filter,B-local
$R kg       python3 -W ignore $F/full_retrieve.py c    # start it with `run -d`: about an hour
$R lab      python3 $F/full_answer.py C
$R graphrag python3 $F/full_global.py parity           # offline
$R graphrag python3 $F/full_global.py pilot p12
$R graphrag python3 $F/full_global.py pairs            # start it with `run -d`: about half an hour
python3 $F/full_report.py lines                        # coverage and format, no scores
$R lab      python3 $F/full_report.py score
python3 $F/full_report.py doubtful; python3 $F/full_report.py tables
$R graphrag python3 $F/name_counts.py                  # offline; added after the results were known
$S/dc.sh down
```

Every step can be started again and continues where it stopped.

## Order of events (UTC)

| Time | Event |
|---|---|
| before 05:56 | Question hash committed, then the run scripts |
| 05:56 to 06:07 | Retrieval of A+, A+filter and B-local, and their answers |
| about 06:00 | Statistics, decision rules and tables committed, on made-up scores |
| 06:05 | Tables of A-wide built offline for all 40 list questions |
| 06:07 to 07:07 | C: retrieval, then answers |
| 07:08 | Pilot question p12 through A-wide |
| 07:12 to 07:40 | 40 pairs of B-global and A-wide |
| 07:40:55 | **Last answer stored** |
| 07:41:17 | **Scoring started** |

The first start of the scoring stopped before any score was computed: the token count did not know the form in which
GraphRAG's query embeddings are logged. The lookup was corrected and its test extended; it plays no part in the scores.
The second start was at 07:41:45.

## Tokens

| Step | Projected | Measured |
|---|---|---|
| Pilot and question checks (before) | | 3,593,770 |
| A+ retrieval | 1,904,000 | 1,898,518 |
| A+filter retrieval | 440,000 | 489,058 |
| B-local retrieval | 9,600 | 5,631 |
| Answers of A+, A+filter, B-local | 1,368,000 | 1,198,632 |
| C retrieval, 632,278 of it for the graph nodes | 642,141 | 637,909 |
| Answers of C | 608,000 | 599,208 |
| Pilot question p12, A-wide | 170,653 | 162,820 |
| 40 pairs | 13,088,000 | 12,921,451 |
| **Total in the trace** | | **21,506,997 of 22,000,000** |

A+filter retrieval cost 11% more than projected; the projection was set too low.

## Coverage and failures

- 600 answers: A+, B-local and C 160 each; A+filter, B-global and A-wide 40 each. No question is missing, none was answered twice. All 40 pairs ran.
- 2,525 model calls in the full run, none failed. No question was repeated.
- One answer without an answer line: `h1d5d65` with C. It used all 4,096 tokens on hidden reasoning. C has 1 of 160, the other methods none.
- Empty or unreadable map answers: 0 of 440 for B-global, 0 of 440 for A-wide.
- Every answer carries the hash of the question file, `006e8ba0...8dcd25378`.

## Token parity of B-global and A-wide

B-global's tables have 122,544 tokens in 11 batches for every question. A-wide's have 122,008 to 122,517 tokens, 0.02% to
0.44% less, in 11 batches, with 239 to 250 chunks. The table per question is in `full_tables.md`.

## Decisions

- **What a method sees.** Run steps get the id, the type and the text of a question. A test replaces every other field with a mark and checks that the mark never reaches a model.
- **A-wide.** Row id = number of the chunk, title = chunk header, content = chunk body. The table text is made by the library.
- **Pairs.** Order shuffled with seed 20261225; the method that goes first alternates.
- **Pilot scripts were not changed.** The filter step and the answer step were written again, because the pilot versions read answer fields (the expected filter, the gold answer) during the run.
- **C.** The vectors of the graph nodes are stored batch by batch, so a restart would not pay for them again. The retrieval code is the study's own. The script calls it once per question, so the stored vectors are read again each time; that took 12.3 of the 58 minutes and is not counted in the seconds per question.
- **Failed calls.** A global question is repeated only if one of its calls failed for good. This never happened.
- **Tokens per question.** A-wide also counts the query embedding of its vector search. The node vectors of C count as part of its index.
- **Holm.** Corrected within each type. The two extra comparisons with A-wide are corrected as a pair of their own.

## Corrections after a review of the report

No score, question, rule or decision changed.

- `full_report.py tables` failed in a checkout without `work/`, because the Holm function was imported from a script that reads files there. The function moved to `scripts/stats.py`.
- `results.md`: corrected B-local's amount of source text and where its seven extra right answers on type 2 come from, C's 58 minutes, the reports that B-global reads, and the repeat runs of the pilot. Claims about type 2, about reading more text and about the type 1 interval are more careful. New limits: gold lists built from article text, 16 chunks without entities in C, and small true gains that this study would miss.
- `name_counts.py` with `name_counts.md` was added after the results were known.
- `bm25_stemmed.py` was added so that the second keyword search can be repeated.
