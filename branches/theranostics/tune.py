"""tune.py — ver/editar la config de safety de la rama Teranóstica.

Uso:
  python -m branches.theranostics.tune                     # muestra config actual
  python -m branches.theranostics.tune --tpm 1,5,25        # umbrales TPM (none/low/med/high)
  python -m branches.theranostics.tune --strict-vital on   # medium en órgano vital => RED
  python -m branches.theranostics.tune --strict-adrenal on # medium en adrenal normal => RED
  python -m branches.theranostics.tune --reset             # vuelve a defaults

Tras tunear, "Actualizar mapa" o los fetch_* re-aplican los nuevos umbrales.
"""
from __future__ import annotations
import json
import sys

from .config import load_config, save_config, DEFAULTS


def _truthy(v: str) -> bool:
    return str(v).strip().lower() in {"on", "true", "1", "yes", "si", "sí"}


def apply_args(argv: list[str]) -> dict:
    cfg = load_config()
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--tpm" and i + 1 < len(argv):
            i += 1
            parts = [float(x) for x in argv[i].split(",")][:3]
            if len(parts) == 3:
                cfg["tpm_thresholds"] = parts
        elif a == "--strict-vital" and i + 1 < len(argv):
            i += 1
            cfg["vital_organ_medium_is_red"] = _truthy(argv[i])
        elif a == "--strict-adrenal" and i + 1 < len(argv):
            i += 1
            cfg["normal_adrenal_medium_is_red"] = _truthy(argv[i])
        elif a == "--reset":
            cfg = dict(DEFAULTS)
        i += 1
    return cfg


def main(argv: list[str]) -> int:
    changed = bool(argv)
    cfg = apply_args(argv)
    if changed:
        save_config(cfg)
    print("[tune] Guardado:" if changed else "[tune] Config actual:")
    print(json.dumps(cfg, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
