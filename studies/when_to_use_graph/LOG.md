# Pilot log (2026-12-25)

## How to run

`SECRETS_DIR` is the checkout that holds the local secrets file. Compose injects it; no script reads it.
Copy that checkout's `work/` folder (without env files) into this checkout first. All mounts point here.

```bash
export SECRETS_DIR=/path/to/checkout
S=studies/when_to_use_graph; D=$S/dc.sh; R="$D run --rm -T --no-deps"
$D build gateway lab graphrag kg
$D up -d --no-build --no-deps gateway qdrant
$R lab      python3 $S/check_models.py                 # one tiny call per alias
python3 $S/check_questions.py                          # --freeze was used once, before any method ran
python3 $S/test_pilot.py; $R lab python3 $S/test_evidence.py
$R lab      python3 $S/retrieve.py aplus
$R graphrag python3 $S/retrieve.py blocal
$R lab      python3 $S/retrieve.py filter
$R kg       python3 -W ignore $S/retrieve.py c         # about 13 minutes, 632,278 tokens
python3 $S/compare_old.py
$R lab      python3 $S/answer.py A+,B-local,C,A+filter
$R graphrag python3 $S/global_search.py project        # offline
$R graphrag python3 $S/global_search.py run 1 p11      # then p12,p13,p14,p15, p06,p01,p16, p07
python3 $S/report.py                                   # questions.md and the tables
$D down
```

Runtime output is in `work/pilot/` (not in git). `pilot.py` prints the running token total from the trace;
every step that calls a model checks the projected cost against the cap first.

## Order of events

| Step | Result | Tokens so far |
|---|---|---|
| Questions written and checked; SHA-256 `6000be49...7e` recorded | 20 questions, 44 facts, all checks passed | 0 |
| Indexes opened, models checked | 813 points; 8 of 8 aliases answered | 230 |
| A+ and B-local retrieval (3 old + 20 new questions) | see comparison | 276,673 |
| Filter parsing, A+filter retrieval and answers | 5 of 5 filters correct | 329,811 |
| A+ and B-local answers, 3 runs | 120 answers | 729,362 |
| B-global p11 alone | 165,711 against 154,782 projected | 895,073 |
| B-global p12-p15, then p06, p01, p16 | | 2,009,785 |
| C retrieval | 632,278 for the graph nodes | 2,643,113 |
| C answers | 20 answers | 2,716,356 |
| B-global p07; stopped, no room for another question | | 2,875,252 |

## Comparison with the finished study (retrieval only, m01, m21, m41)

| Method | Ranked chunks | Context items |
|---|---|---|
| A+ | top 10 identical on all three; m01 fully identical; m21 and m41 differ from rank 109 and 116 on, by at most 2 places | same up to those ranks, far outside the context cap |
| B-local | identical | identical |
| C | identical | m21: same 58 items, items 35 to 39 in a different order; others identical |

The A+ and C differences are neighbours swapping places, which fits tiny changes in the embedding values
or ties. The cause was not investigated.

## Decisions

- **Article text.** `data/articles.jsonl` holds metadata only. The bodies were read from the benchmark's `corpus.json`,
  the source of the chunks. Every fact was checked against both.
- **C was compared with the old study in the same run as the new questions**, to pay for the node embedding once.
- **B-global order.** Type 3 first. Then one question from each other type, then one more with what was left.
  The extra ones were picked before their B-global result was known, but p07 was picked after the other methods' scores.
- **B-global answer format** is appended to the reduce prompt. The map prompt and all other defaults are unchanged.
- **Filter.** The prompt lists the outlet names in the collection. The filter is applied to an exact ranking of all
  chunks, which gives the same order as a filtered exact search.
- **Evidence check.** `"` and `'` are treated as equal for every method (`evidence.py`), because C's graph stores one
  as the other. The exact result is kept in `facts_reached_exact`. Only p06 with C differs.
- **Changes after freezing.** The questions file was not edited. The evidence rule above was corrected after most answers
  were generated; it does not affect any score.

## What went wrong

- Image builds took most of the elapsed time. The `kg` image was usable about half an hour after the first build started.
- The shell waiting for the C run was stopped when the machine ran low on memory. The container itself kept running and
  finished, so the graph was embedded once, not twice.
- A chance finding while writing the checks: the alias "states" would have matched "United States". It was narrowed
  before freezing. The narrower alias is also why p11's state names count as wrong.
