"""Checks on results/explorer.html: what the page shows must equal the recorded data, and what it says
about that data must follow from how each pipeline works.

The page's own model code (scripts/explorer_model.js, as inlined in the HTML) is run in Node for all
560 question x condition pairs, so the checks see the same nodes, links and sentences as a reader.
The expected sentences are written out here again on purpose: a change on the page must be repeated here.
The tests in RecordsTest compare with work/, which is not published, and are skipped without it.

Usage: python3 scripts/test_explorer.py      (needs Node.js; standard library otherwise)
Browser checks: node scripts/explorer_browser_check.mjs
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
PAGE = STUDY / "results/explorer.html"
MAX_BYTES = 15_000_000
C_FAMILY = ("C", "C-free", "C-nochunk", "C+meta")
ANSWER_RE = re.compile(r"^\s*\**\s*answer\s*\**\s*:\s*(.+)$", re.I | re.M)
CONTEXT_ID_RE = re.compile(r"^\[([^\]]+)\] ", re.M)
csv.field_size_limit(sys.maxsize)

RUNNER = """
const fs=require("fs"),vm=require("vm"),out=fs.openSync(process.argv[3],"w"),ctx={};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],"utf8")+
  ";Object.assign(this,{D,buildPath,buildGraph,explainLink,explainNode,graphCounts,chunkStatus,goldStatus,graphIntro,openingTarget});",ctx);
const D=ctx.D;
for(const q of D.questions)for(const c of D.conds){
  const p=ctx.buildPath(D,c,q.id),g=ctx.buildGraph(D,c,q.id);
  const links=ls=>ls.map(l=>({...l,text:ctx.explainLink(D,c,q.id,l)}));
  // no chunk texts: they fill the memory
  const nodes=ns=>ns.map(n=>({...n,full:n.kind==="chunk"?null:n.full,text_shown:ctx.explainNode(D,c,n),status:n.kind==="chunk"?ctx.chunkStatus(c,n):null}));
  const o=ctx.openingTarget(p,p.nodes.filter(n=>n.core),p.links.filter(l=>l.core));
  fs.writeSync(out,JSON.stringify({c,q:q.id,nodes:nodes(p.nodes),links:links(p.links),lanes:p.lanes,
    gold:Object.fromEntries(q.gold.map(x=>[x,ctx.goldStatus(D,c,p.nodes,x)])),
    opens:o.link?{a:o.link.a,b:o.link.b,kind:o.link.kind}:{node:o.node.id},intro:c[0]==="C"?ctx.graphIntro(D,c):null,
    counts:ctx.graphCounts(g),g:{title:g.title,about:g.about||"",note:g.note||"",nodes:nodes(g.nodes),links:links(g.links)}})+"\\n")}
"""

LIMIT = "it did not fit in what was left of the 3,000-token limit. A smaller"
NOT_SENT = f"Not sent: when its turn came, {LIMIT} item further down can still fit."
NO_LINE_SENT = f"None of its lines was sent: when the turn of each one came, {LIMIT} line further down can still fit."
NOT_KEPT = ("GraphRAG did not keep it: it takes the candidates in order and stops at the first one that does not fit "
            "in its 1,500 tokens for chunk text. This chunk was that one, or came after it.")
KEPT = "GraphRAG kept its text, and it was sent to the generator."
RELATION_ONLY = "Its text is not among the text units GraphRAG kept; whether it was a candidate is not recorded."
ORPHAN_WHY = "The description of the entity that did lead there did not fit in the tokens reserved for entities."
REPORTS = ("GraphRAG took the communities of the matched entities, ordered by how many matched entities they contain, "
           "then by rank. Reports are not compared with the question.")
FOUR_TYPES = "four entity types: organization, person, geo and event. Mentions with the same name and type were merged."


def load(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def script(html, name):
    return re.search(rf'<script id="{name}">(.*?)</script>', html, re.S).group(1)


def normalise(s):
    return " ".join(re.sub(r"[^a-z0-9 ]+", "", s.lower().replace("-", "")).split())


def strict(answer, gold, qtype):
    """README section 6: equality for yes / no and null questions, containment for names."""
    m = ANSWER_RE.search(answer)
    a, g = normalise(m.group(1)) if m else "", normalise(gold)
    if qtype == "null":
        return int(a.startswith("insufficient information"))
    if g in ("yes", "no"):
        return int(a.split(" ")[0] == g)
    return int(bool(g) and g in a)


def listed(xs, n=6):
    return ", ".join(xs[:n]) + (f" and {len(xs) - n} more" if len(xs) > n else "")


def chunks_word(n):
    return f"{n} chunk{'' if n == 1 else 's'}"


@cache
def page():
    html = PAGE.read_text(encoding="utf-8")
    data = script(html, "data")
    with tempfile.TemporaryDirectory() as tmp:
        src, runner, out = (Path(tmp) / n for n in ("page.js", "runner.cjs", "out.jsonl"))
        src.write_text(data + "\n" + script(html, "model"), encoding="utf-8")
        runner.write_text(RUNNER, encoding="utf-8")
        subprocess.run(["node", str(runner), str(src), str(out)], check=True)
        pairs = {(p["c"], p["q"]): p for p in load(out)}
    return html, json.loads(data[data.index("{"):data.rindex("}") + 1]), pairs


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html, cls.D, cls.pairs = page()
        cls.raw = {(r["condition"], r["qid"]): r for r in load(STUDY / "results/raw.jsonl")}
        cls.chunks = {c["chunk_id"] for c in load(STUDY / "data/chunks.jsonl")}
        cls.questions = {q["id"]: q for q in cls.D["questions"]}

    def all_links(self):
        for key, p in self.pairs.items():
            for nodes, links in ((p["nodes"], p["links"]), (p["g"]["nodes"], p["g"]["links"])):
                by_id = {n["id"]: n for n in nodes}
                for link in links:
                    yield key, link, by_id

    def lane(self, key, lane):
        return [n for n in self.pairs[key]["nodes"] if n["lane"] == lane]


class PageTest(Base):
    def test_every_pair_has_a_path(self):
        self.assertEqual(set(self.pairs), set(self.raw))
        self.assertEqual(len(self.pairs), 560)
        for key, p in self.pairs.items():
            lanes = Counter(n["lane"] for n in p["nodes"] if n["core"])
            for lane in ("question", "chunk", "context", "answer"):
                self.assertGreater(lanes[lane], 0, (key, lane))
            self.assertTrue(any(link["core"] for link in p["links"]), key)
            if key[0] not in ("A", "A+"):
                self.assertGreater(lanes["graph"], 0, key)

    def test_every_link_is_backed_or_says_not_recorded(self):
        n = 0
        for key, link, _ in self.all_links():
            n += 1
            backed = link["src"] or isinstance(link.get("score"), (int, float)) or "not recorded" in (link.get("nr") or "")
            self.assertTrue(backed, (key, link))
            if link.get("nr"):
                self.assertIn(link["nr"], link["text"], (key, link))
        print(f"links checked: {n}")

    def test_links_join_existing_nodes(self):
        for key, link, by_id in self.all_links():
            self.assertIn(link["a"], by_id, key)
            self.assertIn(link["b"], by_id, key)
            if link["core"]:
                self.assertTrue(by_id[link["a"]]["core"] and by_id[link["b"]]["core"], (key, link))

    def test_every_referenced_chunk_exists(self):
        self.assertEqual(set(self.D["chunks"]), self.chunks)
        for key, link, _ in self.all_links():
            self.assertLessEqual(set(link["src"]), self.chunks, (key, link))
        for key, p in self.pairs.items():
            for n in p["nodes"] + p["g"]["nodes"]:
                if n.get("chunk"):
                    self.assertIn(n["chunk"], self.chunks, key)
                self.assertLessEqual(set(n.get("src") or []), self.chunks, key)

    def test_strict_accuracy_matches_raw(self):
        for c in self.D["conds"]:
            rows = {q: self.D["rows"][f"{c}|{q}"] for q in self.questions}
            shown = {q: strict(r["answer"], self.questions[q]["a"], self.questions[q]["type"]) for q, r in rows.items()}
            raw = {q: self.raw[(c, q)]["strict"] for q in self.questions}
            self.assertEqual(shown, raw, c)
            self.assertEqual({q: r["strict"] for q, r in rows.items()}, raw, c)
            print(f"strict accuracy {c}: page {sum(shown.values())}/80 = raw {sum(raw.values())}/80")

    def test_recorded_evidence_is_unchanged(self):
        for (c, q), r in self.raw.items():
            row = self.D["rows"][f"{c}|{q}"]
            for field in ("facts_reached", "evidence_recall", "citations_valid", "answer"):
                self.assertEqual(row[field], r[field], (c, q, field))

    def test_context_and_cited_marks(self):
        for key, p in self.pairs.items():
            sent = CONTEXT_ID_RE.findall(self.raw[key]["context"])
            items = self.lane(key, "context")
            self.assertEqual([n["item"] for n in items], [i for i in sent if i in {n["item"] for n in items}], key)
            self.assertEqual(len(items), self.raw[key]["context_items_used"], key)
            cited = set(self.raw[key]["citations_valid"])
            self.assertEqual({n["item"] for n in items if n["cited"]}, cited, key)
            self.assertEqual({x["item"] for x in p["links"] if x["kind"] == "cited"}, cited, key)
            for n in items:
                self.assertIn("The answer cites it." if n["item"] in cited else "The answer does not cite it.", n["text_shown"], key)

    def test_sent_marks_on_nodes_and_lines(self):
        for key, p in self.pairs.items():
            sent = set(CONTEXT_ID_RE.findall(self.raw[key]["context"]))
            if key[0] in C_FAMILY:
                ends = set()
                for link in p["g"]["links"]:
                    self.assertEqual(link["ctx"], link["item"] in sent, (key, link))
                    if link["item"] in sent:
                        ends |= {link["a"], link["b"]}
                self.assertEqual({n["id"] for n in p["g"]["nodes"] if n["ctx"]}, ends, key)
            else:
                self.assertEqual({n["chunk"] for n in self.lane(key, "chunk") if n["ctx"]}, sent & self.chunks, key)

    def test_short_view(self):
        limited = 0
        for key, p in self.pairs.items():
            items = self.lane(key, "context")
            self.assertTrue(all(n["core"] for n in items if n["cited"]), key)
            want = max(12, sum(n["cited"] for n in items)) if key[0] in C_FAMILY else len(items)
            self.assertEqual(sum(n["core"] for n in items), min(len(items), want), key)
            limited += want < len(items)
            linked = {x for link in p["g"]["links"] if link["core"] for x in (link["a"], link["b"])}
            for n in p["g"]["nodes"]:
                if n["kind"] == "chunk" and n["gold"]:
                    self.assertTrue(n["core"] and n["id"] in linked, (key, n["id"]))
        print(f"pairs whose short view leaves out sent lines: {limited}")

    def test_gold_marks(self):
        for key, p in self.pairs.items():
            gold = set(self.questions[key[1]]["gold"])
            for n in self.lane(key, "chunk"):
                self.assertEqual(n["gold"], n["chunk"] in gold, (key, n["id"]))
            for n in self.lane(key, "chunk"):  # the short view says that it includes the gold evidence
                linked = any(x["core"] and n["id"] in (x["a"], x["b"]) for x in p["links"])
                self.assertTrue(not n["gold"] or n["core"] and (linked or n["state"] == "failed"), (key, n["id"]))
            if key[0] in ("A", "A+"):  # these rank every chunk, so each gold chunk must be shown
                self.assertLessEqual(gold, {n["chunk"] for n in self.lane(key, "chunk")}, key)

    def test_missed_gold_is_opened_first(self):
        for key, p in self.pairs.items():
            missed = {n["id"] for n in self.lane(key, "chunk") if n["gold"] and not n["ctx"]}
            if missed:
                self.assertTrue(missed & set(p["opens"].values()), (key, p["opens"]))
        self.assertEqual(self.pairs[("B", "m07")]["opens"]["kind"], "extracted")

    def test_lane_notes_and_titles(self):
        for (c, q), p in self.pairs.items():
            self.assertEqual("knowledge graph" in (p["g"]["title"] + p["g"]["about"]).lower().replace("not a knowledge graph", ""),
                             c not in ("A", "A+"), (c, q))
            if c in ("A", "A+"):
                self.assertEqual([p["lanes"][x]["note"] for x in ("graph", "type")],
                                 [f"{c} does not use a graph.", f"{c} does not use an ontology."])
            elif c == "B":
                self.assertIn("compares the question only with entity descriptions", p["lanes"]["graph"]["note"])
                self.assertIn("stops at the first one that does not fit in 1,500 tokens", p["lanes"]["chunk"]["note"])
                self.assertIn("What it drops is not in its record", p["lanes"]["chunk"]["note"])
                self.assertIn(FOUR_TYPES, p["g"]["about"])
                self.assertIn("compared only with entity descriptions", p["g"]["about"])
            else:
                self.assertIn("not read at retrieval time", p["lanes"]["type"]["note"])

    def test_page_text(self):
        size = PAGE.stat().st_size
        print(f"size: {size:,} bytes")
        self.assertLessEqual(size, MAX_BYTES)
        shell = self.html.replace(script(self.html, "data"), "")
        self.assertIsNone(re.search(r"""<(?:script|img|iframe)[^>]+src=|<link|@import|url\(|fetch\(|XMLHttpRequest|https?://""", shell))
        self.assertIsNone(re.search(r"__[A-Z]+(?:_[A-Z]+)*__", shell))
        for wrong in ("reason is not recorded", "reason not recorded", "text was not retrieved", "relationships freely", "score not recorded", "graphNode"):
            self.assertNotIn(wrong, shell)
        self.assertIn("source only: linked to a graph item; its text was not sent", shell)
        for key, p in self.pairs.items():
            for text in [n["text_shown"] for n in p["nodes"] + p["g"]["nodes"]] + [x["text"] for x in p["links"] + p["g"]["links"]]:
                self.assertNotRegex(text, r"reason .{0,20}not recorded|undefined|NaN|null", key)


class WordingTest(Base):
    """Every sentence about a link or node, for every kind and condition."""

    def link_text(self, c, q, link, by_id):
        a, b, kind = by_id[link["a"]], by_id[link["b"]], link["kind"]
        src, first, rel = link["src"], (link["src"] or [None])[0], link.get("rel")
        unsent = "" if link["ctx"] else " " + NOT_SENT
        if kind == "score" and c in ("A", "A+"):
            _, rank, cos, cos_rank, rerank, _ = next(v for v in self.D["rows"][f"{c}|{q}"]["vec"] if v[0] == b["chunk"])
            self.assertEqual(link["ctx"], b["ctx"])
            if c == "A":
                return f"Vector similarity {cos:.3f}, rank {rank} of 813.{unsent}"
            if rerank is None:
                return (f"Rank {rank}. Only the top 20 by vector similarity were reranked, so this chunk has no rerank score "
                        f"and keeps its vector order (similarity {cos:.3f}).{unsent}")
            return f"Rerank score {rerank:.3f}, rank {rank}. Before reranking: vector similarity {cos:.3f}, rank {cos_rank}.{unsent}"
        if kind == "score":
            return (f"Cosine similarity between the question and this node's text: {link['score']:.3f}. The graph search then selected a "
                    "connected subgraph (PCST) that contains this node. Whether it was one of the 50 seed nodes is not recorded per node."
                    + ("" if b["ctx"] else " " + NO_LINE_SENT))
        if kind == "matched":
            return "GraphRAG matched this entity by comparing the question with entity descriptions. The similarity is not recorded."
        if kind == "report":
            return REPORTS + " Which matched entities belong to it is not recorded in the retrieval data."
        if kind == "orphan":
            return f"GraphRAG kept this text unit, but no recorded entity leads to it. {ORPHAN_WHY} That entity is not recorded."
        if kind == "extracted":
            return (f"The matched entity made {first} a candidate, because the LLM had extracted the entity from this chunk when the graph "
                    f"was built. {KEPT if b['ctx'] else NOT_KEPT}")
        if kind == "relsource":
            tail = " " + RELATION_ONLY if c == "B" and a["state"] == "source" else ""
            return f"The relation {rel} was extracted from {first}, and it names this entity.{tail}"
        if kind == "contains":
            return (f"The LLM extracted this entity from {first}. The program then added the CONTAINS_ENTITY link between the chunk node "
                    f"and the entity.{unsent}")
        if kind == "metadata":
            has = f" The article contains {first}." if rel == "hasChunk" else ""
            return f"{rel}: built from the article's data fields, not extracted by the LLM.{has}{unsent}"
        if kind == "relation":
            self.assertTrue(src, (c, q, link))
            return f"{'GraphRAG relationship' if c == 'B' else 'Relation'} {rel}, extracted by the LLM from {chunks_word(len(src))}: {listed(src)}.{unsent}"
        if kind == "type" and b["kind"] == "metatype":
            return "Metadata type, set from the articles' data fields. It was not read at retrieval time."
        if kind == "type":
            origin = "freely" if c == "C-free" else "from the ontology"
            where = (f"{first}, the only chunk that named this entity." if len(src) == 1 else
                     f"{first}, the first of {len(src)} chunks that named this entity. Types that later chunks gave were dropped when the nodes were merged.")
            return f"The LLM chose this type {origin} during extraction. It comes from {where} The type was not read at retrieval time."
        if kind == "article":
            return f"{first} is a chunk of this article. This is a document grouping, not a graph link.{unsent}"
        source = f" Source: {listed(src)}." if src else " The source chunks of this item are not recorded."
        return (f"Sent to the generator as context item [{link['item']}]." if kind == "sent" else f"The answer cites [{link['item']}].") + source

    def test_link_sentences(self):
        seen = defaultdict(set)
        for (c, q), link, by_id in self.all_links():
            self.assertEqual(link["text"], self.link_text(c, q, link, by_id), (c, q, link["kind"]))
            seen[c].add(link["kind"])
        self.assertEqual({c: sorted(k) for c, k in seen.items()}, {
            "A": ["article", "cited", "score", "sent"], "A+": ["article", "cited", "score", "sent"],
            "B": ["cited", "extracted", "matched", "orphan", "relation", "relsource", "report", "sent"],
            "C": ["cited", "contains", "relation", "relsource", "score", "sent", "type"],
            "C-free": ["cited", "contains", "relation", "relsource", "score", "sent", "type"],
            "C-nochunk": ["cited", "relation", "relsource", "score", "sent", "type"],
            "C+meta": ["cited", "contains", "metadata", "relation", "relsource", "score", "sent", "type"]})

    def test_chunk_sentences(self):
        for key, p in self.pairs.items():
            c, failed = key[0], set(self.D["failed"].get(key[0], []))
            for n in p["nodes"] + p["g"]["nodes"]:
                if n["kind"] != "chunk":
                    continue
                want = {
                    None: "Its text was sent to the generator." if n["ctx"] else NOT_SENT,
                    "node": "It is a node of the selected subgraph. " + ("Its text was sent to the generator." if n["ctx"] else NO_LINE_SENT),
                    "kept": f"It is a source chunk of a matched entity. {KEPT}",
                    "candidate": f"It is a source chunk of a matched entity, which made it a candidate. {NOT_KEPT}",
                    "orphan": f"{KEPT} No recorded entity leads to it. {ORPHAN_WHY}",
                    "source": f"It is linked only through a relationship. {RELATION_ONLY}" if c == "B" else
                    "It is the recorded source of a relation that was sent. " + ("C-nochunk has no chunk nodes, so no chunk text was sent." if c == "C-nochunk" else
                                                                                 "It is not a node of the selected subgraph, so its text was not sent."),
                    "failed": "",
                }[n.get("state")]
                if n["chunk"] in failed:
                    want = f"{self.failed_sentence(c)} {want}".strip()
                self.assertTrue(n["text_shown"].endswith(want), (key, n["chunk"], n["text_shown"]))
                status = {"kept": "sent", "orphan": "sent", "candidate": "candidate, not kept", "source": "source only", "failed": "extraction failed"}
                self.assertEqual(n["status"], status.get(n.get("state"), "sent" if n["ctx"] else "not sent"), (key, n["chunk"]))

    @staticmethod
    def failed_sentence(c):
        return {"C+meta": "Extraction failed for this chunk, so no entity links to it. Only its article node links to it.",
                "C-nochunk": "Extraction failed for this chunk, so no entity or relation from it is in this graph."}.get(
                    c, "Extraction failed for this chunk, so no entity links to it and it could not join the connected subgraph.")

    def test_other_node_sentences(self):
        for key, p in self.pairs.items():
            c = key[0]
            for n in p["nodes"]:
                text = n["text_shown"]
                if n["kind"] == "answer":
                    r, null = self.raw[key], self.questions[key[1]]["type"] == "null"
                    word = ("correct (abstained)" if null else "correct") + " by strict scoring" if r["strict"] else \
                        "abstained; counted as incorrect by strict scoring" if r["abstained"] else "incorrect by strict scoring"
                    self.assertEqual(text, f"Answer of the shared generator: {word}.", key)
                elif n["kind"] == "endpoint":
                    self.assertIn("no entity item in the record: either GraphRAG did not match it, or its description did not fit.", text)
                elif n["kind"] == "report":
                    self.assertIn(REPORTS, text)
                elif n["kind"] == "entity" and c == "B":
                    self.assertIn(FOUR_TYPES, text)
                    self.assertIn("only the first entry was kept, so its source list can be incomplete", text)
                elif n["kind"] in ("entity", "meta"):
                    self.assertEqual(text.endswith(NO_LINE_SENT), not n["ctx"], (key, n["id"]))

    def test_gold_status_line(self):
        for key, p in self.pairs.items():
            c, by_chunk = key[0], {n["chunk"]: n for n in self.lane(key, "chunk")}
            for cid, line in p["gold"].items():
                n = by_chunk.get(cid)
                state = n and (n.get("state") or "ranked")
                want = {"kept": "text sent", "orphan": "text sent", "candidate": "candidate, not kept by GraphRAG",
                        "source": "linked only through a relationship; not among the text units GraphRAG kept" if c == "B" else "source of a relation that was sent; its text was not sent",
                        "failed": self.failed_sentence(c),
                        None: {"B": "not a source of any recorded entity or relationship", "C-nochunk": "not a source of any relation that was sent"}.get(c, "not in the selected subgraph"),
                        }.get(state) or ("text sent" if n["ctx"] else "retrieved, not sent (3,000-token limit)")
                if state != "failed" and cid in self.D["failed"].get(c, []):
                    want += ". " + self.failed_sentence(c)
                self.assertEqual(line, want, (key, cid))

    def test_graph_introduction(self):
        for (c, q), p in self.pairs.items():
            if c not in C_FAMILY:
                continue
            self.assertEqual("ontology pipeline" in p["intro"], c != "C-free", c)
            self.assertIn("pipeline without an ontology (C-free)" if c == "C-free" else "the ontology pipeline", p["intro"])
            self.assertIn({"C": "Extraction failed on 16 of the 813 chunks for C, so no entity links to them.",
                           "C-free": "Extraction failed on 5 of the 813 chunks for C-free, so no entity links to them.",
                           "C-nochunk": "Extraction failed on 16 of the 813 chunks for C, whose extraction C-nochunk reuses, so no entity links to them.",
                           "C+meta": "Extraction failed on 16 of the 813 chunks for C, whose extraction C+meta reuses, so no entity links to them; "
                                     "in C+meta they can still be reached through their article."}[c], p["intro"])

    def test_no_sent_fact_is_marked_not_in_context(self):
        def flat(s):
            s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
            s = "".join(s.replace("\\n", " ").replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\").split())
            return re.sub("[\"'\u2018\u2019\u201c\u201d]", "'", s)  # whichever quotation marks the text has
        self.assertEqual(len(self.raw), 560)
        missed, sent = [], 0
        for (c, q), r in self.raw.items():
            context, marks = flat(r["context"]), self.D["rows"][f"{c}|{q}"]["facts_reached"]
            facts = self.questions[q]["facts"]
            self.assertEqual(len(marks), len(facts), (c, q))
            for i, f in enumerate(facts):
                if flat(f["f"]) in context:
                    sent += 1
                    if not marks[i]:
                        missed.append((c, q, i))
        self.assertGreater(sent, 0)
        self.assertEqual(missed, [])
        print("facts sent and marked in context:", sent)


@unittest.skipUnless((STUDY / "work/retrieval/A.jsonl").exists(), "work/ is not published")
class RecordsTest(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ids = [c["chunk_id"] for c in load(STUDY / "data/chunks.jsonl")]

    @staticmethod
    @cache
    def ret(c):
        rows = {}
        with open(STUDY / f"work/retrieval/{c}.jsonl", encoding="utf-8") as f:
            for line in f:  # the A files hold every chunk text for every question: keep only what is compared
                r = json.loads(line)
                rows[r["qid"]] = {"ranked": r["ranked_chunks"], "scores": r.get("scores"), "subgraph": r.get("subgraph"),
                                  "items": {i["id"]: i["source_chunks"] for i in r["items"]} if c == "B" else None}
        return rows

    @staticmethod
    @cache
    def kg(c):
        """(name, type) by row position, and the provenance of the extraction the variant uses."""
        with open(STUDY / f"work/kg/{c}.csv", newline="", encoding="utf-8") as f:
            rd, nodes = csv.reader(f), []
            next(rd)
            for row in rd:
                if not row:
                    break
                nodes.append((row[1], row[2]))
        prov = json.loads((STUDY / f"work/kg/{'C-free' if c == 'C-free' else 'C'}.provenance.json").read_text(encoding="utf-8"))
        return nodes, prov

    def test_vector_scores_and_ranks(self):
        n = 0
        for c in ("A", "A+"):
            for q in self.questions:
                rec, cos = self.ret(c)[q], self.ret("A")[q]
                for cid, rank, sim, sim_rank, rerank, _ in self.D["rows"][f"{c}|{q}"]["vec"]:
                    self.assertEqual((rec["ranked"][rank - 1], cos["scores"][cid], cos["ranked"][sim_rank - 1]), (cid, sim, cid), (c, q, cid))
                    self.assertEqual(rerank, rec["scores"].get(cid) if c == "A+" else None, (c, q, cid))
                by_id = {x["id"]: x for x in self.pairs[(c, q)]["nodes"]}
                for link in self.pairs[(c, q)]["links"]:
                    if link["kind"] == "score":
                        cid = by_id[link["b"]]["chunk"]
                        self.assertEqual(link["score"], rec["scores"].get(cid, cos["scores"][cid]), (c, q, cid))
                        self.assertEqual(rec["ranked"][link["rank"] - 1], cid, (c, q, cid))
                        n += 1
        print(f"vector scores equal to the records: {n}")

    def test_graph_similarity_type_and_sources_per_node(self):
        checked = Counter()
        for c in C_FAMILY:
            nodes, prov = self.kg(c)
            for q in self.questions:
                p, sub = self.pairs[(c, q)], self.ret(c)[q]["subgraph"]
                sim = {n["attr"]: n["sim"] for n in sub["nodes"]}
                scores = {x["b"]: x["score"] for x in p["links"] if x["kind"] == "score"}
                by_id, rows = {n["id"]: n for n in p["nodes"]}, {}
                for pos in {x for u, _, v in sub["edges"] for x in (u, v)}:
                    m = re.match(r"Chunk_(\d+):", nodes[pos][0])
                    rows[f"k:{self.ids[int(m.group(1))]}" if m else f"e:{pos}"] = pos
                self.assertEqual(set(scores), set(rows), (c, q))
                types = {x["a"]: by_id[x["b"]]["label"] for x in p["links"] if x["kind"] == "type"}
                for nid, pos in rows.items():
                    attr, kind = nodes[pos]
                    self.assertEqual(scores[nid], sim[attr[:200]], (c, q, nid))
                    self.assertEqual(by_id[nid]["sim"], sim[attr[:200]], (c, q, nid))
                    checked["similarities"] += 1
                    if nid.startswith("e:"):
                        self.assertEqual((types[nid], by_id[nid]["type"]), (kind, kind), (c, q, nid))
                        self.assertIn(f"type {kind}" if by_id[nid]["kind"] == "meta" else f"Assigned type: {kind}.", by_id[nid]["text_shown"])
                        checked["types"] += 1
                    if by_id[nid]["kind"] == "entity":  # not mixed with C+meta's metadata nodes of the same name
                        self.assertEqual(by_id[nid]["src"], [self.ids[i] for i in prov["nodes"][by_id[nid]["full"]]], (c, q, nid))
                        self.assertEqual(re.sub("[\"']", "", by_id[nid]["full"]), re.sub("[\"']", "", attr), (c, q, nid))
        print("compared per node:", dict(checked))

    def test_graph_link_sources(self):
        checked = Counter()
        for c in C_FAMILY:
            names, prov = self.kg(c)
            for q in self.questions:
                g, edges = self.pairs[(c, q)]["g"], self.ret(c)[q]["subgraph"]["edges"]
                by_id = {n["id"]: n for n in g["nodes"]}
                self.assertEqual(len(g["links"]), len(edges))
                for link in g["links"]:
                    a, b = by_id[link["a"]], by_id[link["b"]]
                    if link["kind"] == "contains" or link["rel"] == "hasChunk":
                        # the source named in the explanation is the chunk node of the recorded edge
                        u, rel, v = edges[int(link["item"][1:]) - 1]
                        want = [self.ids[int(m.group(1))] for n in (u, v) if (m := re.match(r"Chunk_(\d+):", names[n][0]))]
                        self.assertEqual((link["rel"], link["src"]), (rel, want), (c, q, link))
                        self.assertEqual([n["chunk"] for n in (a, b) if n["kind"] == "chunk"], want, (c, q, link))
                        checked[f"{rel} source"] += 1
                    if link["kind"] == "contains":
                        self.assertIn(self.ids.index(a["chunk"]), prov["nodes"][b["full"]], (c, q, link))
                    elif link["kind"] == "relation":
                        want = prov["rels"][f"{a['full']}\t{link['rel']}\t{b['full']}"]
                        self.assertEqual(link["src"], [self.ids[i] for i in want], (c, q, link))
                    checked[link["kind"]] += 1
        m44 = {x["item"]: x for x in self.pairs[("C-nochunk", "m44")]["g"]["links"]}
        self.assertEqual([m44[i]["src"] for i in ("e50", "e51")], [["d055#5"]] * 2)
        self.assertIn('Imane "Pokimane" Anys', {n["label"] for n in self.pairs[("C-nochunk", "m44")]["g"]["nodes"]})
        print("graph links compared:", dict(checked))

    def test_failed_chunks(self):
        for c, stats in (("C", "C"), ("C-free", "C-free"), ("C-nochunk", "C"), ("C+meta", "C")):
            want = [f["chunk"] for f in json.loads((STUDY / f"work/kg/{stats}.stats.json").read_text(encoding="utf-8"))["failed_chunks"]]
            self.assertEqual(self.D["failed"][c], want, c)
        self.assertEqual({c: len(v) for c, v in self.D["failed"].items()}, {"C": 16, "C-free": 5, "C-nochunk": 16, "C+meta": 16})
        lost = {c: sorted((q, n["chunk"]) for q in self.questions for n in self.lane((c, q), "chunk") if n["state"] == "failed") for c in C_FAMILY}
        d026 = [(q, "d026#1") for q in ("m07", "m30", "m52")]
        self.assertEqual(lost, {"C": d026, "C-free": [("m34", "d138#0")], "C-nochunk": d026, "C+meta": []})
        # in C+meta the article node still leads to the chunk: selected, then stopped by the token limit
        for q, cid in d026:
            n = next(x for x in self.lane(("C+meta", q), "chunk") if x["chunk"] == cid)
            self.assertEqual((n["state"], n["ctx"]), ("node", False))
            links = [x for x in self.pairs[("C+meta", q)]["g"]["links"] if n["id"] in (x["a"], x["b"])]
            self.assertEqual({x["rel"] for x in links}, {"hasChunk"})
        holding = sum(any(n["chunk"] in self.D["failed"]["C+meta"] for n in self.lane(("C+meta", q), "chunk") if n["state"] == "node") for q in self.questions)
        self.assertEqual(holding, 33)
        print("gold lost to failed extraction:", lost)

    def test_state_of_every_graphrag_chunk(self):
        gold_states, gold_questions, orphans, relation_gold = Counter(), set(), Counter(), []
        for q, question in self.questions.items():
            items, p = self.ret("B")[q]["items"], self.pairs[("B", q)]
            by_ent, by_rel = ({x for i, s in items.items() if i.startswith(k) for x in s} for k in ("ent", "rel"))
            kept = {i for i in items if i in self.chunks}
            want = {x: ("kept" if x in by_ent else "orphan") if x in kept else "candidate" for x in kept | by_ent}
            ends = {n["item"] for n in p["nodes"] if n["kind"] == "endpoint"}
            want |= {x: "source" for i, s in items.items() if i in ends for x in s if x not in want}
            self.assertLessEqual(by_rel - set(want), set(), q)
            shown = {n["chunk"]: n["state"] for n in self.lane(("B", q), "chunk")}
            self.assertEqual(shown, want, q)
            by_id = {n["id"]: n for n in p["nodes"]}
            asked = {by_id[x["b"]]["chunk"] for x in p["links"] if x["a"] == "q" and by_id[x["b"]]["kind"] == "chunk"}
            self.assertEqual(asked, {x for x, s in want.items() if s == "orphan"}, q)
            for x in p["links"]:
                if x["kind"] == "extracted":
                    self.assertIn(by_id[x["b"]]["chunk"], items[by_id[x["a"]]["item"]], q)
                    self.assertEqual(x["ctx"], by_id[x["b"]]["chunk"] in kept, q)
            orphans[q] = sum(s == "orphan" for s in want.values())
            self.assertEqual(p["g"]["note"], "" if not orphans[q] else
                             f"GraphRAG also kept {orphans[q]} text unit{'' if orphans[q] == 1 else 's'} not drawn here: no recorded entity leads to "
                             f"{'it' if orphans[q] == 1 else 'them'}. {ORPHAN_WHY}", q)
            for cid in question["gold"]:
                gold_states[shown.get(cid)] += 1
                if shown.get(cid) == "candidate":
                    gold_questions.add(q)
                if shown.get(cid) == "source":
                    relation_gold.append((q, cid))
        self.assertEqual((gold_states["candidate"], len(gold_questions)), (50, 35))
        self.assertEqual(sorted(relation_gold), [("m20", "d087#2"), ("m34", "d138#0"), ("m59", "d087#2")])
        self.assertEqual({q: n for q, n in orphans.items() if n}, {"m20": 2, "m34": 3, "m59": 1, "m65": 2})
        m07 = self.pairs[("B", "m07")]["gold"]
        self.assertEqual(list(m07.values()), ["candidate, not kept by GraphRAG"] * 5)
        print("B gold chunks:", dict(gold_states), f"in {len(gold_questions)} questions; relationship only: {relation_gold}; kept without a recorded entity: {+orphans}")

    def test_graphrag_graph_holds_the_recorded_items(self):
        without = 0
        for q in self.questions:
            items, p = self.ret("B")[q]["items"], self.pairs[("B", q)]
            ents, rels = ([i for i in items if i.startswith(k)] for k in ("ent", "rel"))
            self.assertTrue(ents or rels, q)
            self.assertTrue(p["g"]["links"], q)
            self.assertEqual({n["item"] for n in p["g"]["nodes"] if n["kind"] == "entity"}, set(ents), q)
            self.assertEqual({x["rel"]: x["src"] for x in p["g"]["links"] if x["kind"] == "relation"}, {i: items[i] for i in rels}, q)
            self.assertEqual(p["counts"]["sourceLinks"], sum(len(items[i]) for i in ents), q)
            self.assertLessEqual({n["kind"] for n in p["g"]["nodes"]}, {"entity", "endpoint", "chunk"}, q)
            without += not rels
        print(f"B graphs: {len(self.questions)}/80; questions without a recorded relationship: {without}")


if __name__ == "__main__":
    unittest.main()
