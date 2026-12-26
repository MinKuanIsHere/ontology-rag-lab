# Cross-document RAG: do knowledge graphs and ontologies help when the evidence is spread over several articles?

> **Personal experiment** by [MinKuanIsHere](https://github.com/MinKuanIsHere). This is not a
> service and not a validated product. Results hold only for the setup, data and versions described
> here: 150 news articles, 80 questions in the main study and 160 new ones in a follow-up experiment,
> each answered once per method. License: MIT (code and text); data: ODC-BY.

📄 Report: [web page](https://minkuanishere.github.io/ontology-rag-lab/results/report.html) ([results/report.html](results/report.html))
🔎 Explorer: [web page](https://minkuanishere.github.io/ontology-rag-lab/results/explorer.html) ([results/explorer.html](results/explorer.html)): the path from each question
to its answer in every condition, the GraphRAG graph and the ontology graph side by side, the vector
space, a trace browser for every question × condition, and the timeline of the runs.

**Status:** main study complete (2026-12-19); follow-up experiment complete (2026-12-26).
**Corrected 2026-12-25:** evidence recall of C, C-free and C + meta in the main study was 0.014 too
low. Accuracy and all conclusions are unchanged (section 10).

## Abstract

Graph-based and ontology-guided retrieval are often proposed for questions whose evidence is spread
over several documents. We compared seven retrieval pipelines on 80 MultiHop-RAG questions (20 each
of inference, comparison, temporal and null) over 150 news articles (813 chunks). Every pipeline had
the same article metadata, generator (Qwen4-35B-A3B), prompt and 3,000-token context cap. Vector
retrieval on Qdrant answered 0.78 [0.67, 0.85] of questions with or without a cross-encoder
reranker. Reranking raised MRR@10 from 0.64 to 0.82 and evidence recall in context from 0.62 to
0.72, but did not change accuracy. Microsoft GraphRAG local search reached 0.53 [0.42, 0.63], lower
than reranked vector retrieval (exact McNemar, Holm-corrected, p < 0.001). An ontology-guided
knowledge graph with source chunks (C), built with the code of da Cruz et al., reached 0.66
[0.55, 0.76]. That was no different from the same graph built without an ontology (0.65) or with
metadata as typed nodes (0.62), and equal to a majority-answer baseline (0.65). Removing the source
chunks from C lowered accuracy to 0.47 (Holm p = 0.007). Three mechanisms explain the result of C:
- Every question names its outlets and paraphrases each article, so each hop is a direct
  passage lookup.
- The ontology only typed the extracted entities. Retrieval never used the types, and 97% of C's
  context was chunk text.
- C repeated a chunk once per linked entity, so its context held fewer distinct passages than that
  of vector retrieval.

Most misses were abstentions when facts were missing, not confident errors. Results come from one run
on a subset with a sample-learned ontology; in this setting, graph structure did not replace
retrieving the right passages.

## Follow-up: which kind of question needs which retrieval?

This is a separate experiment on the same 150 articles, with 160 new questions, 40 of each kind. Its
numbers cannot be compared with those of the 80 questions in the other sections. The decision rules
were fixed before any answer was scored.

Vector methods: **A+** (vector search with a reranker), **A+filter** (A+ after a model has read the
date or outlet limit from the question) and **A-wide** (reads about 240 text chunks in batches, then
combines its notes). Graph methods: **B-local** (GraphRAG local search, called B in the other
sections), **B-global** (GraphRAG global search, which reads 330 summaries in batches; its engine,
prompts and amount of text are the same as A-wide's) and **C** (graph built with an ontology).

| Kind of question, with a shortened example | Correct answers of 40 | Recommendation |
|---|---|---|
| **Direct lookup.** "According to The Verge, in which Manhattan neighborhood is the restaurant Thai Food Near Me?" | Vector: A+ 40. Graph: B-local 40, C 37. | Vector retrieval |
| **Hidden link**: the question describes one article, the answer is in another. "Travis Kelce makes a podcast with his brother. Which team did the brother's side play on December 18, 2023?" | Vector: A+ 6. Graph: B-local 8, C 0. | Vector retrieval by the rule, but no method solved these |
| **List across all articles.** "Which video game streamers are named?" | Vector: A+ 5, A-wide 29. Graph: B-local 4, B-global 12, C 2. | Not enough evidence; vector retrieval for now |
| **Limited by date or outlet.** "According to Engadget, and not other outlets, what is the price of the discounted 15-inch MacBook Air?" | Vector: A+ 36, A+filter 39. Graph: B-local 23, C 25. | Vector retrieval |

**What we saw.** No graph method was clearly better than A+ on any kind of question (clearly: at least
0.20 more accurate, with p < 0.05 after correction for several tests). Hidden links were hardly solved
by any method: A+ found the described article for 39 of 40 questions, but the sentence with the answer
for only 6. For lists, B-global was 0.175 more accurate than A+, too much to dismiss and too little to
be a clear gain, so the rule says "not enough evidence". A-wide was right on more than twice as many
lists as B-global, but it used about 157,000 tokens per question, about ten times as many as A+.

**Limits.** The experiment covers 150 news articles, one answering model and one run. The ontology
behind C is weak, so C says little about a good one. A-wide reads about 30% of this collection; in a
larger one the same budget would cover less. With 40 questions of each kind, a real but moderate gain
can be missed.

Tests, costs and all limits are in the
[full report of the follow-up](https://github.com/MinKuanIsHere/ontology-rag-lab/blob/main/studies/when_to_use_graph/formal/results.md).

## 1. Motivation

Many real questions cannot be answered from one passage. *"Who is the crypto figure on trial for
fraud, as reported by both The Verge and TechCrunch?"* needs three articles from two outlets, and
the reader has to see that they describe the same person. *"Was the news about Taylor Swift and
Travis Kelce inconsistent with the later report from The Independent on December 6, 2023?"* needs
the articles' dates and outlets, which are document metadata rather than body text.

Retrieval-augmented generation (RAG) handles such multi-hop, cross-document questions poorly: the
MultiHop-RAG benchmark found existing RAG systems "inadequate in answering multi-hop queries", in
both retrieval and answering [1]. Graph-based RAG is the usual proposal for this gap. GraphRAG [5]
builds an entity graph that links passages through shared entities; ontology-guided knowledge
graphs [6] fix the entity and relation types in advance, so facts from different documents can be
joined along typed paths; HippoRAG reports up to 20% gains on multi-hop QA with a knowledge graph
and Personalized PageRank [4]. The evidence is mixed, though: GraphRAG-Bench notes that "recent
studies report that GraphRAG frequently underperforms vanilla RAG on many real-world tasks" [3],
and a unified comparison found that RAG and GraphRAG have distinct strengths by task [2].

This study asks where graph structure and ontologies help on cross-document questions, under one
protocol: the same articles, chunks, metadata, models, prompt and context budget for every
pipeline, with retrieval scored on whether each piece of evidence reached the generator.

![When the answer is spread across documents](docs/motivation.svg)

*Figure 1. A real MultiHop-RAG question needs three articles from two outlets (①). Each pipeline
links documents differently (②): vector RAG matches chunks one by one; GraphRAG merges entities
by name; the ontology KG joins typed entities and keeps chunk nodes for the source text; C + meta
also stores outlet, date and category as typed nodes. Temporal and outlet-specific questions depend
on metadata (③), so every pipeline gets the same metadata header on every chunk. Queries, outlets,
dates and evidence are real; what each pipeline retrieves is drawn by hand. The two columns on the
right of ② are expectations from before the run, not findings; the results are in section 8.*

## 2. Scope and system

![Study pipeline](docs/architecture.svg)

*Figure 2. Pipeline of the main study. The question subset, corpus subset, chunks and gold evidence
are fixed and hashed before any index is built. Conditions differ only in how the index is built and
searched. The follow-up experiment is not shown.*

| Evaluated | Not evaluated |
|---|---|
| **A**: vector RAG written by us: bge-m3 embeddings in Qdrant v1.20.4, exact cosine search | Approximate (HNSW) search; hybrid BM25 + vector retrieval |
| **A+**: A with reranking (Qdrant top-20, BGE-Reranker-V2-M3) | Other rerankers; reranking inside B or C |
| **B**: the official `graphrag` package 3.3.0 [5], local search; only the context it builds is used | GraphRAG global search (only in the follow-up) and DRIFT search; prompt auto-tuning |
| **C**: the ontology-guided KG code of [6] at commit `a1d324d`, unchanged, with an adapter for models and chunks | Ontologies from a relational database (RIGOR) |
| **C-free**, **C-nochunk**, **C + meta**: one-change ablations of C, same code | Other ablations |
| Metadata as a text header on every chunk, for every condition; metadata as typed graph nodes in C + meta only | Metadata filters on the vector store, driven by parsed queries (only in the follow-up) |
| 80 MultiHop-RAG questions, 150 English news articles | The full benchmark (2,556 questions, 609 articles); other domains and languages |
| One generator (Qwen4-35B-A3B), one judge (gemma-4-31B-it), one embedding model (bge-m3) | Other models; iterative or agentic retrieval |
| | HippoRAG [4] and OG-RAG [7]: cited, not run |

**How variables are isolated.** Every condition reads the same chunk file, in which every chunk
starts with the same metadata header; is scored against the same frozen gold evidence; and sends its
context to the same generator with the same prompt under the same token budget. Only the index and
the retrieval algorithm change. B and C therefore do not answer with their own prompts.

## 3. Research questions

| RQ | Question | Metric |
|---|---|---|
| RQ1 | Do the pipelines differ in how much of the required evidence reaches the generator? | Evidence recall in context (headline); complete-evidence rate; MultiHop-RAG's Hits@4, Hits@10, MAP@10, MRR@10 |
| RQ2 | Do they differ in answer accuracy, overall and per question type (inference, comparison, temporal, null)? | Strict answer accuracy (headline); MultiHop-RAG's official word-overlap accuracy |
| RQ3 | Within C, what does the result depend on: the ontology, the chunk text, or metadata as typed nodes? | RQ1 and RQ2 metrics: C-free vs C, C vs C-nochunk, C vs C + meta |
| RQ4 | What does each pipeline cost? | Time and tokens per step, for indexing and per question |
| RQ5 | Are answers backed by the evidence they cite, and do pipelines abstain on unanswerable (null) questions? | Citation, valid-citation and gold-citation rates; null-question abstention rate |

## 4. Experimental design

### 4.1 Conditions

**Experiment 1: four kinds of pipeline.**

| Condition | Index | Retrieval | What the LLM receives |
|---|---|---|---|
| A: Vector RAG | embed each chunk into Qdrant | exact cosine ranking | chunk text (with header) in rank order up to the cap |
| A+: Vector RAG + rerank | same collection as A | top-20 by cosine, rescored by the reranker | chunk text in reranked order up to the cap |
| B: GraphRAG | LLM extracts free entities and relations, builds communities, writes reports | local search from matched entities | entities, relationships, reports and source text, up to the cap |
| C: Ontology KG + chunk | LLM extracts triples typed by the ontology; one chunk node per chunk, linked to its entities | top-50 similar nodes, then a PCST connected subgraph | the subgraph's edges as text, including chunk-node text, up to the cap |

**Experiment 2: ablation on C (one change each).**

| Condition | Change from C | Question it answers |
|---|---|---|
| C-free | no ontology: the LLM extracts any node and edge types | Is it the ontology, or just having a graph? |
| C-nochunk | chunk nodes removed (reuses C's extraction) | Does C need the source text? |
| C + meta | adds Article, Outlet, Date and Category nodes with typed edges (publishedBy, publishedOn, inCategory, hasChunk), built from the data fields, not extracted | Does metadata help more as typed graph structure than as header text? |

Total: 7 conditions × 80 questions × 1 run = 560 answers. Indexes: one Qdrant collection (A, A+),
B, C (shared by C-nochunk and C + meta), C-free.

### 4.2 Data subset (fixed before any index is built)

| Step | Rule |
|---|---|
| Questions | 20 per type (inference, comparison, temporal, null), sampled with seed 42 from the 2,556 MultiHop-RAG queries |
| Articles | all evidence articles of the sampled questions (95), plus distractor articles sampled with seed 42 from the remaining corpus, to 150 in total |
| Chunks | article body split into 512-token chunks, overlap 64 (tiktoken cl100k_base); every chunk is then prefixed with the header `[outlet \| published date \| category \| title]` |
| Gold evidence | each evidence fact of a question is mapped to the chunk(s) of its article that contain the fact text (whitespace-insensitive match, as in the official evaluation [1]); a fact split across a chunk boundary maps to both chunks |
| Null questions | have no evidence; the expected answer is "Insufficient information"; excluded from retrieval metrics, as in [1] |

The sampled question IDs, article list, chunk file and gold mapping are hashed and frozen first.

### 4.3 Fixed settings

| Setting | Value |
|---|---|
| Model access | all five models served by one OpenAI-compatible API, called only through the LiteLLM gateway (`gateway/config.yaml`) |
| Embedding | bge-m3, shared by all conditions |
| Extraction LLM (B, C, C-free, ontology learning) | Qwen4-35B-A3B, temperature 0 |
| Generator | Qwen4-35B-A3B, temperature 0, one prompt for every condition: answer only from the context; first line "Answer: ..." with a short answer (yes / no, a name, or "Insufficient information"); then cite the source ID of every claim |
| Context cap | 3,000 tokens for every condition (about 5-6 chunks), actual size logged |
| Reranker (A+) | BGE-Reranker-V2-M3, 20 candidates |
| C retrieval | the authors' defaults: top-50 seed nodes, PCST |
| Judge | gemma-4-31B-it, used only to check entity answers where strict and official scoring disagree (not needed in the end: 9 of 560 answers disagree, listed in section 10) |
| Runs | 1, temperature 0, seed 42 |
| Values | design parameters in `experiment.json`; model IDs in `gateway/config.yaml` |

### 4.4 Ontology for C

The authors' text-ontology learner (`src/txt_ontology_learning.py` in [6]) was written for one
document: it sends the whole text in one call to extract classes, then makes one LLM call per
sentence. On 150 articles (about 314k tokens, roughly 10,000 sentences) that does not fit. Options:

| Option | What | Trade-off |
|---|---|---|
| **(a) recommended** | run the authors' learner unchanged on a fixed sample of 10 articles (stratified by category, seed 42), then apply fixed cleaning rules (drop `Relation<N>` properties, merge namespaces, drop individuals and datatype properties) | keeps the authors' method; the ontology sees 7% of the corpus |
| (b) | a public, external vocabulary: the schema.org types for news (NewsArticle, Person, Organization, Event, Place, CreativeWork) and their relations | neutral and standard, but not the authors' method |
| (c) | an ontology written by us | most precise, but we would design the structure the study then evaluates |

**Decision (2026-12-19): option (a).** The 10 articles are drawn from the 150-article corpus,
stratified by category, with seed 42. They are concatenated and passed through the learner's own
steps (classes from the whole text, then individuals and relations per sentence, with its Turtle
validation and repair loop), using the shared extraction LLM. The learner's code is not edited; our
adapter only supplies the model and the text, as its `__main__` block does for its single document.

**What happened (deviation D-onto).** The learner finished (1,039 sentences, 1,007 valid), but its
final Turtle did not parse. After a successful repair it stores the *unrepaired* response, so LLM
prose ("It looks like the sentence ... was not included") ends up inside the ontology. We did not
change its code. Instead we salvaged its output with a fixed rule (`scripts/recover_ontology.py`):
- Split the output into Turtle statements and parse each one alone.
- Drop leading prose lines when a statement fails to parse.
- Keep the statements that parse.

96% of 40,335 statements were kept. The fixed cleaning rules then gave **1,395 classes and 2,264
object properties**. Two of the "classes" are blank-node IDs (`n3294…b1`, `n3294…b5`): the LLM
wrote anonymous class expressions, and the rules kept them. They stayed in the allowed-type list
that C used. A 5-chunk pilot showed how the authors' extractor uses them: it sends the
types as enums in the JSON-schema `response_format`, which the server enforces while decoding, not
as prompt text. Extraction cost therefore matched C-free, and 100% of the extracted node and relation
types belong to the ontology.

### 4.5 Runtime

Five Docker containers (`gateway` LiteLLM, `qdrant`, `lab`, `graphrag`, `kg`). Every model call goes through the gateway and is logged with step, condition,
question, latency and tokens, including reasoning tokens. The API key is injected at run time.

### 4.6 Validity gates

| Gate | Check |
|---|---|
| `subset_frozen` | hashes of the question list, article list, chunk file and gold mapping equal the hashes recorded before indexing |
| `gold_mapped` | every evidence fact of every non-null question maps to at least one chunk |
| `complete` | every condition × question has a retrieval record, an answer and a score |
| `provenance` | every retrieved item maps to at least one chunk (GraphRAG community reports summarise a whole community and are exempt; citing one never counts as citing a gold chunk) |
| `context_cap` | no context exceeds 3,000 tokens |
| `answers_clean` | every answer has an "Answer:" line; no reasoning text leaked |
| `baseline_sane` | A's evidence recall in context is above that of a random pick of chunks of the same size |
| `costs_logged` | every model call has a latency and a token count |

### 4.7 Expected results (written before running)

| RQ | Prediction | Reason |
|---|---|---|
| RQ1 | A+ has the highest evidence recall in context (about 0.6-0.8); A is 0.05-0.15 lower. B and C reach more of the second and third article on inference and comparison questions than A, but their overall evidence recall is within ±0.1 of A+. | A reranker reads question and passage together; graph pipelines can follow shared entities to other articles, but their context also spends budget on graph items. |
| RQ2 | Strict accuracy: A+ 0.55-0.75 overall. No pipeline differs from A+ by more than 0.15 overall; differences show by type: C + meta best on temporal questions, B or C best on inference questions. | Temporal questions turn on dates; inference questions on joining one entity across outlets. |
| RQ3 | C-nochunk is clearly below C (≥ 0.2 lower accuracy). C-free and C differ by 0.1 or less. C + meta is above C on temporal questions (≥ 0.15) and equal elsewhere. | Source text carries most facts; a learned ontology adds little typing beyond what the LLM picks; typed dates support "earlier / later". |
| RQ4 | B uses the most indexing tokens (more than three times C). Indexing all of B takes over an hour. | Entity summaries and community reports on top of extraction. |
| RQ5 | All conditions cite at least one gold chunk in ≥ 70% of their correct answers. On null questions, A and A+ abstain more often than B and C. | Graph contexts contain related but non-answering facts that invite a guess. |

## 5. Dataset card

| Field | Value |
|---|---|
| Source | MultiHop-RAG [1]: Hugging Face `yixuantt/MultiHopRAG`, revision `71ac0d0`, licence ODC-BY (`data/source/multihop-rag/`) |
| Corpus | 150 English news articles (2023; outlets such as TechCrunch, The Verge, Fortune, The Independent; categories technology, sports, entertainment, business, science, health) with title, author, outlet, date, category and URL |
| Questions | 80: inference 20, comparison 20, temporal 20, null 20; answers are mostly yes / no, a person or organisation, or "Insufficient information" |
| Gold evidence | given by the benchmark as evidence facts with their article's metadata; mapped to chunks automatically (section 4.2) |
| Split | no holdout: nothing is tuned |
| Known biases | one news period (late 2023); answers concentrated on a few entities (e.g. Sam Bankman-Fried, Google); queries were generated with an LLM by the benchmark authors |

## 6. Metrics and how to read them

- **Evidence recall in context** (headline, RQ1): for each non-null question, the share of its
  evidence facts whose text reached the generator after the cap. It is pipeline-neutral: it does not
  need a ranking, so graph pipelines are scored on what they actually sent.
- **Complete-evidence rate**: share of non-null questions for which every evidence fact reached the
  generator.
- **MultiHop-RAG retrieval metrics** [1]: Hits@4, Hits@10, MAP@10, MRR@10 on each pipeline's ranked
  chunk list, with the official rule (an evidence fact counts when its text, ignoring whitespace,
  appears in a retrieved chunk). For C-variants the ranking is derived and marked as such.
- **Strict answer accuracy** (headline, RQ2): the "Answer:" line, normalised (lowercase, no
  punctuation), must equal the gold answer for yes / no and null questions, and must contain the gold
  name for entity answers.
- **Official accuracy** [1]: the benchmark's rule, which counts an answer as correct if it shares any
  word with the gold answer. It is lenient and is reported for comparability only.
- **Majority-answer baseline** (added 2026-12-19, before any answer was scored): most comparison and
  temporal answers are yes / no and skewed (comparison: 15 of 20 "Yes"; temporal: 10 "Yes", 6 "no",
  4 other), so always answering "Yes" would score 0.75 on comparison questions. Every per-type
  accuracy is read against this baseline.
- **Abstention on null questions**: share of null questions answered "Insufficient information".
- **Citations** (automatic): *citation rate* = share of answers that cite at least one source ID;
  *valid-citation rate* = share of cited IDs present in the context; *gold-citation rate* = share of
  correct answers whose citations map to a gold chunk.
- **Uncertainty**: Wilson 95% CIs. With 80 questions a CI is about ±0.1 overall and about ±0.2 per
  question type. Pre-specified paired comparisons (exact McNemar, Holm-corrected): A vs A+, A+ vs B,
  A+ vs C, C vs C-free, C vs C-nochunk, C vs C + meta. No other tests.
- **Time and tokens per step**: from the gateway trace.

## 7. How to reproduce

**Repository layout.**

| Path | What |
|---|---|
| `README.md`, `RESEARCH_LOG.md`, `experiment.json` | this report; every decision, run and deviation; design parameters |
| `data/` | frozen subset (questions, articles, chunks, gold mapping, hashes), the cleaned ontology, the MultiHop-RAG source files |
| `src/`, `adapters/` | gateway client and settings; adapters around Microsoft GraphRAG and the authors' KG code |
| `scripts/` | subset, vector pipeline, ontology recovery and cleaning, answering and scoring, analysis, report |
| `prompts/`, `docs/` | the shared generator prompt; figures and the scripts that draw Figures 1-2 |
| `results/` | main study: answers and scores (`raw.jsonl`), statistics, diagnostics, gzipped gateway traces, `report.html`, `explorer.html` |
| `studies/when_to_use_graph/` | follow-up: a small pilot, and in `formal/` the 160 questions, scoring rules, answers, tables, report (`results.md`) and run log |
| `gateway/`, `docker/`, `docker-compose.yml`, `env.sample` | LiteLLM gateway config and trace logger; the five containers; settings template |

**Steps.** All commands run from the repository root, with Docker. First copy `env.sample` to `.env`
and set `LLM_API_BASE`, `LLM_API_KEY` (any OpenAI-compatible provider, e.g. OpenAI or OpenRouter)
and `LITELLM_MASTER_KEY`. Then set the model IDs in `gateway/config.yaml` to ones your provider
serves. With other models the numbers will differ from this run. Jobs run with `--no-deps`, so they
reuse the running gateway instead of recreating it. The published trace is gzipped
(`results/traces.jsonl.gz`); a new run writes a fresh `results/traces.jsonl`. The `work/` folder
(Qdrant data, graphs, GraphRAG output, retrieval records; about 1.2 GB) is not published, so
`analyze.py`, `diagnose.py` and `make_report.py` need the pipeline steps to run first. The
published `results/` hold everything needed to read and check the run: every answer, context and
score (`raw.jsonl`), the statistics, the full gateway trace and the two HTML pages.

```bash
docker compose up -d gateway qdrant
python3 scripts/make_subset.py                                              # frozen subset + hashes
R="docker compose run --rm -T --no-deps"
$R lab      python3 scripts/run_vector.py --reindex                         # A, A+ (index + retrieve)
$R graphrag python3 adapters/run_graphrag.py index                         # B index (~2.6 h)
$R graphrag python3 adapters/run_graphrag.py retrieve                      # B retrieve
$R kg       python3 adapters/learn_ontology.py                             # authors' learner, 10 articles
$R lab      python3 scripts/recover_ontology.py                            # salvage parseable Turtle
$R lab      python3 scripts/clean_ontology.py --src work/ontology/text_ontology_recovered.ttl \
                                              --out data/ontology_clean.ttl
$R kg       python3 -W ignore adapters/run_c.py build C-free
$R kg       python3 -W ignore adapters/run_c.py build C C+meta               # also writes C-nochunk
$R kg       python3 -W ignore adapters/run_c.py retrieve                    # C, C-free, C-nochunk, C+meta
$R lab      python3 scripts/answer_and_score.py                             # 560 answers -> results/raw.jsonl
python3 scripts/analyze.py                                                 # gates, statistics, costs
python3 scripts/diagnose.py                                                # mechanism diagnostics
$R lab      python3 scripts/export_vectors.py                               # PCA for the explorer
python3 scripts/make_report.py                                             # figures, report.html, explorer.html
python3 scripts/pack_traces.py                                             # gzip traces, redact host names
```

In this run the answers were generated in three batches as retrieval finished, then merged and
re-scored with `answer_and_score.py --rescore` (section 10).

## 8. Results

All eight validity gates passed: frozen subset, 60/60 gold mapped, 560/560 rows, provenance, context
cap (maximum 3,000 tokens), clean answers, A far above a random pick of chunks (0.62 vs 0.01
evidence recall), and every one of 16,170 model calls logged (including 80 question embeddings
made afterwards for the explorer's vector-space view). Numbers are for one run; brackets are
Wilson 95% CIs. Generated tables: `results/summary.md`.

### 8.1 Answers (RQ2)

![Strict accuracy](docs/fig3_accuracy.svg)

*Figure 3. Strict answer accuracy, n = 80 per condition, with 95% CIs. The dashed line is the
majority-answer baseline (0.65). Only the two vector pipelines are clearly above it.*

| Condition | Strict | Official | Inference | Comparison | Temporal | Null (abstained) |
|---|---|---|---|---|---|---|
| A | 0.78 [0.67, 0.85] | 0.79 | 0.85 | 0.60 | 0.65 | 1.00 |
| A+ | 0.78 [0.67, 0.85] | 0.78 | 0.90 | 0.65 | 0.55 | 1.00 |
| B | 0.53 [0.42, 0.63] | 0.54 | 0.65 | 0.15 | 0.30 | 1.00 |
| C | 0.66 [0.55, 0.76] | 0.68 | 0.75 | 0.50 | 0.40 | 1.00 |
| C-free | 0.65 [0.54, 0.75] | 0.66 | 0.80 | 0.45 | 0.35 | 1.00 |
| C-nochunk | 0.47 [0.37, 0.58] | 0.49 | 0.85 | 0.00 | 0.05 | 1.00 |
| C + meta | 0.62 [0.52, 0.72] | 0.62 | 0.70 | 0.45 | 0.35 | 1.00 |
| majority answer | 0.65 [0.54, 0.75] | | 0.35 | 0.75 ("yes") | 0.50 ("yes") | 1.00 |

Pre-specified comparisons on strict accuracy (exact McNemar, Holm over 6):

| Pair | Accuracy | Only first right | Only second right | p | p (Holm) |
|---|---|---|---|---|---|
| A vs A+ | 0.78 vs 0.78 | 5 | 5 | p = 1 | p = 1 |
| A+ vs B | 0.78 vs 0.53 | 23 | 3 | p < 0.001 | p < 0.001 |
| A+ vs C | 0.78 vs 0.66 | 11 | 2 | p = 0.02246 | p = 0.08984 |
| C vs C-free | 0.66 vs 0.65 | 7 | 6 | p = 1 | p = 1 |
| C vs C-nochunk | 0.66 vs 0.47 | 18 | 3 | p = 0.00149 | p = 0.007448 |
| C vs C + meta | 0.66 vs 0.62 | 6 | 3 | p = 0.5078 | p = 1 |

### 8.2 Evidence in context (RQ1)

![Retrieval metrics](docs/fig4_retrieval.svg)

*Figure 4. Retrieval on the 60 answerable questions. Left: share of evidence facts that reached the
generator. Middle: share of questions with every fact in context. Right: MRR@10 of each pipeline's
chunk ranking (derived from the selected subgraph for C variants). C-nochunk's context holds no
source text, so its evidence recall is 0 by construction.*

| Condition | Evidence recall in context | All facts in context | Hits@4 | Hits@10 | MAP@10 | MRR@10 |
|---|---|---|---|---|---|---|
| A | 0.62 | 0.37 [0.26, 0.49] | 0.82 | 0.95 | 0.35 | 0.64 |
| A+ | 0.72 | 0.43 [0.32, 0.56] | 0.97 | 0.98 | 0.44 | 0.82 |
| B | 0.28 | 0.03 [0.01, 0.11] | 0.60 | 0.78 | 0.26 | 0.50 |
| C | 0.47 | 0.22 [0.13, 0.34] | 0.53 | 0.85 | 0.21 | 0.43 |
| C-free | 0.47 | 0.17 [0.09, 0.28] | 0.58 | 0.83 | 0.24 | 0.47 |
| C-nochunk | 0.00 | 0.00 [0.00, 0.06] | 0.48 | 0.72 | 0.17 | 0.33 |
| C + meta | 0.42 | 0.15 [0.08, 0.26] | 0.53 | 0.82 | 0.22 | 0.42 |

On "all facts in context" (non-null questions, McNemar, Holm over 6), A+ > B, A+ > C and
C > C-nochunk at Holm p ≤ 0.002. A vs A+, C vs C-free and C vs C + meta are not significant.

### 8.3 Per question type

![Accuracy by type](docs/fig5_types.svg)

*Figure 5. Strict accuracy by question type (20 questions per cell, CI about ±0.2). On comparison
questions no pipeline reaches the 0.75 of always answering "yes". C-nochunk answers inference
questions well (0.85) but almost no comparison or temporal questions. Those need the outlet's
claim and the date, which its triples do not carry.*

### 8.4 Citations and abstention (RQ5)

Every condition gave a valid citation in every answer. Among correct non-null answers, the share
citing a gold chunk was A 0.88, A+ 0.95, B 0.91, C 0.88, C-free 0.91, C-nochunk 0.83 and
C + meta 0.93. Every condition answered "Insufficient information" on all 20 null questions. The
graph pipelines also said it on many answerable questions: B 0.52, C-nochunk 0.62, C + meta 0.40,
C 0.33, C-free 0.33, against 0.18 for A and A+.

### 8.5 Cost (RQ4)

| | Indexing LLM tokens (prompt + completion) | Indexing wall time | Median retrieval per question | Median generation per question |
|---|---|---|---|---|
| A / A+ | 0.46M embedding tokens | 1 min | 0.61 s / 1.57 s | 1.30 s / 1.29 s |
| B | 26.3M (+ 2.7M embedding) | 2.6 h | 0.97 s | 1.53 s |
| C (shared by C-nochunk, C + meta) | 5.9M extraction + 12.8M ontology learning | 25 min + 59 min | 4.83 s | 1.58 s |
| C-free | 5.5M | 32 min | 4.97 s | 1.39 s |

The C variants also embed all ~17,000 graph nodes once per graph (about 0.63M tokens, 7-13 min).
Reasoning tokens are included in completion tokens: 3.3M for B and 1.2M for C extraction.
Extraction failed on 16 of 813 chunks for C and 5 for C-free: the output hit the 16,384-token limit
three times. Gold evidence affected: d026#1 in C (m07, m30, m52) and d138#0 in C-free (m34).

### 8.6 Expected vs observed

| RQ | Prediction (section 4.7) | Observed | Held? |
|---|---|---|---|
| RQ1 | A+ highest evidence recall (0.6-0.8), A 0.05-0.15 lower | A+ 0.72, A 0.62 | yes |
| RQ1 | B and C reach more 2nd/3rd articles than A on inference + comparison | articles with evidence: A 1.50, A+ 1.82, B 0.57, C 1.18 | no (opposite) |
| RQ1 | B, C within ±0.1 of A+ | B 0.28, C 0.47 vs 0.72 | no |
| RQ2 | A+ strict 0.55-0.75 | 0.78 | slightly above |
| RQ2 | no pipeline more than 0.15 below A+ | B -0.25, C-nochunk -0.30; not more than 0.15: C + meta -0.15, C -0.11 | no (B, C-nochunk) |
| RQ2 | C + meta best on temporal; B or C best on inference | temporal: A 0.65 best; inference: A+ 0.90 best | no |
| RQ3 | C-nochunk ≥ 0.2 below C | -0.19 (Holm p 0.007) | direction yes, size just under |
| RQ3 | C-free and C within 0.1 | 0.65 vs 0.66 | yes |
| RQ3 | C + meta ≥ 0.15 above C on temporal | 0.35 vs 0.40 | no |
| RQ4 | B most indexing tokens, > 3× C | 4.4× C's extraction; 1.4× if C's ontology learning is counted | yes / no |
| RQ4 | B indexing > 1 h | 2.6 h | yes |
| RQ5 | ≥ 70% of correct answers cite a gold chunk | 0.83-0.95 | yes |
| RQ5 | A, A+ abstain more on null than B, C | all 1.00; graph pipelines abstain more on answerable questions | no |

## 9. Discussion: why the ontology pipeline did not win

We expected the graph pipelines, and the ontology one in particular, to help most when evidence is
spread over several articles. They did not. The diagnostics below (`scripts/diagnose.py` →
`results/diagnostics.json`) point to four mechanisms. Each one is measured, but this study does not
test them causally.

![Where the graph context goes](docs/fig6_context.svg)

*Figure 6. What the generator received for the answerable questions, as shares of all context
characters. C, C-free and C + meta spend almost all of the budget on chunk text, but a large part of
it repeats a chunk already shown (30% of all characters for C and C-free, 35% for C + meta).
C-nochunk has no chunk text. GraphRAG (B) spends about half on graph items such as entities and
community reports.*

**1. The questions already name the bridge.** All 60 answerable questions name at least one gold
outlet and 59 name all of them. Each clause paraphrases one article ("the TechCrunch article
suggests that Google ..."), and the bridge entity (Google, Sam Bankman-Fried) is written in the
question. With the `[outlet | date | category | title]` header on every chunk, each hop is a
direct passage lookup. A cross-encoder that reads question and passage together does this best:
A+ put a gold chunk in the context for every answerable question. Graphs help to *find* a bridge that the
question does not state. These questions do not need that.

**2. The ontology never reaches retrieval or the context.** C's retrieval, the authors' code, compares
the question with node text: entity names and full chunk texts. Node types are not used and are
not printed into the context. In C, 97% of the context characters are chunk text, so the
ontology can only change which entity nodes link the chunks. C and C-free therefore receive almost
the same kind of context: 3.9 distinct chunks each, and a gold chunk in context for 0.75 vs 0.83 of
questions. They also score the same (0.66 vs 0.65). Constraining extraction to the ontology worked
(100% of types conform), but nothing downstream read the types.

**3. C is vector retrieval with a smaller budget.** 62% of C's top-50 seed nodes are chunk nodes,
embedded with the same bge-m3 model as A, and 86% of the chunks in C's context are also in A's
top 10. A chunk enters the context only as a `chunk -- CONTAINS_ENTITY -- entity` line. The same
chunk text is therefore repeated for each linked entity: 1.7 of the 5.6 chunk lines per question are
repeats (30%). C's context held 3.9 distinct chunks against 6.5 for A+. PCST had a gold chunk in
the subgraph for 98% of questions, but it reached the context for only 75%, against 100% for A+.

**4. Cross-article links are few and generic.** Only 9.8% of C's 16,607 entities occur in two or
more articles. The most connected ones are category-like or very common: Technology (50 articles),
Sports (47), United States (42), Google (28), Techcrunch (27). In C's contexts, one entity carries
about a third of the chunk lines. On inference and comparison questions the context held evidence
from 1.82 articles on average for A+, 1.18 for C and 0.57 for B.

**C + meta and B.** The typed Article, Outlet and Date nodes were used as graph nodes, not as
filters. Each Article node adds an `Article -- hasChunk -- chunk` edge, which is one more way for
the same chunk text to enter the context. Repeats rose to 2.0 of 5.6 chunk lines, distinct chunks
fell to 3.6, and a gold chunk was in context for 0.68 of questions (C: 0.75).
GraphRAG's local search fills its budget with entity descriptions, relationships and community
reports, and keeps only a few source units. Most of its misses (31 of 38) were "Insufficient
information" with facts missing.

**When might an ontology help?** These are hypotheses, not tested on the 80 questions. The follow-up near
the top tried hidden links, lists, and a date and outlet filter for vector retrieval, but not an
ontology whose types are used for retrieval:
- questions that do not name the source or the bridge entity;
- retrieval that uses the types and metadata, for example as filters on dates or outlets;
- a graph context that shows each chunk once, plus its typed relations;
- questions that aggregate over typed entities.

## 10. Error analysis and improvements

Every strict miss is classified in `results/error_causes.json` by answer kind and by how much of its
evidence was in context:

| Condition | Misses | Abstained, no fact in context | Abstained, some facts | Abstained, all facts | Wrong answer, some or no facts | Wrong answer, all facts |
|---|---|---|---|---|---|---|
| A | 18 | 3 | 8 | 0 | 4 | 3 |
| A+ | 18 | 0 | 8 | 3 | 3 | 4 |
| B | 38 | 20 | 11 | 0 | 7 | 0 |
| C | 27 | 12 | 7 | 1 | 5 | 2 |
| C-free | 28 | 8 | 11 | 1 | 6 | 2 |
| C-nochunk | 42 | 37 | 0 | 0 | 5 | 0 |
| C + meta | 30 | 16 | 7 | 1 | 6 | 0 |

**Why not 100%.** Most misses are retrieval-limited abstentions: the generator followed the prompt
and declined when a fact was missing. Confident wrong answers with every fact present are rare
(at most 4 per condition); they are comparison and temporal questions about whether two reports
agree. For A+, 7 of 18 misses still had all facts in context, so the remaining errors are partly
reasoning, not retrieval. The 3,000-token cap holds about 6 chunks, while a question needs 2-5 gold
chunks, so "all facts in context" stays below 0.45 for every pipeline.

**How to improve** (not tested on these questions; the follow-up tried a date and outlet filter):
- de-duplicate chunk text in C's context;
- seed C with the reranker's top chunks, then add their graph neighbours;
- use dates and outlets as retrieval filters;
- raise the cap, or decompose the question into one sub-query per article.

**Scorer notes.**
- The authors' `format_graph_context` JSON-escapes chunk text (`\u2019`, `\n`). The first
  evidence-in-context check therefore undercounted the C variants (0.19 instead of 0.46). This was
  fixed before any analysis by decoding the escapes; generated answers were not affected.
- **Correction (2026-12-25, after publishing).** The authors' builder also saves every straight
  double quote in chunk text as an apostrophe. The check compared text exactly, so one fact of m03
  and one of m39 counted as "not in context" for C, C-free and C + meta although their text was
  sent. The check now treats the two characters as the same, for every condition. The stored
  answers were re-scored; no answer was regenerated. Evidence recall: C 0.456 → 0.469, C-free
  0.453 → 0.467, C + meta 0.403 → 0.417. All facts in context: C 0.20 → 0.22, C-free 0.15 → 0.17,
  C + meta 0.13 → 0.15. Articles with evidence on inference and comparison questions: C 1.125 →
  1.175, C-free 1.175 → 1.225, C + meta 1.050 → 1.100; evidence from two or more articles: C
  0.350 → 0.400, C-free 0.350 → 0.375, C + meta 0.325 → 0.375. Two Holm p-values on "all facts in
  context" also moved: A+ vs C 0.0006 → 0.0012 and C vs C-nochunk 0.0020 → 0.0012; neither crosses
  0.05. One wrong answer of C-free moved from "no fact" to "some facts" in
  `results/error_causes.json`. Accuracy and the other conditions did not change.
- Strict and official scoring disagree on 9 of 560 answers. Seven are m03, where "Everton" does
  not equal the gold "Everton Football Club" under strict scoring. That affects every condition
  alike.

## 11. Limitations

- **Subset.** 80 of 2,556 questions and 150 of 609 articles; per-type results rest on 20 questions
  (CI about ±0.2).
- **One run** at temperature 0; nondeterminism not measured.
- **Shared generator, prompt and cap.** B and C do not answer with their own prompts. The
  3,000-token cap is tighter for graph contexts that repeat text.
- **Ontology.** Learned from 10 articles (7% of the corpus) by the authors' learner, and salvaged
  from invalid Turtle (section 4.4). It has 1,395 classes and 2,264 properties, far more than a
  curated news ontology would have.
- **The authors' code was designed for one document.** We used its retrieval unchanged. A
  cross-document variant (type-aware seeding, de-duplicated context) might behave differently.
- **Evidence recall is text containment.** It cannot credit paraphrased facts in GraphRAG's entity
  descriptions or in C-nochunk's triples. Answer accuracy is the measure that is fair to them, and
  it agrees in direction.
- **Extraction failures.** 16 chunks in C and 5 in C-free had no extracted entities. Their chunk
  nodes remain in the graph. Gold evidence affected: d026#1 in C (m07, m30, m52) and d138#0 in
  C-free (m34).
- **Benchmark questions** were generated by an LLM, name their sources, and concentrate on a few
  entities. Our conclusions are about this kind of question.
- **One model family** per role.

## 12. Conclusion

On MultiHop-RAG questions that name their sources, cross-document RAG was served best by plain
vector retrieval. A reranker improved the ranking but not the answers. GraphRAG local search and the
ontology-guided knowledge graph answered fewer questions. The learned ontology changed only the
labels of extracted entities, which retrieval did not use, so the result was the same with or
without it. C depended on its source-text chunks: without them it lost 18 of its 33 correct answers
to answerable questions and gained 3. This was not tested for GraphRAG. Before concluding that
ontologies do not help cross-document RAG, test them on questions that hide the bridge, with
retrieval that uses the types. The follow-up near the top did the first part: on 40 questions that
hide the bridge, neither vector nor graph retrieval did well. Retrieval that uses the types is still
untested.

## References

1. Y. Tang, Y. Yang. *MultiHop-RAG: Benchmarking Retrieval-Augmented Generation for Multi-Hop Queries.* COLM 2024. arXiv:2401.15391. https://arxiv.org/abs/2401.15391
2. H. Han, L. Ma, Y. Wang, H. Shomer, et al. *RAG vs. GraphRAG: A Systematic Evaluation and Key Insights.* arXiv:2502.11371, 2025. https://arxiv.org/abs/2502.11371
3. Z. Xiang, C. Wu, Q. Zhang, S. Chen, et al. *When to use Graphs in RAG: A Comprehensive Analysis for Graph Retrieval-Augmented Generation.* arXiv:2506.05690, 2025. https://arxiv.org/abs/2506.05690
4. B. J. Gutiérrez, Y. Shu, Y. Gu, M. Yasunaga, et al. *HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models.* arXiv:2405.14831, 2024. https://arxiv.org/abs/2405.14831
5. D. Edge, H. Trinh, N. Cheng, et al. *From Local to Global: A Graph RAG Approach to Query-Focused Summarization.* arXiv:2404.16130, 2024; Microsoft `graphrag` 3.3.0. https://microsoft.github.io/graphrag/
6. T. da Cruz, B. Tavares, F. Belo. *Ontology Learning and Knowledge Graph Construction: A Comparison of Approaches and Their Impact on RAG Performance.* arXiv:2511.05991, 2025; code `tiagocrz/KGs_for_Vertical_AI` @ `a1d324d` (MIT). https://arxiv.org/abs/2511.05991
7. K. Sharma, P. Kumar, Y. Li. *OG-RAG: Ontology-grounded retrieval-augmented generation for large language models.* EMNLP 2025. https://aclanthology.org/2025.emnlp-main.1674/
8. J. Chen, S. Xiao, P. Zhang, et al. *M3-Embedding (bge-m3).* arXiv:2402.03216, 2024. https://arxiv.org/abs/2402.03216
9. BerriAI. *LiteLLM* proxy v1.114.2. https://github.com/BerriAI/litellm

## License

- **Code and text of this study** (scripts, README, report, figures): MIT License, © 2026
  MinKuanIsHere. See `LICENSE`.
- **MultiHop-RAG data** (`data/`, and the article text inside `results/` and the explorer): ODC-BY,
  from Y. Tang and Y. Yang [1]. The news articles are third-party content collected by the dataset
  authors; they are redistributed unchanged as an evaluation corpus. See
  `data/source/multihop-rag/NOTICE.md`.
- **Third-party code run, not included:** the knowledge-graph code of [6]
  (`tiagocrz/KGs_for_Vertical_AI`, MIT), installed in the `kg` container at build time; Microsoft
  `graphrag` (MIT); LiteLLM (MIT); Qdrant (Apache-2.0).
