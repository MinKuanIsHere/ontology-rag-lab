# Log: the question set of the full study

This folder holds 160 questions, 40 of each type, with gold answers and scoring rules. No retrieval method has been run on them, and the writer did not see any result of the pilot. The set is not frozen: a person checks a random sample first.

## Files

| File | What it holds |
|---|---|
| `questions.jsonl` | The questions, answers, quotes, decoys and check records |
| `questions.md` | The same, for reading |
| `list_differences.md` | Type 3: every name on which the model and our lists differ, and the decision |
| `tables.md` | Counts, search ranks, title picks and removed questions |
| `title_picks.jsonl` | Type 2: every article the model named from the titles, also for questions not in the set |
| `replaced.jsonl` | The 22 questions that a model test removed |
| `scoring.py`, `check.py`, `bm25.py` | Scoring rules, rule script, neutral search |
| `model_checks.py`, `send.py`, `prompts/` | The memory test, the title test and the sweep |
| `render.py` | Writes the three `.md` files with questions, differences and tables |

Run the checks:

```
python3 studies/when_to_use_graph/formal/check.py
python3 -m unittest studies/when_to_use_graph/formal/test_scoring.py
python3 -m unittest studies/when_to_use_graph/formal/test_check.py
python3 -m unittest studies/when_to_use_graph/formal/test_model_checks.py
```

## Scoring rules, fixed before any method runs

- Types 1, 2 and 4: the gold answer or an alias must occur in the answer line as whole words. Every number is one word, so "10" does not match "1,100" and "18" does not match "4.18". This is stricter than the pilot's word rule.
- Type 3: precision and recall must both be at least 0.8. Naming a member of a group finds the group, once. Optional names are ignored.
- The tests of `scoring.py` were written after the code. To show that they can fail, we broke nine rules one at a time in memory. At least one test failed each time.

## Checks

- **Rule script.** 0 failures on 160 questions.
- **Neutral search.** BM25 with k1 = 1.5 and b = 0.75 over the 813 chunks, no stop words and no stemming. These settings were chosen before the first question was ranked.
- **Memory test.** The model answered 203 drafts without any article. It got 17 right, and these were removed: 5 of type 1, 8 of type 2, 4 of type 4, none of type 3.
- **Title test.** Added while the work was running. The model saw the outlet, date and title of all 150 articles and named the article most likely to hold the answer of each type 2 question. It was right for 6 of 54, and these were removed. One of them had also failed the memory test, so 22 questions were removed in total.
- **Sweep for type 3.** The model read all 150 articles with 43 list questions. It gave 107 names that were not on our lists: 8 were added, 15 became optional and 84 were rejected. While checking them we added 2 more names and made 7 more optional. For the final 40 lists, the model also missed 56 of our items. We kept each one because its quote supports it.
- **Lists removed after the sweep.** Three. Magazines had 11 items, above the limit of 10. Android phone makers was too easy to guess, because the model named all four without any article. Laws outside the European Union needed a new wording that the sweep had not covered.

## Limits

- The model did not commit to an answer for 24 of the 160 questions in the memory test, 17 of them lists. For these the test only shows that it did not answer, not that it cannot know the answer.
- Lists with well-known members can be partly guessed. Without any article the model found at least 80% of the items for crypto firms, EU laws and live streams, but it also named many wrong ones, so it failed on precision.
- The sweep used the same model that will answer the questions later. Our own pattern search and reading are the second source.
- Thinking was off in the model checks. With thinking on, 3 of 12 trial answers came back empty and the cost was too high.

## Tokens

The checks used 718,329 tokens, all counted in the trace. The limit was 900,000. The sweep took 549,858 of them and the title test 75,564.
