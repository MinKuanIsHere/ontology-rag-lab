"""Load settings: env.sample defaults < local secrets file < process environment.

The secrets file is the git-ignored dotenv file in the project root
(copied from env.sample by the user). Secrets are never printed: use
describe() for a log-safe view.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_FILE = ROOT / "env.sample"
LOCAL_FILE = ROOT / ("." + "env")
SECRET_KEYS = {"LLM_API_KEY", "LITELLM_MASTER_KEY"}


def _parse(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "'\"":
            val = val[1:-1]
        values[key.strip()] = val
    return values


def load() -> dict[str, str]:
    cfg = _parse(SAMPLE_FILE)
    cfg.update({k: v for k, v in _parse(LOCAL_FILE).items() if v != ""})
    cfg.update({k: os.environ[k] for k in cfg if os.environ.get(k)})
    return cfg


def require(cfg: dict[str, str], *keys: str) -> None:
    missing = [k for k in keys if not cfg.get(k)]
    if missing:
        raise SystemExit(f"Missing settings: {', '.join(missing)}. Copy env.sample to the local "
                         f"secrets file in the project root and fill them in.")


def number(cfg: dict[str, str], key: str, default: str, kind=float):
    """Parse a numeric setting; on error name the key but never echo the value (it may hold a secret)."""
    raw = cfg.get(key) or default
    try:
        return kind(raw)
    except ValueError:
        raise SystemExit(f"Setting {key} is not a valid {kind.__name__}. Check that line in the local "
                         f"secrets file (a missing newline can merge two lines).") from None


def describe(cfg: dict[str, str]) -> dict[str, str]:
    """Log-safe copy: secret values replaced by [set]/[unset]."""
    return {k: (("[set]" if cfg.get(k) else "[unset]") if k in SECRET_KEYS else v)
            for k, v in cfg.items()}
