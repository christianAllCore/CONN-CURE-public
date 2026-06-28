"""Safe runtime loader for API keys (PHASE 2 support).

Reads keys from the EXISTING `multiagente_conn/.env` into `os.environ` at runtime. It NEVER copies
secrets into any new/tracked file and NEVER prints values. `multiagente_conn/` is a protected zone:
this module only READS its `.env`, it must never write inside that folder.

Usage:
    from branches.molecular_concept_constructor.key_loader import load_keys, has_key
    load_keys()                       # populates os.environ for missing keys
    if has_key("NCBI_API_KEY"): ...   # check availability without ever exposing the value
"""
from __future__ import annotations

import os
from pathlib import Path

# branches/molecular_concept_constructor/key_loader.py -> parents[2] == PA_GUI
DEFAULT_ENV = Path(__file__).resolve().parents[2] / "multiagente_conn" / ".env"


def load_keys(env_path: str | os.PathLike[str] = DEFAULT_ENV, override: bool = False) -> list[str]:
    """Parse KEY=VALUE lines into os.environ. Returns the NAMES loaded (never the values)."""
    loaded: list[str] = []
    p = Path(env_path)
    if not p.exists():
        return loaded
    for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line[:7].lower() == "export ":
            line = line[7:]
        name, _, value = line.partition("=")
        name = name.strip()
        value = value.strip().strip('"').strip("'")  # tolerate ` = ` spacing and quotes
        if not name:
            continue
        if override or not os.environ.get(name):
            os.environ[name] = value
        loaded.append(name)
    return loaded


def has_key(name: str) -> bool:
    """True if the key is present and non-empty (value never returned)."""
    return bool(os.environ.get(name))


def masked(name: str) -> str:
    """Safe-to-print indicator: '<set>' or '<missing>', never the secret itself."""
    return "<set>" if has_key(name) else "<missing>"
