"""Send the requests of one file to the gateway. Runs inside the gateway container, which holds the key.

Usage: dc.sh exec -T gateway python3 - NAME [LIMIT] < send.py
Reads /app/results/formal/calls/NAME.in.jsonl and appends to NAME.out.jsonl; answered ids are skipped.
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CALLS = Path("/app/results/formal/calls")
SEED = 160
MAX_TOKENS = 4096 # the limit that the answering step uses; without it the model can think for minutes
name, limit = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None
out = CALLS / f"{name}.out.jsonl"
done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
todo = [r for l in (CALLS / f"{name}.in.jsonl").read_text().splitlines() if (r := json.loads(l))["id"] not in done][:limit]


def send(row: dict) -> dict:
    body = {"model": "gen", "temperature": 0, "max_tokens": MAX_TOKENS, "messages": [{"role": "user", "content": row["prompt"]}],
            # Hidden thinking is off: in a trial of 12 memory questions it used 2,000 tokens per question and
            # left 3 answers empty at the limit. The prompts ask for a short visible reasoning instead.
            "chat_template_kwargs": {"enable_thinking": False},
            "seed": SEED,  # a changed seed also keeps the endpoint from replaying a stored answer
            "metadata": {"step": row["step"], "condition": "question_checks", "qid": row["id"][:60], "phase": "formal", "run_id": name}}
    req = urllib.request.Request("http://localhost:4000/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LITELLM_MASTER_KEY"]})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.load(r)
    return {"id": row["id"], "text": data["choices"][0]["message"]["content"] or "", "finish": data["choices"][0]["finish_reason"],
            "tokens": data["usage"]["total_tokens"]}


def safe(row: dict):
    try:
        return send(row)
    except Exception as e:  # one failed call must not lose the others; it is repeated on the next run
        print("failed", row["id"][:60], type(e).__name__, file=sys.stderr)


total = 0
with ThreadPoolExecutor(6) as pool, out.open("a", encoding="utf-8") as f:
    for res in pool.map(safe, todo):
        if res:
            total += res["tokens"]
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            f.flush()
print(json.dumps({"sent": len(todo), "tokens": total}))
