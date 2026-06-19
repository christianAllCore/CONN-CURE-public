"""CLI: python -m branches.surfaceome_candidate_expansion [--fetch-hpa]

Busca candidatos potencialmente mejores que HTR4 (replicacion-first, gates estrictos).
--fetch-hpa: consulta HPA online para refrescar la evidencia de superficie del top.
NO promueve, NO valida, NO lab-ready.
"""
from __future__ import annotations
import sys

from .expand import write_reports


def main(argv: list[str]) -> int:
    fetch = "--fetch-hpa" in argv
    out = write_reports(fetch_hpa=fetch)
    print(f"[surfaceome] pool replicado: {out['pool_size']} genes")
    print(f"[surfaceome] superficie confirmada (HPA) en top: {out['confirmed_surface'] or 'ninguno'}")
    print(f"[surfaceome] reporte: {out['md']}")
    print("[surfaceome] Ningun candidato supera a HTR4 sin superficie+seguridad. "
          "Cheapest-first (IHC). NO lab-ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
