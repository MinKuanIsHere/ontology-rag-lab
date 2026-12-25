"""One tiny call per gateway alias, to confirm that every model is still served (lab container)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402,F401

from src import llm  # noqa: E402

META = {"phase": "check", "condition": "check", "step": "model_check"}


def main() -> None:
    failed = 0
    for alias in ("gen", "extract", "extract-b", "extract-c", "judge", "embed", "embed-b", "rerank"):
        try:
            if alias == "rerank":
                out = llm.rerank("capital of France", ["Paris is the capital of France.", "Cats sleep."], meta=META)
            elif alias.startswith("embed"):
                out = llm._post("/v1/embeddings", {"model": alias, "input": ["hello"], "metadata": META})["data"]
                out = f"vector of {len(out[0]['embedding'])}"
            else:
                r = llm.chat(alias, [{"role": "user", "content": "Reply with the word ok."}], meta=META, max_tokens=512)
                out = repr(r["text"][:40])
            print(f"{alias:<10} OK   {out}")
        except Exception as e:  # report every alias before stopping
            failed += 1
            print(f"{alias:<10} FAIL {type(e).__name__}: {str(e)[:200]}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
