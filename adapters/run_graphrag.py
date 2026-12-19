"""Pipeline B: the official graphrag package (3.3.0), local search, through the LiteLLM gateway.

Setup (work/graphrag): `graphrag init` defaults (prompts, entity types, gleanings, community
settings) with only these changes, all needed to run in this study:
  - models: completion `extract-b`, embedding `embed-b` on the gateway, temperature 0;
  - input: one file per shared chunk, and chunk size 400 / overlap 0, so each shared chunk
    becomes exactly one text unit (checked after indexing);
  - local_search.max_context_tokens = the study's context cap;
  - concurrent_requests 12 (default 25), so several indexing jobs do not overload the API.
Retrieval calls the local-search context builder only (the same object graphrag's own search
uses), not graphrag's answer generation; the context goes to the shared generator.

Usage (graphrag container):
  python3 adapters/run_graphrag.py index
  python3 adapters/run_graphrag.py retrieve [--qids ...]
"""
from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pandas as pd  # noqa: E402

from src import common  # noqa: E402

ROOT_DIR = common.STUDY / "work/graphrag"
COMMUNITY_LEVEL = 2
CAP = int(common.experiment()["design"]["context_token_cap"])
CHUNKS = common.chunks()
# graphrag re-chunks each input file; a size above the longest shared chunk keeps one text unit per file.
GR_CHUNK = 400 if max(c.get("n_tokens", 0) for c in CHUNKS) < 300 else 1200

SETTINGS = f"""
concurrent_requests: 12

completion_models:
  default_completion_model:
    model_provider: openai
    model: extract-b
    api_base: http://gateway:4000/v1
    auth_method: api_key
    api_key: ${{LITELLM_MASTER_KEY}}
    call_args:
      temperature: 0
    retry:
      type: exponential_backoff

embedding_models:
  default_embedding_model:
    model_provider: openai
    model: embed-b
    api_base: http://gateway:4000/v1
    auth_method: api_key
    api_key: ${{LITELLM_MASTER_KEY}}
    retry:
      type: exponential_backoff

input:
  type: text

chunking:
  type: tokens
  size: {GR_CHUNK}
  overlap: 0
  encoding_model: o200k_base

input_storage:
  type: file
  base_dir: "input"
output_storage:
  type: file
  base_dir: "output"
reporting:
  type: file
  base_dir: "logs"
cache:
  type: json
  storage:
    type: file
    base_dir: "cache"
vector_store:
  type: lancedb
  db_uri: output/lancedb

embed_text:
  embedding_model_id: default_embedding_model
extract_graph:
  completion_model_id: default_completion_model
  prompt: "prompts/extract_graph.txt"
  entity_types: [organization,person,geo,event]
  max_gleanings: 1
summarize_descriptions:
  completion_model_id: default_completion_model
  prompt: "prompts/summarize_descriptions.txt"
  max_length: 500
extract_graph_nlp:
  text_analyzer:
    extractor_type: regex_english
cluster_graph:
  max_cluster_size: 10
extract_claims:
  enabled: false
  completion_model_id: default_completion_model
  prompt: "prompts/extract_claims.txt"
  description: "Any claims or facts that could be relevant to information discovery."
  max_gleanings: 1
community_reports:
  completion_model_id: default_completion_model
  graph_prompt: "prompts/community_report_graph.txt"
  text_prompt: "prompts/community_report_text.txt"
  max_length: 2000
  max_input_length: 8000
snapshots:
  graphml: false
  embeddings: false

local_search:
  completion_model_id: default_completion_model
  embedding_model_id: default_embedding_model
  prompt: "prompts/local_search_system_prompt.txt"
  max_context_tokens: {CAP}
global_search:
  completion_model_id: default_completion_model
  map_prompt: "prompts/global_search_map_system_prompt.txt"
  reduce_prompt: "prompts/global_search_reduce_system_prompt.txt"
  knowledge_prompt: "prompts/global_search_knowledge_system_prompt.txt"
drift_search:
  completion_model_id: default_completion_model
  embedding_model_id: default_embedding_model
  prompt: "prompts/drift_search_system_prompt.txt"
  reduce_prompt: "prompts/drift_search_reduce_prompt.txt"
basic_search:
  completion_model_id: default_completion_model
  embedding_model_id: default_embedding_model
  prompt: "prompts/basic_search_system_prompt.txt"
"""


def setup() -> None:
    if not (ROOT_DIR / "prompts").exists():
        ROOT_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run(["graphrag", "init", "--root", str(ROOT_DIR), "-m", "extract-b", "-e", "embed-b", "--force"],
                       check=True, capture_output=True)
    (ROOT_DIR / "settings.yaml").write_text(SETTINGS.lstrip(), encoding="utf-8")
    inp = ROOT_DIR / "input"
    shutil.rmtree(inp, ignore_errors=True)
    inp.mkdir(parents=True)
    for c in CHUNKS:
        (inp / f"chunk_{c['index']}.txt").write_text(c["text"], encoding="utf-8")


def index() -> dict:
    setup()
    t0 = time.perf_counter()
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    proc = subprocess.run(["graphrag", "index", "--root", str(ROOT_DIR)], capture_output=True, text=True)
    seconds = time.perf_counter() - t0
    finished = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (ROOT_DIR / "index_stdout.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    if proc.returncode != 0:
        raise SystemExit(f"graphrag index failed (exit {proc.returncode}); see work/graphrag/index_stdout.log")
    out = ROOT_DIR / "output"
    tables = {n: pd.read_parquet(out / f"{n}.parquet") for n in
              ["documents", "text_units", "entities", "relationships", "communities", "community_reports"]}
    tu_chunk = text_unit_to_chunk(tables)
    stats = {"seconds": round(seconds, 1), "started_utc": started, "finished_utc": finished,
             **{n: len(t) for n, t in tables.items()},
             "text_units_mapped_1to1": len(tu_chunk) == len(CHUNKS) and len(set(tu_chunk.values())) == len(CHUNKS)}
    (ROOT_DIR / "index_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def text_unit_to_chunk(tables: dict) -> dict:
    titles = dict(zip(tables["documents"]["id"], tables["documents"]["title"]))
    out = {}
    for _, r in tables["text_units"].iterrows():
        doc_ids = r["document_id"] if "document_id" in r else r.get("document_ids")
        doc_id = doc_ids if isinstance(doc_ids, str) else list(doc_ids)[0]
        title = titles[doc_id]
        out[r["id"]] = CHUNKS[int(Path(title).stem.split("_")[-1])]["chunk_id"]
    return out


def retrieve(questions: list[dict]) -> list[dict]:
    from graphrag.config.embeddings import entity_description_embedding
    from graphrag.config.load_config import load_config
    from graphrag.query.factory import get_local_search_engine
    from graphrag.query.indexer_adapters import (read_indexer_entities, read_indexer_relationships,
                                                 read_indexer_reports, read_indexer_text_units)
    from graphrag.utils.api import get_embedding_store

    config = load_config(root_dir=ROOT_DIR)
    out = ROOT_DIR / "output"
    t = {n: pd.read_parquet(out / f"{n}.parquet") for n in
         ["documents", "text_units", "entities", "relationships", "communities", "community_reports"]}
    tu_chunk = text_unit_to_chunk(t)
    hr_tu = dict(zip(t["text_units"]["human_readable_id"].astype(str), t["text_units"]["id"]))
    ent_tus = dict(zip(t["entities"]["human_readable_id"].astype(str), t["entities"]["text_unit_ids"]))
    rel_tus = dict(zip(t["relationships"]["human_readable_id"].astype(str), t["relationships"]["text_unit_ids"]))

    engine = get_local_search_engine(
        config=config,
        reports=read_indexer_reports(t["community_reports"], t["communities"], COMMUNITY_LEVEL),
        text_units=read_indexer_text_units(t["text_units"]),
        entities=read_indexer_entities(t["entities"], t["communities"], COMMUNITY_LEVEL),
        relationships=read_indexer_relationships(t["relationships"]),
        covariates={"claims": []},
        description_embedding_store=get_embedding_store(config=config.vector_store,
                                                        embedding_name=entity_description_embedding),
        response_type="multiple paragraphs",
    )
    rows = []
    for q in questions:
        steps = common.Steps()
        with steps.step("local_search_build_context", max_context_tokens=CAP) as rec:
            res = engine.context_builder.build_context(query=q["question"], **engine.context_builder_params)
            if asyncio.iscoroutine(res):
                res = asyncio.run(res)
            rec["detail"]["sections"] = {k: len(v) for k, v in res.context_records.items()}
        items, ranked_src, ranked_ent = [], [], []
        recs = res.context_records
        for section, prefix in [("reports", "rep"), ("entities", "ent"), ("relationships", "rel"), ("sources", "src")]:
            df = recs.get(section)
            if df is None or len(df) == 0:
                continue
            for _, r in df.iterrows():
                rid = str(r["id"])
                text = " | ".join(f"{k}: {v}" for k, v in r.items() if k not in ("id", "in_context"))
                if section == "sources":
                    chunk = tu_chunk.get(hr_tu.get(rid, rid))
                    src = [chunk] if chunk else []
                    ranked_src += src
                    items.append({"id": chunk or f"src{rid}", "text": text, "source_chunks": src})
                    continue
                tus = ent_tus.get(rid) if section == "entities" else rel_tus.get(rid) if section == "relationships" else None
                src = common.dedupe(tu_chunk[x] for x in (list(tus) if tus is not None else []) if x in tu_chunk)
                if section == "entities":
                    ranked_ent += src
                items.append({"id": f"{prefix}{rid}", "text": text, "source_chunks": src})
        rows.append({"condition": "B", "qid": q["id"], "question": q["question"],
                     "ranked_chunks": common.dedupe(ranked_src + ranked_ent), "rank_source": "native",
                     "items": items, "graphrag_context_text": res.context_chunks
                     if isinstance(res.context_chunks, str) else "\n".join(res.context_chunks),
                     "steps": steps.items})
    return rows


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "index":
        print("index:", index(), flush=True)
    elif cmd == "retrieve":
        print("wrote", common.write_retrieval("B", retrieve(common.select_questions(sys.argv))), flush=True)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
