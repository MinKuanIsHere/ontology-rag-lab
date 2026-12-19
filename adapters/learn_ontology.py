"""Learn the ontology for C with the authors' text-ontology learner (src/txt_ontology_learning.py,
tiagocrz/KGs_for_Vertical_AI @ a1d324d), without editing it.

Its __main__ block runs on one hard-coded document. This adapter performs the same steps on the
study's ontology sample (data/ontology_sample.json: article bodies concatenated):
  1. classes from the whole text (prompt_step_1)
  2. individuals and relations per sentence (prompt_step_2), Turtle validation, up to 3 repairs
  3. clean_relations -> final Turtle -> save_and_validate_ttl
Only the model is replaced (module variable gpt41_nano -> gateway alias `extract-onto`), keeping the
learner's own temperature (0.3). Sentences are independent calls, so they run in parallel; results
are collected in sentence order. Output: work/ontology/results/ontologies/text/text_ontology.ttl

Usage (kg container): python3 adapters/learn_ontology.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.append("/opt/kgs")
os.environ.setdefault("NLTK_DATA", "/tmp/nltk_data")

import nltk  # noqa: E402

nltk.download("punkt", download_dir=os.environ["NLTK_DATA"], quiet=True)
nltk.download("punkt_tab", download_dir=os.environ["NLTK_DATA"], quiet=True)

from adapters.openai_compat import chat_model  # noqa: E402
from src import common  # noqa: E402

OUT_DIR = common.STUDY / "work/ontology"
STANDARD_PREFIXES = [
    "@prefix : <http://example.org#> .",
    '@prefix : <http://example.org/ontology#> .',
    "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
    "@prefix prov: <http://www.w3.org/ns/prov#> .",
    "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
    "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
    "@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
]


def load_learner():
    spec = importlib.util.spec_from_file_location("kgs_txt_ol", "/opt/kgs/src/txt_ontology_learning.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.gpt41_nano = chat_model("extract-onto", max_tokens=8192).bind(temperature=0.3)
    return mod


def main() -> None:
    lm = load_learner()
    sample = json.loads((common.STUDY / "data/ontology_sample.json").read_text(encoding="utf-8"))["doc_ids"]
    articles = {a["doc_id"]: a for a in common.load_jsonl(common.STUDY / "data/articles.jsonl")}
    raw = {a["url"]: a for a in json.loads((common.STUDY / "data/source/multihop-rag/corpus.json").read_text(encoding="utf-8"))}
    text_path = OUT_DIR / "sample.txt"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text_path.write_text("\n\n".join(raw[articles[d]["url"]]["body"] for d in sample), encoding="utf-8")
    text = lm.read_text_file(str(text_path))
    print(f"sample articles {len(sample)}, sentences {len(text)}", flush=True)

    t0 = time.perf_counter()
    response_1 = lm.get_azure_response(text, lm.prompt_step_1)
    if "```" in response_1:
        response_1 = "\n".join(lm.get_results_from_response(response_1))
    classes = lm.get_results_from_response(response_1)

    def one(i_sentence):
        i, sentence = i_sentence
        try:
            response_2 = lm.get_azure_response(sentence, lm.prompt_step_2, classes)
        except Exception as e:  # API error after client retries: skipped like an invalid sentence
            return i, False, None, 0, f"{type(e).__name__}: {str(e)[:120]}"
        with_prefixes = "\n".join(STANDARD_PREFIXES) + "\n" + "\n".join(lm.get_results_from_response(response_2))
        is_valid, error_message = lm.validate_turtle_string(with_prefixes)
        retries = 0
        while not is_valid and retries < 3:
            try:
                fix = lm.gpt41_nano.invoke(lm.build_validation_prompt(with_prefixes, error_message)).content
            except Exception as e:  # API error during repair: stop repairing this sentence
                return i, False, None, retries, f"{type(e).__name__}: {str(e)[:120]}"
            retries += 1
            is_valid, error_message = lm.validate_turtle_string(fix)
        return i, is_valid, (lm.get_results_from_response(response_2) if is_valid else None), retries, None

    with ThreadPoolExecutor(6) as ex:
        results = sorted(ex.map(one, enumerate(text)), key=lambda r: r[0])
    relations = [r[2] for r in results if r[1]]
    unsuccessful = [r[0] for r in results if not r[1]]
    api_errors = [r[4] for r in results if r[4]]

    ttl_output: list = []
    lm.clean_relations(relations, ttl_output)
    ttl_output = lm.get_results_from_response(ttl_output)
    ontology = "\n".join(STANDARD_PREFIXES) + "\n\n" + "\n".join(ttl_output)
    (OUT_DIR / "text_ontology.txt").write_text(ontology, encoding="utf-8")
    is_valid, error_message = lm.validate_turtle_string(ontology)
    cwd = os.getcwd()
    os.chdir(OUT_DIR)
    try:
        saved = lm.save_and_validate_ttl(ontology, filename="text_ontology.ttl") if is_valid else None
    finally:
        os.chdir(cwd)
    stats = {"articles": sample, "sentences": len(text), "valid_sentences": len(relations),
             "unsuccessful_sentences": len(unsuccessful), "api_error_sentences": len(api_errors),
             "api_error_examples": api_errors[:3], "retries": sum(r[3] for r in results),
             "final_turtle_valid": is_valid, "final_error": None if is_valid else str(error_message)[:300],
             "saved": str(saved) if saved else None, "seconds": round(time.perf_counter() - t0, 1)}
    (OUT_DIR / "learn_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
