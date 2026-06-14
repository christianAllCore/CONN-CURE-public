"""CLI: python -m branches.adversarial_falsifier

Intenta REFUTAR cada candidato con pruebas de falsación computacionales y reporta
qué hipótesis sobreviven al escrutinio. Re-ejecutable. NO valida para laboratorio.
"""
from __future__ import annotations
import sys

from .report import write_reports


def main(argv: list[str]) -> int:
    print("[falsify] aplicando pruebas de refutación a los candidatos...")
    out = write_reports()
    c = out["counts"]
    if not c.get("generated"):
        print("[falsify] sin candidatos: corré el modelo APA / generá real_targets.csv.")
        print(f"[falsify] reporte: {out['summary']}")
        return 0
    print(f"[falsify] reportes:\n  {out['summary']}\n  {out['csv']}\n  {out['html']}")
    print(f"[falsify] veredictos: SOBREVIVEN={c['SURVIVES-SCRUTINY']} "
          f"DEBILITADAS={c['WEAKENED']} PROBABLES-FALSAS={c['LIKELY-FALSE']} "
          f"| lab-ready={c['lab_ready']}")
    print("[falsify] Sobrevivir al escrutinio NO es validado. NO valida para laboratorio.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
