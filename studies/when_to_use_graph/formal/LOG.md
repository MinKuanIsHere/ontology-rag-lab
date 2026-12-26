# Log: the question set of the full study

This folder holds 160 questions, 40 of each type, with gold answers and scoring rules. When they were frozen, no retrieval method had been run on them, and the writer did not see any result of the pilot. The set was frozen on 2026-12-26 with SHA-256 `006e8ba0dfc4a3aa4ba3159258e5b827e38a3428c01e45b0095eed28dcd25378` (`questions.sha256`), after a person checked 20 random questions, 5 of each type, and accepted all of them.

## Files

| File | What it holds |
|---|---|
| `questions.jsonl` | The questions, answers, quotes, decoys and check records |
| `questions.md` | The same, for reading |
| `list_differences.md` | Type 3: every name that was checked against a list, with quote, decision and reason |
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
- Answers in millions and billions accept the short spellings: "$15 bn", "15 B" and "15billion" count like "15 billion". They were added as aliases to the 14 questions with such an answer; `scoring.py` did not change.
- The tests of `scoring.py` were written after the code. To show that they can fail, we broke nine rules one at a time in memory. At least one test failed each time.

## Checks

- **Rule script.** 0 failures on 160 questions.
- **Neutral search.** BM25 with k1 = 1.5 and b = 0.75 over the 813 chunks, no stop words and no stemming. These settings were chosen before the first question was ranked.
- **Memory test.** The model answered 204 drafts without any article, the reworded list question included. It got 17 right, and these were removed: 5 of type 1, 8 of type 2, 4 of type 4, none of type 3.
- **Title test.** Added while the work was running. The model saw the outlet, date and title of all 150 articles and named the article most likely to hold the answer of each type 2 question. It was right for 6 of 54, and these were removed. One of them had also failed the memory test, so 22 questions were removed in total.
- **Sweep for type 3.** The model read all 150 articles with 43 list questions. It gave 107 names that were not on our lists: 8 were added, 15 became optional and 84 were rejected. While checking them we added 2 more names and made 7 more optional. For the final 40 lists, the model also missed 53 of the items that were on them at that time and still are. We kept each one because its quote supports it.
- **Lists removed after the sweep.** Three. Magazines had 11 items, above the limit of 10. Android phone makers was too easy to guess, because the model named all four without any article. Laws outside the European Union needed a new wording that the sweep had not covered.

## Second search of the lists

**What was wrong.** The lists were not complete. A review found three lists on which a complete and correct answer was marked wrong: baseball teams, US federal agencies and research firms. A name that is neither gold nor optional counts as wrong, so two such names are enough to fail most lists.

**Why.** Our pattern search looked for topic words, so it missed names without a topic word beside them (DARPA, USPTO, PitchBook). The model sweep did not catch them either.

**How we searched again.**

- A script printed, for each article, every name that no list held: capitalised words and phrases, and names with digits, dots or unusual capitals. We read all 8,663 names and 266 capitalised ordinary words with the 40 questions in mind.
- For closed categories (teams, car brands, browsers, agencies, presidents, coaches, arenas, wars and others) we also searched the articles for the members that we know.
- We looked up the candidates in the text. Names in the same kind of sentence got the same decision.

**Result.** Of 129 new names, 8 became gold, 45 became optional and 76 were rejected.

- New gold items: Toronto Blue Jays, Cincinnati Reds, St. Louis Cardinals; DARPA, National Institutes of Health, US Patent and Trademark Office; Shokz OpenRun Pro; AAMI Park.
- Draymond Green moved from gold to optional, because the text only hints at a suspension.
- An answer with every gold and optional name now scores precision 1.0 and recall 1.0 on all 40 lists, with semicolons or commas between the names. A test checks this.

**One question is narrower.** The list of research firms would have had more than 10 items, and its wording was too open.

- Old (`aae5a41`): "which market research, analytics or polling organisations are cited for data or for a comment by an analyst?"
- New (`a2f534d`): "which analytics companies are cited for figures on how much an app or a website is used, downloaded or spent on?"
- Gold: data.ai, Appfigures, Similarweb, Apptopia. Of the other five gold items, Statista and Pew became optional; Gartner, Forrester and Acumen Research were rejected. The four old optional names were rejected.
- The model failed the memory test on the new wording: it found 2 of the 4 items and named one wrong company.
- The sweep was not repeated. It asked for the wider category, and every item of the new one also belongs to the old one.

## Limits

- The model did not commit to an answer for 23 of the 160 questions in the memory test, 16 of them lists. For these the test only shows that it did not answer, not that it cannot know the answer.
- Lists with well-known members can be partly guessed. Without any article the model found at least 80% of the items for crypto firms, EU laws and live streams, but it also named many wrong ones, so it failed on precision.
- The sweep used the same model that will answer the questions later. Our own searches and reading are the second source.
- Some lists rest on a judgement about the border of the category, mainly newspapers, US federal agencies and American television programmes. We made a name optional when a fair reader could give it.
- Thinking was off in the model checks. With thinking on, 3 of 12 trial answers came back empty and the cost was too high.

## Tokens

The checks used 718,518 tokens, all counted in the trace. The limit was 900,000. The sweep took 549,858 of them and the title test 75,564.
