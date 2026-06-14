"""CLI: python -m branches.wetlab_readiness

Construye la ficha de preparación pre-wet-lab por candidato: qué evidencia externa
falta y cuál es la pregunta experimental más barata para falsar primero.
Re-ejecutable. NUNCA declara lab-ready (define la pregunta, no el protocolo).
"""
from __future__ import annotations
import sys

from .report import write_reports


def main(argv: list[str]) -> int:
    print("[readiness] construyendo fichas de preparacion pre-wet-lab...")
    out = write_reports()
    c = out["counts"]
    if not c.get("generated"):
        print("[readiness] sin candidatos: corre el modelo APA / agente adversarial primero.")
        print(f"[readiness] reporte: {out['summary']}")
        return 0
    print(f"[readiness] reportes:\n  {out['summary']}\n  {out['csv']}\n  {out['html']}")
    print(f"[readiness] veredictos: NEEDS-EXTERNAL-EVIDENCE={c['NEEDS-EXTERNAL-EVIDENCE']} "
          f"WEAK-DEFER={c['WEAK-DEFER']} | lab-ready={c['lab_ready']}")
    print("[readiness] Define la PREGUNTA, no el protocolo. NUNCA lab-ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
