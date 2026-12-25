"""Checks on results/explorer.html: what the page shows must be backed by recorded data.

The page's own model code (scripts/explorer_model.js, as inlined in the HTML) is run in Node for all
560 question x condition pairs, so the checks see the same nodes and links as a reader does.
When work/ is present, scores and source chunks are also compared with the retrieval records.

Usage: python3 scripts/test_explorer.py      (needs Node.js; standard library otherwise)
Browser checks: node scripts/explorer_browser_check.mjs
"""
import json
import re
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
PAGE = STUDY / "results/explorer.html"
MAX_BYTES = 15_000_000
ANSWER_RE = re.compile(r"^\s*\**\s*answer\s*\**\s*:\s*(.+)$", re.I | re.M)
CONTEXT_ID_RE = re.compile(r"^\[([^\]]+)\] ", re.M)

RUNNER = """
const fs=require("fs"),vm=require("vm"),out=fs.openSync(process.argv[3],"w"),ctx={};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],"utf8")+
  ";this.D=D;this.buildPath=buildPath;this.buildGraph=buildGraph;this.explainLink=explainLink;",ctx);
for(const q of ctx.D.questions)for(const c of ctx.D.conds){
  const p=ctx.buildPath(ctx.D,c,q.id),g=ctx.buildGraph(ctx.D,c,q.id);
  const links=ls=>ls.map(l=>({...l,text:ctx.explainLink(ctx.D,c,q.id,l)}));
  const slim=ns=>ns.map(n=>n.kind==="chunk"?{...n,full:null}:n);  // no chunk texts: they fill the memory
  fs.writeSync(out,JSON.stringify({c,q:q.id,nodes:slim(p.nodes),links:links(p.links),lanes:p.lanes,
    counts:ctx.graphCounts(g),g:{title:g.title+" "+(g.about||""),nodes:slim(g.nodes),links:links(g.links)}})+"\\n")}
"""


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


class ExplorerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")
        data = script(cls.html, "data")
        cls.D = json.loads(data[data.index("{"):data.rindex("}") + 1])
        with tempfile.TemporaryDirectory() as tmp:
            src, runner, out = (Path(tmp) / n for n in ("page.js", "runner.cjs", "out.jsonl"))
            src.write_text(data + "\n" + script(cls.html, "model"), encoding="utf-8")
            runner.write_text(RUNNER, encoding="utf-8")
            subprocess.run(["node", str(runner), str(src), str(out)], check=True)
            cls.pairs = {(p["c"], p["q"]): p for p in load(out)}
        cls.raw = {(r["condition"], r["qid"]): r for r in load(STUDY / "results/raw.jsonl")}
        cls.chunks = {c["chunk_id"] for c in load(STUDY / "data/chunks.jsonl")}
        cls.questions = {q["id"]: q for q in cls.D["questions"]}

    def all_links(self):
        for key, p in self.pairs.items():
            for link in p["links"] + p["g"]["links"]:
                yield key, link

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
        for key, link in self.all_links():
            n += 1
            backed = link["src"] or isinstance(link.get("score"), (int, float)) or "not recorded" in (link.get("nr") or "")
            self.assertTrue(backed, (key, link))
            if link.get("nr"):
                self.assertIn("not recorded", link["text"], (key, link))
        print(f"links checked: {n}")

    def test_links_join_existing_nodes(self):
        for key, p in self.pairs.items():
            for nodes, links in ((p["nodes"], p["links"]), (p["g"]["nodes"], p["g"]["links"])):
                by_id = {n["id"]: n for n in nodes}
                self.assertEqual(len(by_id), len(nodes), key)
                for link in links:
                    self.assertIn(link["a"], by_id, key)
                    self.assertIn(link["b"], by_id, key)
                    if link["core"]:
                        self.assertTrue(by_id[link["a"]]["core"] and by_id[link["b"]]["core"], (key, link))

    def test_every_referenced_chunk_exists(self):
        self.assertEqual(set(self.D["chunks"]), self.chunks)
        for key, link in self.all_links():
            self.assertLessEqual(set(link["src"]), self.chunks, (key, link))
        for key, p in self.pairs.items():
            for n in p["nodes"] + p["g"]["nodes"]:
                if n.get("chunk"):
                    self.assertIn(n["chunk"], self.chunks, key)
                self.assertLessEqual(set(n.get("src") or []), self.chunks, key)

    def test_strict_accuracy_matches_raw(self):
        for c in self.D["conds"]:
            rows = {q: self.D["rows"][f"{c}|{q}"] for q in self.questions}
            page = {q: strict(r["answer"], self.questions[q]["a"], self.questions[q]["type"]) for q, r in rows.items()}
            raw = {q: self.raw[(c, q)]["strict"] for q in self.questions}
            self.assertEqual(page, raw, c)
            self.assertEqual({q: r["strict"] for q, r in rows.items()}, raw, c)
            print(f"strict accuracy {c}: page {sum(page.values())}/80 = raw {sum(raw.values())}/80")

    def test_graphrag_has_a_graph_for_every_question(self):
        ok = [q for q in self.questions if self.pairs[("B", q)]["g"]["links"]
              and any(n["kind"] in ("entity", "endpoint") for n in self.pairs[("B", q)]["g"]["nodes"])]
        self.assertEqual(len(ok), 80)
        print(f"B graphs: {len(ok)}/80")

    def test_graphrag_graph_counts_only_entity_and_relationship_items(self):
        without = 0
        for q in self.questions:
            items = self.D["rows"][f"B|{q}"]["items"]
            ents, rels = ([i for i in items if i["id"].startswith(p)] for p in ("ent", "rel"))
            p = self.pairs[("B", q)]
            self.assertEqual(sum(n["kind"] == "entity" for n in p["g"]["nodes"]), len(ents), q)
            self.assertEqual(p["counts"]["relations"], len(rels), q)
            self.assertEqual(p["counts"]["sourceLinks"], sum(len(i["s"]) for i in ents), q)
            self.assertLessEqual({n["kind"] for n in p["g"]["nodes"]}, {"entity", "endpoint", "chunk"}, q)
            without += not rels
        print(f"B questions without a recorded relationship: {without}")

    def test_context_marks_match_the_recorded_context(self):
        for key, p in self.pairs.items():
            sent = set(CONTEXT_ID_RE.findall(self.raw[key]["context"]))
            shown = {n["item"] for n in p["nodes"] if n["lane"] == "context"}
            self.assertEqual(len(shown), self.raw[key]["context_items_used"], key)
            self.assertLessEqual(shown, sent, key)
            if key[0] in ("A", "A+", "B"):
                marked = {n["chunk"] for n in p["nodes"] if n["lane"] == "chunk" and n["ctx"]}
                self.assertEqual(marked, sent & self.chunks, key)

    def test_gold_marks_and_unsent_items(self):
        for key, p in self.pairs.items():
            gold = set(self.questions[key[1]]["gold"])
            for n in p["nodes"]:
                if n["lane"] == "chunk":
                    self.assertEqual(n["gold"], n["chunk"] in gold, (key, n["id"]))
            if key[0] in ("A", "A+"):  # these rank every chunk, so each gold chunk must be shown
                self.assertLessEqual(gold, {n["chunk"] for n in p["nodes"] if n["lane"] == "chunk" and n["core"]}, key)

    def test_vector_conditions_are_not_called_graphs(self):
        for (c, q), p in self.pairs.items():
            self.assertEqual("knowledge graph" in p["g"]["title"].lower().replace("not a knowledge graph", ""),
                             c not in ("A", "A+"), (c, q))
            for lane in ("graph", "type"):
                if c in ("A", "A+"):
                    self.assertIn("does not use", p["lanes"][lane]["note"])
            if c.startswith("C"):
                self.assertIn("not read", p["lanes"]["type"]["note"])

    def test_page_is_self_contained(self):
        size = PAGE.stat().st_size
        print(f"size: {size:,} bytes")
        self.assertLessEqual(size, MAX_BYTES)
        shell = self.html.replace(script(self.html, "data"), "")
        self.assertIsNone(re.search(r"""<(?:script|img|iframe)[^>]+src=|<link|@import|url\(|fetch\(|XMLHttpRequest|https?://""", shell))
        self.assertNotIn("__DATA__", shell)

    @unittest.skipUnless((STUDY / "work/retrieval/A.jsonl").exists(), "work/ is not published")
    def test_against_retrieval_records(self):
        ids = [c["chunk_id"] for c in load(STUDY / "data/chunks.jsonl")]
        ret = {c: {r["qid"]: r for r in load(STUDY / f"work/retrieval/{c}.jsonl")} for c in self.D["conds"]}
        checked = Counter()
        for (c, q), p in self.pairs.items():
            rec, by_id = ret[c][q], {n["id"]: n for n in p["nodes"]}
            for link in p["links"]:
                b = by_id[link["b"]]
                if link["kind"] == "score":
                    if c in ("A", "A+"):
                        want = rec["scores"].get(b["chunk"], ret["A"][q]["scores"][b["chunk"]])
                        self.assertEqual(link["score"], want, (c, q, link))
                        self.assertEqual(rec["ranked_chunks"][link["rank"] - 1], b["chunk"], (c, q, link))
                    else:
                        self.assertIn(link["score"], [n["sim"] for n in rec["subgraph"]["nodes"]], (c, q, link))
                    checked["scores"] += 1
        for c, pc in (("C", "C"), ("C-free", "C-free"), ("C-nochunk", "C"), ("C+meta", "C")):
            prov = json.loads((STUDY / f"work/kg/{pc}.provenance.json").read_text(encoding="utf-8"))
            for q in self.questions:
                g = self.pairs[(c, q)]["g"]
                by_id = {n["id"]: n for n in g["nodes"]}
                for link in g["links"]:
                    a, b = by_id[link["a"]], by_id[link["b"]]
                    if link["kind"] == "contains":
                        self.assertIn(ids.index(a["chunk"]), prov["nodes"][b["full"]], (c, q, link))
                    elif link["kind"] == "relation":
                        want = prov["rels"].get(f"{a['full']}\t{link['rel']}\t{b['full']}", [])
                        self.assertEqual(link["src"], [ids[i] for i in want], (c, q, link))
                    checked[link["kind"]] += 1
                for n in g["nodes"]:
                    if n["kind"] == "entity":  # not mixed with the metadata nodes of the same name in C+meta
                        self.assertEqual(n["src"], [ids[i] for i in prov["nodes"].get(n["full"], [])], (c, q, n["id"]))
        for q in self.questions:
            items = {i["id"]: i for i in ret["B"][q]["items"]}
            for link in self.pairs[("B", q)]["g"]["links"]:
                self.assertEqual(link["src"] if link["kind"] == "relation" else set(link["src"]) - set(items[link["item"]]["source_chunks"]),
                                 items[link["item"]]["source_chunks"] if link["kind"] == "relation" else set(), (q, link))
                checked["B " + link["kind"]] += 1
        print("compared with work/:", dict(checked))


if __name__ == "__main__":
    unittest.main()
