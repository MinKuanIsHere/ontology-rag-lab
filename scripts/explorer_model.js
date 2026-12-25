/* Turns the recorded data of one question x condition into nodes and links. No DOM access, so
   scripts/test_explorer.py can run it in Node. scripts/make_report.py inlines it in explorer.html.

   Every link carries what the records hold about it: `src` (source chunk ids), `score` (with `rank`
   where there is one) and `nr`, a sentence saying what is not recorded. Nothing is inferred.
   `ctx` = its item was sent to the generator. `core` = part of the first, short view. */

const CORE_LINES = 12;  // C-nochunk sends about 100 lines per question; the first view shows this many
const CORE_SOURCES = 3; // source chunks per GraphRAG entity or per relation in the first view

// scripts/answer_and_score.py build_context is the only step that leaves out a retrieved item
const LIMIT = "it did not fit in what was left of the 3,000-token limit. A smaller";
const NOT_SENT = `Not sent: when its turn came, ${LIMIT} item further down can still fit.`;
const NO_LINE_SENT = `None of its lines was sent: when the turn of each one came, ${LIMIT} line further down can still fit.`;
// GraphRAG 3.3.0 local search with this study's settings (adapters/run_graphrag.py)
const GRAPHRAG_BUILD = "The LLM was given four entity types: organization, person, geo and event. Mentions with the same name and type were merged. If one name got several types, only the first entry was kept, so its source list can be incomplete.";
const NOT_KEPT = "GraphRAG did not keep it: it takes the candidates in order and stops at the first one that does not fit in its 1,500 tokens for chunk text. This chunk was that one, or came after it.";
const RELATION_ONLY = "Its text is not among the text units GraphRAG kept; whether it was a candidate is not recorded.";
const REPORT_PICK = "GraphRAG took the communities of the matched entities, ordered by how many matched entities they contain, then by rank. Reports are not compared with the question.";
const ORPHAN_WHY = "The description of the entity that did lead there did not fit in the tokens reserved for entities.";

const META_RELS = new Set(["publishedBy", "publishedOn", "inCategory", "hasChunk"]);

const shorten = (s, n) => s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s;
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const isVector = c => c === "A" || c === "A+";
const chunkArticle = (D, cid) => D.articles[cid.split("#")[0]];

function verdictOf(row, q) {
  if (row.strict) return { key: "ok", mark: "✓", word: q.type === "null" ? "correct (abstained)" : "correct" };
  if (row.abstained && q.type !== "null") return { key: "ab", mark: "∅", word: "abstained" };
  return { key: "no", mark: "✗", word: "wrong" };
}

function evidenceCount(row) {
  const f = row.facts_reached || [];
  return { got: f.filter(Boolean).length, of: f.length };
}

function parseGraphragItem(it) {
  if (it.id.startsWith("ent")) return { kind: "entity", name: /^entity: ([\s\S]*?) \| description: /.exec(it.t)[1] };
  if (it.id.startsWith("rep")) return { kind: "report", name: /^title: ([\s\S]*?) \| content: /.exec(it.t)[1] };
  const m = /^source: ([\s\S]*?) \| target: ([\s\S]*?) \| description: /.exec(it.t);
  return { kind: "relation", from: m[1], to: m[2] };
}

function collector() {
  const nodes = new Map(), links = [];
  return {
    nodes, links,
    node(id, props) {
      if (!nodes.has(id)) nodes.set(id, { id, ctx: false, gold: false, core: false, ...props });
      return nodes.get(id);
    },
    link(a, b, props) {
      links.push({ a, b, src: [], ctx: false, core: false, ...props });
    },
    done() {
      for (const l of links) l.core = l.core && nodes.get(l.a).core && nodes.get(l.b).core;
      return { nodes: [...nodes.values()], links };
    },
  };
}

function chunkNode(D, g, cid, gold, props) {
  const a = chunkArticle(D, cid);
  return g.node("k:" + cid, {
    lane: "chunk", kind: "chunk", chunk: cid, label: cid, full: D.chunks[cid].t, src: [cid],
    gold: gold.has(cid), outlet: a.o, title: a.t, ...props,
  });
}

/* ---- the graph that each condition recorded ------------------------------------------------ */

function graphVector(D, c, row, gold, g) {
  for (const [cid, rank, cos, cosRank, rerank, used] of row.vec) {
    const doc = cid.split("#")[0], a = D.articles[doc], core = Boolean(used) || gold.has(cid);
    chunkNode(D, g, cid, gold, { ctx: Boolean(used), core, rank, cos, cosRank, rerank });
    const n = g.node("a:" + doc, { lane: "graph", kind: "article", label: `${a.o}: ${a.t}`, full: `${a.t} (${a.o}, ${a.d})`, doc });
    n.core = n.core || core;
    n.ctx = n.ctx || Boolean(used);
    g.link("a:" + doc, "k:" + cid, { kind: "article", src: [cid], ctx: Boolean(used), core });
  }
  return { title: "Document view: retrieved chunks grouped by article (not a knowledge graph)" };
}

function graphGraphrag(D, row, gold, g) {
  const items = row.items.map(it => ({ it, p: /^(ent|rel|rep)/.test(it.id) ? parseGraphragItem(it) : null }));
  const byName = new Map(), led = new Set(items.filter(x => x.p?.kind === "entity").flatMap(x => x.it.s));
  for (const { it, p } of items) if (!p) chunkNode(D, g, it.id, gold, { ctx: it.u, core: true, item: it.id, state: led.has(it.id) ? "kept" : "orphan" });
  const kept = new Set([...g.nodes.values()].map(n => n.chunk));
  // kept text first, then gold, then the recorded order
  const ordered = src => src.slice().sort((x, y) => (kept.has(y) - kept.has(x)) || (gold.has(y) - gold.has(x)));
  for (const { it, p } of items) {
    if (p?.kind === "entity") {
      byName.set(p.name, "i:" + it.id);
      g.node("i:" + it.id, { lane: "graph", kind: "entity", label: p.name, full: it.t, src: it.s, ctx: it.u, core: true, item: it.id });
      ordered(it.s).forEach((cid, i) => {
        const core = i < CORE_SOURCES || kept.has(cid) || gold.has(cid), n = chunkNode(D, g, cid, gold, { state: "candidate" });
        n.core = n.core || core;
        g.link("i:" + it.id, "k:" + cid, { kind: "extracted", src: [cid], ctx: n.ctx, core, item: it.id, state: n.state });
      });
    } else if (p?.kind === "report") {
      g.node("i:" + it.id, { lane: "graph", kind: "report", label: p.name, full: it.t, ctx: it.u, core: true, item: it.id });
    }
  }
  for (const { it, p } of items) {
    if (p?.kind !== "relation") continue;
    const ends = [p.from, p.to].map(name => {
      if (byName.has(name)) return byName.get(name);
      g.node("n:" + name, { lane: "graph", kind: "endpoint", label: name, full: name, ctx: it.u, core: true, item: it.id });
      return "n:" + name;
    });
    g.link(ends[0], ends[1], { kind: "relation", rel: it.id, src: it.s, ctx: it.u, core: true, item: it.id, full: it.t });
  }
  return { title: "GraphRAG graph (B)", about: `Knowledge graph built by GraphRAG. ${GRAPHRAG_BUILD} The question is compared only with entity descriptions; the source chunks of the matched entities then become candidates for 1,500 tokens of chunk text.` };
}

function graphOntology(D, c, row, gold, g) {
  const table = D.kg[c], sent = new Map(row.items.filter(it => it.u).map((it, i) => [Number(it.id.slice(1)) - 1, i]));
  const cited = new Set(row.citations_valid);
  const isCited = i => cited.has("e" + (i + 1)), citedLines = [...sent.keys()].filter(isCited).length;
  // every cited line, then the first lines sent, up to the limit
  const first = new Set([...sent.keys()].sort((x, y) => isCited(y) - isCited(x) || sent.get(x) - sent.get(y)).slice(0, Math.max(CORE_LINES, citedLines)));
  const ids = new Map();
  for (const [nid, sim] of row.graph.n) {
    const [attr, type, src, chunk, meta] = table[nid];
    if (chunk != null) {
      const cid = D.chunk_ids[chunk];
      ids.set(nid, "k:" + cid);
      chunkNode(D, g, cid, gold, { sim, core: gold.has(cid), state: "node" });
    } else {
      ids.set(nid, "e:" + nid);
      g.node("e:" + nid, { lane: "graph", kind: meta ? "meta" : "entity", label: attr, full: attr, type, sim, src: src.map(i => D.chunk_ids[i]) });
    }
  }
  row.graph.e.forEach(([u, rel, v, src], i) => {
    const a = g.nodes.get(ids.get(u)), b = g.nodes.get(ids.get(v)), ctx = sent.has(i), core = first.has(i);
    for (const n of [a, b]) { n.core = n.core || core; n.ctx = n.ctx || ctx; }
    const kind = rel === "CONTAINS_ENTITY" ? "contains" : META_RELS.has(rel) && (a.kind === "meta" || b.kind === "meta") ? "metadata" : "relation";
    g.link(a.id, b.id, {
      kind, rel, src: src.map(k => D.chunk_ids[k]), ctx, core, item: "e" + (i + 1),
      nr: src.length ? null : "The source chunk of this relation is not recorded.",
    });
  });
  // a gold chunk with no sent line still shows one of its links, to a node already on view if there is one
  for (const n of [...g.nodes.values()]) {
    if (n.kind !== "chunk" || !n.gold || g.links.some(l => l.core && (l.a === n.id || l.b === n.id))) continue;
    const own = g.links.filter(l => l.a === n.id || l.b === n.id), other = l => g.nodes.get(l.a === n.id ? l.b : l.a);
    const pick = own.find(l => other(l).core) || own[0];
    pick.core = other(pick).core = true;
  }
  const how = {
    "C": "the LLM extracted entities and relations with types from the ontology. Chunk nodes hold the text.",
    "C-free": "the LLM extracted entities and relations and chose the types freely, without an ontology. Chunk nodes hold the text.",
    "C-nochunk": "C's extraction with the ontology types, without chunk nodes.",
    "C+meta": "C's graph plus article, outlet, date and category nodes built from data fields.",
  }[c];
  return { title: c === "C-free" ? "Knowledge graph without ontology (C-free)" : `Ontology knowledge graph (${c})`, about: `Knowledge graph: ${how} Shown is the subgraph selected for this question.` };
}

function recordedGraph(D, c, qid) {
  const row = D.rows[c + "|" + qid], gold = new Set(D.questions.find(q => q.id === qid).gold), g = collector();
  const info = isVector(c) ? graphVector(D, c, row, gold, g) : c === "B" ? graphGraphrag(D, row, gold, g) : graphOntology(D, c, row, gold, g);
  return { ...info, ...g.done() };
}

/* The node graph. For B it holds entity and relationship items and their source chunks only:
   community reports and text units without a retrieved entity appear in the path view. */
function buildGraph(D, c, qid) {
  const g = recordedGraph(D, c, qid);
  if (c !== "B") return g;
  const orphans = g.nodes.filter(n => n.state === "orphan").length;
  const note = orphans ? `GraphRAG also kept ${plural(orphans, "text unit")} not drawn here: no recorded entity leads to ${orphans === 1 ? "it" : "them"}. ${ORPHAN_WHY}` : "";
  return { ...g, note, nodes: g.nodes.filter(n => n.kind !== "report" && n.state !== "orphan") };
}

/* The introduction above the two graphs; c is the condition of the right-hand graph. */
function graphIntro(D, c) {
  const failed = D.failed[c].length;
  return `GraphRAG and ${c === "C-free" ? "the pipeline without an ontology (C-free)" : "the ontology pipeline"} each extracted their own entities and relations from the same ${D.chunk_ids.length} chunks. `
    + "An entity with the same name in both was extracted twice, once by each pipeline. "
    + `Extraction failed on ${failed} of the ${D.chunk_ids.length} chunks for ${c === "C-free" || c === "C" ? c : `C, whose extraction ${c} reuses`}, so no entity links to them`
    + (c === "C+meta" ? "; in C+meta they can still be reached through their article." : ".")
    + " Both graphs are shown here whichever condition is selected.";
}

function graphCounts(g) {
  const count = (xs, ...kinds) => xs.filter(x => kinds.includes(x.kind)).length;
  return {
    articles: count(g.nodes, "article"), entities: count(g.nodes, "entity", "endpoint"), metadata: count(g.nodes, "meta"),
    chunks: count(g.nodes, "chunk"), relations: count(g.links, "relation"), sourceLinks: count(g.links, "extracted", "contains"),
    metadataLinks: count(g.links, "metadata"),
  };
}

/* ---- the path: question -> chunks -> graph -> types -> context -> answer; in B, graph -> chunks -- */

function laneNotes(c) {
  if (isVector(c)) return {
    chunk: { title: "Chunks", note: c === "A" ? "Ranked by vector similarity." : "Top 20 by vector similarity, then reranked." },
    graph: { title: "Graph entities", note: `${c} does not use a graph.` },
    type: { title: "Ontology types", note: `${c} does not use an ontology.` },
  };
  if (c === "B") return {
    chunk: { title: "Chunks", note: "Source chunks of the matched entities are the candidates. GraphRAG keeps them in order and stops at the first one that does not fit in 1,500 tokens. What it drops is not in its record; the candidates here come from the entities' source lists." },
    graph: { title: "Graph entities", note: "GraphRAG compares the question only with entity descriptions. Relationships and community reports follow from the matched entities." },
    type: { title: "Ontology types", note: "B does not use an ontology. Any entity type GraphRAG assigned is not recorded in the retrieval data." },
  };
  const read = "Types were not read at retrieval time and were not sent to the generator.";
  return {
    chunk: { title: "Chunks", note: c === "C-nochunk" ? "C-nochunk does not use chunk nodes. These are the chunks its relations were extracted from; their text was not sent." : "Chunk nodes in the selected subgraph, and source chunks of its relations." },
    graph: { title: "Graph entities", note: "Entities in the selected subgraph." },
    type: c === "C-free" ? { title: "Types (no ontology)", note: "C-free does not use an ontology: the LLM chose these types freely. " + read }
      : c === "C+meta" ? { title: "Ontology types", note: "Extracted entities have ontology types. Metadata nodes have fixed types and come from data fields. " + read }
        : { title: "Ontology types", note: "Chosen from the ontology during extraction. " + read },
  };
}

function buildPath(D, c, qid) {
  const row = D.rows[c + "|" + qid], q = D.questions.find(x => x.id === qid), gold = new Set(q.gold);
  const base = recordedGraph(D, c, qid), g = collector();
  for (const n of base.nodes) if (n.kind !== "article") g.nodes.set(n.id, n);
  for (const l of base.links) if (l.kind !== "article") g.links.push(l);
  g.node("q", { lane: "question", kind: "question", label: qid, full: q.q, core: true });

  // chunks that a sent relation was extracted from; GraphRAG entity items already show their own sources
  for (const l of base.links) {
    if (l.kind !== "relation" || !l.ctx) continue;
    const ends = [...new Set([l.a, l.b])].filter(e => c !== "B" || g.nodes.get(e).kind === "endpoint");
    const order = l.src.slice().sort((x, y) => gold.has(y) - gold.has(x));
    if (ends.length) order.forEach((cid, i) => {
      const n = chunkNode(D, g, cid, gold, { state: "source" }), core = l.core && (i < CORE_SOURCES || gold.has(cid));
      n.core = n.core || core;
      for (const e of ends) g.link(n.id, e, { kind: "relsource", rel: l.rel, src: [cid], ctx: true, core, item: l.item, state: n.state });
    });
  }

  // the short view holds every gold chunk, also when its relation is not among the lines shown
  for (const n of [...g.nodes.values()]) {
    if (n.core || !n.gold || n.state !== "source") continue;
    const own = g.links.filter(l => l.a === n.id), pick = own.find(l => g.nodes.get(l.b).core) || own[0];
    n.core = pick.core = g.nodes.get(pick.b).core = true;
  }

  // a gold chunk that extraction kept out of the graph has no link; its box says why
  if (c.startsWith("C")) for (const cid of gold) {
    if (D.failed[c].includes(cid) && !g.nodes.has("k:" + cid)) chunkNode(D, g, cid, gold, { state: "failed", core: true });
  }

  // question -> what it was compared with; GraphRAG reaches chunks through entities
  for (const n of [...g.nodes.values()]) {
    if (n.kind === "question" || n.kind === "endpoint" || n.state === "source" || n.state === "failed") continue;
    if (isVector(c)) g.link("q", n.id, { kind: "score", score: n.rerank ?? n.cos, rank: n.rank, ctx: n.ctx, core: true });
    else if (c !== "B") g.link("q", n.id, { kind: "score", score: n.sim, ctx: n.ctx, core: true });
    else if (n.kind === "entity") g.link("q", n.id, { kind: "matched", nr: "The similarity is not recorded.", ctx: n.ctx, core: true });
    else if (n.kind === "report") g.link("q", n.id, { kind: "report", nr: "Which matched entities belong to it is not recorded in the retrieval data.", ctx: n.ctx, core: true });
    else if (n.state === "orphan") g.link("q", n.id, { kind: "orphan", nr: "That entity is not recorded.", ctx: n.ctx, core: true });
  }

  // entity -> type
  for (const n of [...g.nodes.values()]) {
    if (n.lane !== "graph" || !n.type) continue;
    const id = (n.kind === "meta" ? "tm:" : "t:") + n.type;
    const t = g.node(id, { lane: "type", kind: n.kind === "meta" ? "metatype" : "type", label: n.type, full: n.type });
    t.core = t.core || n.core;
    g.link(n.id, id, {
      kind: "type", src: n.src, core: n.core,
      nr: n.src.length ? null : "The source chunk of this entity is not recorded.",
    });
  }

  // what was sent -> context line -> answer
  const cited = new Set(row.citations_valid), used = row.items.filter(it => it.u), repeats = {};
  const lineOf = new Map(base.links.filter(l => l.item).map(l => [l.item, l]));
  g.node("ans", { lane: "answer", kind: "answer", label: row.al || "no answer line", full: row.answer, core: true, ...verdictOf(row, q) });
  used.forEach((it, i) => {
    const line = c.startsWith("C") ? lineOf.get(it.id) : null;
    const from = line ? [line.a, line.b] : D.chunks[it.id] ? ["k:" + it.id]
      : it.id.startsWith("rel") ? [lineOf.get(it.id).a, lineOf.get(it.id).b] : ["i:" + it.id];
    const text = it.ck != null ? D.chunk_ids[it.ck] : D.chunks[it.id] ? it.id : null;
    if (text) repeats[text] = (repeats[text] || 0) + 1;
    const ends = [...new Set(from)].map(id => g.nodes.get(id));
    const core = line ? line.core : true;
    const src = text ? [text] : line ? line.src : it.s;
    const n = g.node("c:" + it.id, {
      lane: "context", kind: "context", item: it.id, pos: i + 1, of: used.length, text, repeat: text ? repeats[text] : 0,
      label: ends.map(e => e.label).join(" → "), rel: line?.rel, src, ctx: true, core, cited: cited.has(it.id),
      gold: text != null && gold.has(text), goldSource: text == null && src.some(x => gold.has(x)),
    });
    const nr = src.length ? null : "The source chunks of this item are not recorded.";
    for (const e of ends) g.link(e.id, n.id, { kind: "sent", src, nr, ctx: true, core, item: it.id });
    if (n.cited) g.link(n.id, "ans", { kind: "cited", src, nr, ctx: true, core, item: it.id });
  });
  return { ...g.done(), lanes: laneNotes(c) };
}

/* What the path view explains first: gold evidence that was missed, then gold evidence that was sent,
   then the first retrieved item. */
function openingTarget(model, nodes, links) {
  const byId = new Map(nodes.map(n => [n.id, n])), kinds = ["score", "extracted", "orphan", "relsource"];
  const onGold = links.filter(l => kinds.includes(l.kind)).map(l => ({ l, n: [l.b, l.a].map(id => byId.get(id)).find(n => n.kind === "chunk" && n.gold) }))
    .filter(x => x.n).sort((x, y) => kinds.indexOf(x.l.kind) - kinds.indexOf(y.l.kind));
  const missed = onGold.find(x => !x.n.ctx), failed = nodes.find(n => n.state === "failed");
  if (missed) return { link: missed.l };
  if (failed) return { node: failed };
  return { link: onGold[0]?.l || links.find(l => l.a === "q") || links[0] };
}

/* ---- plain-text explanations---------------------------------------------------------------- */

const list = (xs, n = 6) => xs.slice(0, n).join(", ") + (xs.length > n ? ` and ${xs.length - n} more` : "");

/* Why a chunk whose extraction failed is, or is not, in this graph; empty for every other chunk. */
function failedNote(D, c, cid) {
  if (!c.startsWith("C") || !D.failed[c].includes(cid)) return "";
  if (c === "C+meta") return "Extraction failed for this chunk, so no entity links to it. Only its article node links to it.";
  if (c === "C-nochunk") return "Extraction failed for this chunk, so no entity or relation from it is in this graph.";
  return "Extraction failed for this chunk, so no entity links to it and it could not join the connected subgraph.";
}

/* What happened to a chunk, in a few words: the tag on its box and the gold status line. */
function chunkStatus(c, n) {
  if (n.state === "failed") return "extraction failed";
  if (n.state === "candidate") return "candidate, not kept";
  if (n.state === "source") return "source only";
  return n.ctx ? "sent" : "not sent";
}

function goldStatus(D, c, nodes, cid) {
  const n = nodes.find(x => x.lane === "chunk" && x.chunk === cid), failed = failedNote(D, c, cid);
  if (n?.state === "failed") return failed;
  const line = !n ? (c === "B" ? "not a source of any recorded entity or relationship" : c === "C-nochunk" ? "not a source of any relation that was sent" : "not in the selected subgraph")
    : n.state === "candidate" ? "candidate, not kept by GraphRAG"
      : n.state === "source" ? (c === "B" ? "linked only through a relationship; not among the text units GraphRAG kept" : "source of a relation that was sent; its text was not sent")
        : n.ctx ? "text sent" : "retrieved, not sent (3,000-token limit)";
  return failed ? `${line}. ${failed}` : line;
}

/* The recorded evidence check compares exact text; see quote_only_misses in make_report.py. */
const factNote = (row, i) => row.quote_misses?.includes(i)
  ? "The text of this fact was sent. The recorded check missed it only because the graph stores double quotation marks as single ones."
  : "";

function explainNode(D, c, n) {
  const sent = n.ctx ? "" : ` ${c.startsWith("C") ? NO_LINE_SENT : NOT_SENT}`;
  switch (n.kind) {
    case "chunk": {
      const where = `Chunk of “${n.title}” (${n.outlet}).${n.gold ? " It holds gold evidence for this question." : ""}`, failed = failedNote(D, c, n.chunk);
      const what = {
        kept: "It is a source chunk of a matched entity. GraphRAG kept its text, and it was sent to the generator.",
        candidate: `It is a source chunk of a matched entity, which made it a candidate. ${NOT_KEPT}`,
        orphan: `GraphRAG kept its text, and it was sent to the generator. No recorded entity leads to it. ${ORPHAN_WHY}`,
        source: c === "B" ? `It is linked only through a relationship. ${RELATION_ONLY}`
          : `It is the recorded source of a relation that was sent. ${c === "C-nochunk" ? "C-nochunk has no chunk nodes, so no chunk text was sent." : "It is not a node of the selected subgraph, so its text was not sent."}`,
        failed: "",
        node: `It is a node of the selected subgraph. ${n.ctx ? "Its text was sent to the generator." : NO_LINE_SENT}`,
      }[n.state] ?? (n.ctx ? "Its text was sent to the generator." : NOT_SENT);
      return [where, failed, what].filter(Boolean).join(" ");
    }
    case "article": return "Article node, added only to group the retrieved chunks. This condition has no knowledge graph.";
    case "report": return `GraphRAG community report: an LLM summary of a group of related entities. ${REPORT_PICK} Its source chunks are not recorded.`;
    case "endpoint": return "Named by a retrieved relationship. It has no entity item in the record: either GraphRAG did not match it, or its description did not fit. Its own description and source chunks are therefore not recorded here.";
    case "meta": return `Metadata node of type ${n.type}, built from the articles' data fields, not extracted by the LLM.${sent}`;
    case "entity":
      if (c === "B") return `GraphRAG entity, extracted by the LLM from ${plural(n.src.length, "chunk")}: ${list(n.src)}. ${GRAPHRAG_BUILD}`;
      return (n.src.length ? `Entity extracted by the LLM from ${plural(n.src.length, "chunk")}: ${list(n.src)}.` : "Entity in the graph. Its source chunk is not recorded.") + ` Assigned type: ${n.type}.${sent}`;
    case "type": return c === "C-free" ? "Type chosen freely by the LLM during extraction, not taken from an ontology. It was not read at retrieval time." : `One of the ${D.ontology_classes.toLocaleString("en-US")} ontology types the LLM could choose from during extraction. It was not read at retrieval time.`;
    case "metatype": return "Fixed type of the metadata nodes, set from the articles' data fields. It is not an ontology choice and was not read at retrieval time.";
    case "context": {
      const bits = [`Context item ${n.pos} of ${n.of}.`];
      if (n.text) bits.push(`It carries the text of ${n.text}${n.gold ? ", which holds gold evidence" : ""}${n.repeat > 1 ? `; this is time ${n.repeat} that this chunk text appears in the context` : ""}.`);
      else bits.push("It carries no chunk text." + (n.goldSource ? " It was extracted from a gold chunk." : ""));
      bits.push(n.cited ? "The answer cites it." : "The answer does not cite it.");
      return bits.join(" ");
    }
    case "answer": return `Answer of the shared generator: ${{ ok: `${n.word} by strict scoring`, ab: "abstained; counted as incorrect by strict scoring", no: "incorrect by strict scoring" }[n.key]}.`;
    default: return "The question, as sent to every condition.";
  }
}

function explainLink(D, c, qid, l) {
  const nr = l.nr ? " " + l.nr : "";
  const sent = l.ctx ? "" : " " + NOT_SENT;
  switch (l.kind) {
    case "score": {
      if (!isVector(c)) return `Cosine similarity between the question and this node's text: ${l.score.toFixed(3)}. The graph search then selected a connected subgraph (PCST) that contains this node. Whether it was one of the 50 seed nodes is not recorded per node.${l.ctx ? "" : " " + NO_LINE_SENT}`;
      const v = D.rows[c + "|" + qid].vec.find(x => "k:" + x[0] === l.b);
      if (c === "A") return `Vector similarity ${l.score.toFixed(3)}, rank ${l.rank} of ${D.chunk_ids.length}.${sent}`;
      if (v[4] == null) return `Rank ${l.rank}. Only the top 20 by vector similarity were reranked, so this chunk has no rerank score and keeps its vector order (similarity ${v[2].toFixed(3)}).${sent}`;
      return `Rerank score ${l.score.toFixed(3)}, rank ${l.rank}. Before reranking: vector similarity ${v[2].toFixed(3)}, rank ${v[3]}.${sent}`;
    }
    case "matched": return `GraphRAG matched this entity by comparing the question with entity descriptions.${nr}`;
    case "report": return REPORT_PICK + nr;
    case "orphan": return `GraphRAG kept this text unit, but no recorded entity leads to it. ${ORPHAN_WHY}${nr}`;
    case "extracted": return `The matched entity made ${l.src[0]} a candidate, because the LLM had extracted the entity from this chunk when the graph was built. ${l.state === "kept" ? "GraphRAG kept its text, and it was sent to the generator." : NOT_KEPT}`;
    case "relsource": return `The relation ${l.rel} was extracted from ${l.src[0]}, and it names this entity.${c === "B" && l.state === "source" ? " " + RELATION_ONLY : ""}`;
    case "contains": return `The LLM extracted this entity from ${l.src[0]}. The program then added the ${l.rel} link between the chunk node and the entity.${sent}`;
    case "metadata": return `${l.rel}: built from the article's data fields, not extracted by the LLM.${l.rel === "hasChunk" ? ` The article contains ${l.src[0]}.` : ""}${sent}`;
    case "relation": {
      const from = l.src.length ? ` extracted by the LLM from ${plural(l.src.length, "chunk")}: ${list(l.src)}.` : " in the graph.";
      return (c === "B" ? `GraphRAG relationship ${l.rel},` : `Relation ${l.rel},`) + from + nr + sent;
    }
    case "type":
      if (l.b.startsWith("tm:")) return "Metadata type, set from the articles' data fields. It was not read at retrieval time.";
      return `${c === "C-free" ? "The LLM chose this type freely during extraction." : "The LLM chose this type from the ontology during extraction."}${l.src.length > 1 ? ` It comes from ${l.src[0]}, the first of ${l.src.length} chunks that named this entity. Types that later chunks gave were dropped when the nodes were merged.` : l.src.length ? ` It comes from ${l.src[0]}, the only chunk that named this entity.` : ""}${nr} The type was not read at retrieval time.`;
    case "article": return `${l.src[0]} is a chunk of this article. This is a document grouping, not a graph link.${sent}`;
    case "sent": return `Sent to the generator as context item [${l.item}].${l.src.length ? ` Source: ${list(l.src)}.` : ""}${nr}`;
    default: return `The answer cites [${l.item}].${l.src.length ? ` Source: ${list(l.src)}.` : ""}${nr}`;
  }
}
