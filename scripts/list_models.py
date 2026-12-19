"""List models on the provider endpoint (LLM_API_BASE); with --probe, test which serve chat / embeddings.

Usage: python3 scripts/list_models.py [--probe]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import config, provider  # noqa: E402

cfg = config.load()
config.require(cfg, "LLM_API_BASE", "LLM_API_KEY")
client = provider.Client(cfg)
models = client.models()
print(f"{len(models)} models at {cfg['LLM_API_BASE']}")
for m in sorted(models, key=lambda m: m.get("created", 0), reverse=True):
    line = f"  {m['id']:<55} created={m.get('created', '?')}  owned_by={m.get('owned_by', '?')}"
    if "--probe" in sys.argv:
        kinds = []
        try:
            client.embed(m["id"], ["probe"])
            kinds.append("embed")
        except Exception:
            pass
        try:
            client.chat(m["id"], [{"role": "user", "content": "Reply OK"}], max_tokens=5, temperature=0)
            kinds.append("chat")
        except Exception:
            pass
        line += f"  [{','.join(kinds) or 'none'}]"
    print(line)
