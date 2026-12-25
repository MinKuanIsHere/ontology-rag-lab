"""Compare the pilot's ranked chunks for three old questions with the finished study's records."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402
from retrieve import OLD_QIDS, OUT_DIR  # noqa: E402


def load(path: Path) -> dict:
    out = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if any(f'"qid": "{q}"' in line[:60] for q in OLD_QIDS):
                r = json.loads(line)
                out[r["qid"]] = r
    return out


def main() -> None:
    for new_name, old_name in (("A+", "A+"), ("B-local", "B"), ("C", "C")):
        path = OUT_DIR / f"{new_name}.jsonl"
        if not path.exists():
            print(f"{new_name}: not retrieved yet")
            continue
        new, old = load(path), load(pilot.ROOT / f"work/retrieval/{old_name}.jsonl")
        for q in OLD_QIDS:
            a, b = new[q]["ranked_chunks"], old[q]["ranked_chunks"]
            first = next((i + 1 for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
            same_ctx = [i["text"] for i in new[q]["items"]] == [i["text"] for i in old[q]["items"]]
            print(f"{new_name:<8}{q}  ranked {len(a)} vs {len(b)}; identical {a == b}; top-10 identical {a[:10] == b[:10]}; "
                  f"top-10 overlap {len(set(a[:10]) & set(b[:10]))}/{len(b[:10])}; first difference at rank {first}; "
                  f"context items identical {same_ctx}")


if __name__ == "__main__":
    main()
