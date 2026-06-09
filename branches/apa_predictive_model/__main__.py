"""CLI: python -m branches.apa_predictive_model

Entrena el modelo transparente APA vs adrenal normal, reordena candidatos y
escribe los reportes. Re-ejecutable. NO valida para laboratorio.
"""
from __future__ import annotations
import sys

from .cross_dataset import available as second_available
from .cross_dataset import write_template as write_second_template
from .dossier import write_dossiers
from .report import write_reports


def main(argv: list[str]) -> int:
    if "--second-template" in argv:
        p = write_second_template()
        print(f"[apa_model] plantilla 2do dataset creada: {p}")
        print("[apa_model] Llenala con log2FC APA-vs-normal de OTRO estudio "
              "independiente y re-corre el modelo para activar la consistencia.")
        return 0
    if "--scout" in argv:
        from .fetch_second_dataset import main as scout_main
        return scout_main([])
    print("[apa_model] entrenando modelo transparente APA vs adrenal normal...")
    if second_available():
        print("[apa_model] 2do dataset detectado -> consistencia cross-dataset ACTIVA.")
    else:
        print("[apa_model] sin 2do dataset (consistencia = not_available). "
              "Descubrir online: ...fetch_second_dataset (--scout)")
    out = write_reports()
    dossier = write_dossiers()
    c = out["counts"]
    print(f"[apa_model] reportes:\n  {out['summary']}\n  {out['csv']}\n  {out['html']}\n  {dossier}")
    print(f"[apa_model] estados: RED={c['RED']} AMBER={c['AMBER-HYPOTHESIS']} "
          f"GREEN_COMP={c['GREEN-COMPUTATIONAL']} EXPERT={c['EXPERT-REVIEW-READY']} "
          f"| lab-ready={c['lab_ready']}")
    print("[apa_model] Re-ranking COMPUTACIONAL. NO valida para laboratorio.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
