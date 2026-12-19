"""Gzip the gateway traces for publishing (the raw file is over GitHub's 100 MB limit).

Host names inside error messages (e.g. "Cannot connect to host <name>:443") are replaced by
<provider-host>, so the published trace does not reveal which API endpoint served the models.
Only the "error" field is touched; prompts, outputs, tokens and timings are kept as logged.

Writes results/traces.jsonl.gz (and results/traces_aborted_attempt.jsonl.gz when that file exists).
Usage: python3 scripts/pack_traces.py
"""
import gzip
import json
import re
from pathlib import Path

RES = Path(__file__).resolve().parent.parent / "results"
HOST = re.compile(r"(?<=host )[a-z0-9.-]+\.[a-z]{2,}|(?<=://)[a-z0-9.-]+\.[a-z]{2,}", re.I)  # "host X:443", "https://X/"
IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")  # "Connect call failed ('<ip>', 443)" also reveals the endpoint
TEAM = re.compile(r"(?<=for team: )[0-9a-f-]{36}", re.I)  # the provider-side account ID in rate-limit errors


def redact(row: dict) -> int:
    err = row.get("error")
    if not isinstance(err, str):
        return 0
    err, a = HOST.subn("<provider-host>", err)
    err, b = IP.subn("<provider-ip>", err)
    row["error"], c = TEAM.subn("<team-id>", err)
    return a + b + c


def main() -> None:
    for name in ("traces.jsonl", "traces_aborted_attempt.jsonl"):
        src = RES / name
        if not src.exists():
            continue
        rows, n = [], 0
        for line in src.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                n += redact(row)
                rows.append(json.dumps(row, ensure_ascii=False))
        with gzip.open(RES / (name + ".gz"), "wt", encoding="utf-8", compresslevel=9) as f:
            f.write("\n".join(rows) + "\n")
        print(f"{name}: {len(rows)} rows, {n} host names redacted -> {name}.gz")


if __name__ == "__main__":
    main()
