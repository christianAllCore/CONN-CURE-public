"""Configuración tunable de la rama Teranóstica.

Controla cómo se clasifica la expresión (umbrales TPM/nTPM) y qué tan estricto
es el safety (si "medium" en órgano vital / adrenal normal cuenta como RED).
Editá `config.json` a mano o usá `python -m branches.theranostics.tune`.
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "config.json"

DEFAULTS: dict = {
    "tpm_thresholds": [1.0, 10.0, 50.0],     # <1 none, <10 low, <50 medium, >=50 high
    "vital_organ_medium_is_red": True,       # estricto (default auditoria): medium vital => RED
    "normal_adrenal_medium_is_red": True,    # estricto (default auditoria): medium adrenal => RED
    "diff_window_high": 1.0,   # log2(APA/normal) >= esto => ventana de contraste plausible
    "diff_window_red": 0.0,    # log2 <= esto (igual/mayor en normal) => sin ventana
}


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    try:
        if CONFIG_PATH.exists():
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def tpm_thresholds() -> tuple[float, float, float]:
    t = load_config().get("tpm_thresholds") or DEFAULTS["tpm_thresholds"]
    return (float(t[0]), float(t[1]), float(t[2]))
