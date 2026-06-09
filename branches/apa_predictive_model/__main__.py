"""CLI: python -m branches.apa_predictive_model

Entrena el modelo transparente APA vs adrenal normal, reordena candidatos y
escribe los reportes. Re-ejecutable. NO valida para laboratorio.
"""
from __future__ import annotations
import sys

from .report import write_reports


def main(argv: list[str]) -> int:
    print("[apa_model] entrenando modelo transparente APA vs adrenal normal...")
    out = write_reports()
    c = out["counts"]
    print(f"[apa_model] reportes:\n  {out['summary']}\n  {out['csv']}\n  {out['html']}")
    print(f"[apa_model] estados: RED={c['RED']} AMBER={c['AMBER-HYPOTHESIS']} "
          f"GREEN_COMP={c['GREEN-COMPUTATIONAL']} EXPERT={c['EXPERT-REVIEW-READY']} "
          f"| lab-ready={c['lab_ready']}")
    print("[apa_model] Re-ranking COMPUTACIONAL. NO valida para laboratorio.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
