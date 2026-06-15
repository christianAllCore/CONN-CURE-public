"""workflow_config.py — Parametros operativos de los agentes, editables desde la GUI.

Antes estaban hardcodeados en cada agente (top_n, umbrales, FLAT...). Ahora viven en
un JSON (workflow_config.json en la raiz del proyecto) que la GUI puede editar. Los
agentes los leen con get() y SIEMPRE caen a un DEFAULT seguro si el archivo falta o
esta corrupto -> sin crash y sin cambio de comportamiento por defecto.

Reglas: validacion por rango/tipo; reset_to_defaults; nunca secretos aqui (las API
keys siguen en .env). NO toca multiagente_conn ni el scorer.

Uso:
    from branches.workflow_config import get
    top_n = get("genome_wide_top_n")
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "workflow_config.json"

# Valores por defecto = comportamiento ACTUAL (si no hay JSON, todo igual que antes).
DEFAULTS: dict = {
    "genome_wide_top_n": 120,          # tamano del embudo de descubrimiento
    "genome_wide_min_abs_corr": 0.5,   # |r| minimo para entrar al pool de co-expresion
    "genome_wide_fdr_alpha": 0.10,     # q-valor (FDR Benjamini-Hochberg) para 'significativo'
    "cross_dataset_flat": 0.15,        # |log2FC| por debajo = senal 'plana' (no concluyente)
    "convergence_coexpr_threshold": 45,  # score de eje >= esto cuenta como linea co_expression
}

# Validacion: (tipo, minimo, maximo). Fuera de rango -> se ignora y usa default.
SPEC: dict = {
    "genome_wide_top_n": (int, 10, 2000),
    "genome_wide_min_abs_corr": (float, 0.1, 0.95),
    "genome_wide_fdr_alpha": (float, 0.001, 0.5),
    "cross_dataset_flat": (float, 0.0, 3.0),
    "convergence_coexpr_threshold": (int, 0, 100),
}


def _coerce(key: str, raw) -> object:
    """Convierte y valida un valor; si falla, devuelve el default."""
    typ, lo, hi = SPEC[key]
    try:
        val = typ(raw)
    except (TypeError, ValueError):
        return DEFAULTS[key]
    if val < lo or val > hi:
        return DEFAULTS[key]
    return val


def load() -> dict:
    """DEFAULTS sobreescritos por el JSON (validado). Nunca crashea."""
    out = dict(DEFAULTS)
    try:
        if CONFIG_PATH.exists():
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for k in DEFAULTS:
                    if k in data:
                        out[k] = _coerce(k, data[k])
    except Exception:  # noqa: BLE001 - JSON corrupto -> defaults
        return dict(DEFAULTS)
    return out


def get(key: str):
    """Valor actual de un parametro (validado, con fallback a default)."""
    return load().get(key, DEFAULTS.get(key))


def validate(values: dict) -> dict:
    """Devuelve un dict solo con claves conocidas, todas coaccionadas/validadas."""
    return {k: _coerce(k, values[k]) for k in DEFAULTS if k in values}


def save(values: dict) -> dict:
    """Persiste (merge con lo actual) tras validar. Devuelve el dict final guardado."""
    current = load()
    current.update(validate(values))
    CONFIG_PATH.write_text(json.dumps(current, indent=2, ensure_ascii=False),
                           encoding="utf-8")
    return current


def reset_to_defaults() -> dict:
    """Borra el JSON -> vuelven a regir los DEFAULTS. Nunca crashea."""
    try:
        if CONFIG_PATH.exists():
            CONFIG_PATH.unlink()
    except Exception:  # noqa: BLE001
        pass
    return dict(DEFAULTS)
