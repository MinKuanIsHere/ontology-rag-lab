"""Tests of the run steps, without a model call. Run in the containers that hold the libraries:

  dc.sh run --rm -T --no-deps lab      python3 studies/when_to_use_graph/formal/test_full_run.py
  dc.sh run --rm -T --no-deps graphrag python3 studies/when_to_use_graph/formal/test_full_run.py

A test whose library is missing in a container is skipped there; the two runs together cover all of them.
"""
import asyncio
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_answer  # noqa: E402
import full_common as fc  # noqa: E402
import full_global  # noqa: E402
import full_retrieve  # noqa: E402
import pilot  # noqa: E402

needs = lambda name: unittest.skipUnless(importlib.util.find_spec(name), f"{name} is not in this container")  # noqa: E731
MARK = "GOLDFIELD"


def poison(value):
    """The same structure with every text and number replaced by a mark."""
    if isinstance(value, dict):
        return {k: poison(v) for k, v in value.items()}
    if isinstance(value, list):
        return [poison(v) for v in value]
    return MARK


class Folder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.trace = self.dir / "traces.jsonl"
        self.trace.write_text("")
        for p in (mock.patch.object(fc, "OUT", self.dir), mock.patch.object(fc, "RETRIEVAL", self.dir / "retrieval"),
                  mock.patch.object(fc, "ANSWERS", self.dir / "answers.jsonl"),
                  mock.patch.object(fc, "ANSWERS_GLOBAL", self.dir / "answers_global.jsonl"),
                  mock.patch.object(fc, "FAILURES", self.dir / "failures.jsonl"), mock.patch.object(pilot, "TRACE", self.trace)):
            p.start()
            self.addCleanup(p.stop)

    def log(self, ok=True, alias="extract-b", tokens=10):
        with self.trace.open("a") as f:
            f.write(json.dumps({"ok": ok, "model_alias": alias, "prompt_tokens": tokens if ok else None, "completion_tokens": 0}) + "\n")

    def poisoned(self) -> list[dict]:
        """The real questions with a mark in every answer field, stored and hashed as if they were frozen."""
        rows = [{k: v if k in fc.VISIBLE else poison(v) for k, v in q.items()} for q in pilot.load_jsonl(fc.QUESTIONS)]
        path = pilot.dump_jsonl(self.dir / "questions.jsonl", rows)
        (self.dir / "questions.sha256").write_text(pilot.sha256(path))
        for p in (mock.patch.object(fc, "QUESTIONS", path), mock.patch.object(fc, "HASH_FILE", self.dir / "questions.sha256")):
            p.start()
            self.addCleanup(p.stop)
        return rows


class WhatAMethodSees(Folder):
    def test_only_id_type_and_question(self):
        self.poisoned()
        qs = fc.visible_questions()
        self.assertEqual(len(qs), 160)
        self.assertEqual({tuple(q) for q in qs}, {fc.VISIBLE})
        self.assertNotIn(MARK, json.dumps(qs))

    @needs("tiktoken")
    def test_no_answer_field_reaches_the_model_when_answering(self):
        from src import llm

        self.poisoned()
        sent = []

        def chat(alias, messages, meta, **kw):
            sent.append(json.dumps([messages, meta]))
            return {"text": "Answer: x", "usage": {}, "latency_s": 0.0, "raw": {"choices": [{"finish_reason": "stop"}]}}

        for method in ("A+", "A+filter"):
            for q in fc.questions_of(method):
                fc.append(fc.RETRIEVAL / f"{method}.jsonl", {"condition": method, "qid": q["id"], "ranked_chunks": ["d000#0"]})
        with mock.patch.object(llm, "chat", chat), mock.patch.object(sys, "argv", ["x", "A+,A+filter"]):
            full_answer.main()
            full_answer.main()  # a second start has nothing left to do
        self.assertEqual(len(sent), 200)
        self.assertFalse([s for s in sent if MARK in s])
        rows = fc.stored(fc.ANSWERS)
        self.assertEqual(len({(r["condition"], r["qid"]) for r in rows}), 200)
        self.assertFalse([r for r in rows if {"strict", "gold_answer", "evidence_recall"} & set(r)])

    @needs("qdrant_client")
    def test_no_answer_field_reaches_the_filter_step(self):
        from scripts import run_vector
        from src import llm

        self.poisoned()
        sent = []
        ids = [c["chunk_id"] for c in pilot.load_jsonl(pilot.ROOT / "data/chunks.jsonl")]
        points = [types.SimpleNamespace(payload={"chunk_id": c}) for c in ids]
        client = types.SimpleNamespace(query_points=lambda *a, **k: types.SimpleNamespace(points=points))

        def record(result):
            def call(*args, **kw):
                sent.append(json.dumps([args, kw]))
                return result(args)
            return call

        with mock.patch.object(full_retrieve, "check_collection", lambda _: client), \
                mock.patch.object(llm, "chat", record(lambda a: {"text": '{"sources": [], "date_from": "2023-10-01", "date_to": null}'})), \
                mock.patch.object(llm, "embed", record(lambda a: [[0.0]])), \
                mock.patch.object(llm, "rerank", record(lambda a: [(i, -i) for i in range(len(a[1]))])):
            self.assertTrue(run_vector.models)
            full_retrieve.filtered()
        self.assertEqual(len(sent), 120)
        self.assertFalse([s for s in sent if MARK in s])
        self.assertEqual(len(fc.stored(fc.RETRIEVAL / "A+filter.jsonl")), 40)


class Storage(Folder):
    def test_changed_questions_stop_every_step(self):
        self.poisoned()
        with fc.QUESTIONS.open("a") as f:
            f.write("\n")
        self.assertRaises(SystemExit, fc.visible_questions)

    def test_methods_of_each_type(self):
        self.assertEqual({m: len(fc.questions_of(m)) for m in ("A+", "B-local", "C", "A+filter", "B-global", "A-wide")},
                         {"A+": 160, "B-local": 160, "C": 160, "A+filter": 40, "B-global": 40, "A-wide": 40})

    def test_finished_questions_are_skipped(self):
        path = self.dir / "x.jsonl"
        first = fc.missing(path, "A+filter")[0]
        fc.append(path, {"condition": "A+filter", "qid": first["id"]})
        self.assertEqual(len(fc.missing(path, "A+filter")), 39)

    def test_cap_and_lock(self):
        self.log(tokens=fc.CAP_TOKENS - 100)
        self.assertRaises(SystemExit, fc.guard, 101, "x")
        fc.guard(100, "x")
        with fc.one_step_at_a_time("first", 1):
            with self.assertRaises(SystemExit):
                with fc.one_step_at_a_time("second", 1):
                    pass
        self.assertEqual([s["step"] for s in fc.stored(self.dir / "steps.jsonl")], ["first"])

    def test_trace_since_ignores_an_unfinished_line(self):
        self.log()
        offset = fc.trace_size()
        self.log(tokens=7)
        with self.trace.open("a") as f:
            f.write('{"ok": tr')
        self.assertEqual([pilot.tokens(r) for r in fc.trace_since(offset)], [7])

    def test_one_failed_question_does_not_stop_the_others(self):
        seen = []

        def work(q):
            if q["id"] == "b":
                raise RuntimeError("no")
            seen.append(q["id"])

        full_retrieve.each([{"id": x} for x in "abc"], "A+", work)
        self.assertEqual(seen, ["a", "c"])
        self.assertEqual(fc.stored(fc.FAILURES)[0]["qid"], "b")


class NodeVectors(Folder):
    @needs("numpy")
    def test_nodes_are_paid_for_once_and_failed_calls_are_tried_again(self):
        import numpy as np

        calls = []

        class Base:
            def __init__(self, meta):
                self.meta = meta

            def _embed(self, texts):
                calls.append(texts)
                if len(calls) == 1:
                    raise OSError("dropped")
                return [[0.1, 1 / 3]] * len(texts)

        enc = full_retrieve.caching_encoder(Base, self.dir / "v")
        with mock.patch("time.sleep"):
            first = enc({"step": "embed_nodes"})._embed(["a", "b"])
        second = enc({"step": "embed_nodes"})._embed(["a", "b"])
        self.assertEqual(len(calls), 2)
        np.testing.assert_array_equal(first, second)
        enc({"step": "embed_query"})._embed(["a", "b"])
        self.assertEqual(len(calls), 3)


class Pairs(unittest.TestCase):
    def test_order_is_fixed_and_the_first_method_alternates(self):
        ids = [f"q{i}" for i in range(40)]
        order = full_global.pair_order(ids)
        self.assertEqual(order, full_global.pair_order(ids))
        self.assertEqual(sorted(q for q, _ in order), sorted(ids))
        self.assertNotEqual([q for q, _ in order], ids)
        self.assertEqual([m[0] for _, m in order], ["B-global", "A-wide"] * 20)

    def test_largest_fit(self):
        self.assertEqual(full_global.largest_fit(100, 55, lambda n: n * 10), 5)
        self.assertEqual(full_global.largest_fit(3, 1000, lambda n: n * 10), 3)
        self.assertEqual(full_global.largest_fit(9, 5, lambda n: n * 10), 0)
        dip = {4: 41, 5: 56, 6: 54}
        self.assertEqual(full_global.largest_fit(9, 55, lambda n: dip.get(n, n * 10)), 6)

    def test_expected_calls(self):
        empty, point = [{"answer": "", "score": 0}], [{"answer": "a", "score": 5}]
        self.assertEqual(full_global.expected_calls([empty, point, []]), 4)
        self.assertEqual(full_global.expected_calls([empty, []]), 2)
        self.assertEqual([full_global.is_empty(x) for x in (empty, [], point)], [True, True, False])


@needs("graphrag")
class Wide(Folder):
    @classmethod
    def setUpClass(cls):
        cls.eng, cls.chunks = full_global.b_engine(), full_global.load_chunks()
        cls.ids = list(cls.chunks)
        cls.budget = 40_000

    def wide(self):
        return full_global.wide_engine(self.ids, self.budget, self.chunks)

    def test_only_the_context_builder_differs(self):
        a = self.wide()
        self.assertEqual(set(vars(a)), set(vars(self.eng)))
        same = [k for k in vars(a) if k not in ("model", "tokenizer", "context_builder", "semaphore", "callbacks")]
        self.assertEqual({k: getattr(a, k) for k in same}, {k: getattr(self.eng, k) for k in same})
        self.assertIsInstance(a.context_builder, full_global.ChunkContext)

    def test_tables_hold_the_top_chunks_within_the_budget(self):
        import io

        import pandas as pd

        a = self.wide()
        tables = full_global.tables_of(a, "?")
        size = full_global.count(a.tokenizer, tables)
        used = a.context_builder.chunks
        self.assertEqual(used, self.ids[:len(used)])
        self.assertLessEqual(size, self.budget)
        self.assertGreater(size, 0.98 * self.budget)
        rows = pd.concat(pd.read_csv(io.StringIO(t), sep="|") for t in tables)
        self.assertEqual(list(rows.columns), ["id", "title", "content"])
        self.assertEqual(sorted(rows["id"]), sorted(self.chunks[c]["index"] for c in used))
        by_index = {c["index"]: c for c in self.chunks.values()}
        for i, title, content in rows.itertuples(index=False):
            self.assertEqual((title, content.split()), (by_index[i]["header"], by_index[i]["body"].split()))

    def test_no_answer_field_reaches_the_global_engine_and_failures_are_repeated(self):
        qs = {q["id"]: q for q in self.poisoned()}
        q = next(q for q in fc.questions_of("A-wide"))
        self.assertIn(MARK, json.dumps(qs[q["id"]]))
        sent, fail = [], [True]

        async def completion_async(messages, **kw):
            sent.append(str(messages))
            if fail and fail.pop():
                self.log(ok=False)
                raise RuntimeError("dropped")
            self.log()
            return "reply"

        async def gather(_):
            return '{"points": [{"description": "p", "score": 5}]}' if "Reports-" not in sent[-1] else ""

        import graphrag.query.structured_search.global_search.search as module

        real = full_global.wide_engine

        def fake_engine(*a):
            eng = real(*a)
            eng.model = types.SimpleNamespace(completion_async=completion_async)
            return eng

        async def reduce(self_, map_responses, query, **kw):
            await completion_async([query, [m.response for m in map_responses]])
            return types.SimpleNamespace(response="Answer: a; b", llm_calls=1, prompt_tokens=0, output_tokens=0,
                                         context_data="", context_text="")

        with mock.patch.object(full_global, "wide_engine", fake_engine), mock.patch.object(module, "gather_completion_response_async", gather), \
                mock.patch.object(module.GlobalSearch, "_reduce_response", reduce), mock.patch("time.sleep"):
            row = full_global.run_question(q, "A-wide", "hash", self.budget, self.chunks, {q["id"]: self.ids})
        self.assertFalse([s for s in sent if MARK in s])
        self.assertEqual((row["attempt"], row["answer_line"], row["complete"]), (2, "a; b", True))
        self.assertEqual(row["trace_tokens"], 10 * row["trace_calls"])
        self.assertEqual(len(fc.stored(fc.FAILURES)), 1)
        self.assertNotIn("strict", row)


if __name__ == "__main__":
    unittest.main()
