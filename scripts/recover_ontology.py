"""Recover the parseable Turtle from the authors' learner output (deviation D-onto, RESEARCH_LOG).

The authors' txt_ontology_learning.py appends the unrepaired response after a successful
repair, so LLM prose ends up inside the final Turtle and the whole file fails to parse.
We do not change their code; we salvage its output with a fixed rule:

  1. Collect every @prefix declaration; on a conflict keep the first binding
     (the cleaner identifies elements by local name, so the choice does not change counts).
  2. Split the body into statements: a statement ends on a line whose last character is '.'.
  3. Parse each statement alone under the prefix header. If it fails, drop leading lines one
     at a time (prose precedes Turtle in the observed failures) and keep the first suffix
     that parses. Otherwise drop the statement.
  4. Union the kept statements and write Turtle.

Usage (lab container): python3 scripts/recover_ontology.py
"""
import json
import re
from pathlib import Path

from rdflib import Graph

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "work/ontology/text_ontology.txt"
OUT = STUDY / "work/ontology/text_ontology_recovered.ttl"
STATS = STUDY / "work/ontology/recover_stats.json"
PREFIX = re.compile(r"^\s*@prefix\s+([A-Za-z0-9_-]*):\s*<([^>]*)>\s*\.\s*$")
MAX_LINES = 40


def main() -> None:
    lines = SRC.read_text(encoding="utf-8").splitlines()
    prefixes: dict[str, str] = {}
    conflicts = set()
    body = []
    for ln in lines:
        m = PREFIX.match(ln)
        if m:
            p, iri = m.groups()
            if p in prefixes and prefixes[p] != iri:
                conflicts.add(p)
            prefixes.setdefault(p, iri)
        else:
            body.append(ln)
    header = "".join(f"@prefix {p}: <{iri}> .\n" for p, iri in prefixes.items())

    def parses(text: str, g: Graph) -> bool:
        tmp = Graph()
        try:
            tmp.parse(data=header + text, format="turtle")
        except Exception:
            return False
        g += tmp  # merge only after a full parse, so a failed parse adds nothing
        return True

    out = Graph()
    stats = {"lines": len(lines), "statements": 0, "kept_whole": 0, "kept_after_trim": 0,
             "dropped": 0, "trimmed_lines": 0, "prefix_conflicts": sorted(conflicts),
             "prefixes": prefixes, "dropped_examples": []}
    buf: list[str] = []

    def flush() -> None:
        if not any(x.strip() for x in buf):
            return
        stats["statements"] += 1
        text = "\n".join(buf) + "\n"
        if parses(text, out):
            stats["kept_whole"] += 1
            return
        for i in range(1, min(len(buf), MAX_LINES)):
            if parses("\n".join(buf[i:]) + "\n", out):
                stats["kept_after_trim"] += 1
                stats["trimmed_lines"] += i
                return
        stats["dropped"] += 1
        if len(stats["dropped_examples"]) < 10:
            stats["dropped_examples"].append(text[:300])

    for ln in body:
        buf.append(ln)
        if ln.rstrip().endswith("."):
            flush()
            buf = []
    flush()

    out.serialize(OUT, format="turtle")
    stats["triples"] = len(out)
    STATS.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in stats.items() if k not in ("dropped_examples", "prefixes")}, indent=2))


if __name__ == "__main__":
    main()
