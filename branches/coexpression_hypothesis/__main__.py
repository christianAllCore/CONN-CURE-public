"""CLI: python -m branches.coexpression_hypothesis [--genome-wide] [--fetch-platform]

Mide la co-expresión de cada gen con el eje de enfermedad (CYP11B2) en GSE64957 y
escribe hipótesis priorizadas de "guilt-by-association". Re-ejecutable.
NO valida para laboratorio (correlación, no presentación).

  (sin flags)       -> co-expresión sobre los 12 genes-semilla (rápido, offline).
  --fetch-platform  -> descarga (opt-in) la anotación completa GPL10739 (red).
  --genome-wide     -> barrido sobre TODO el transcriptoma (necesita --fetch-platform
                       antes). Devuelve candidatos NUEVOS fuera de la semilla.
"""
from __future__ import annotations
import sys

from .report import write_genome_wide_reports, write_module_reports, write_reports


def main(argv: list[str]) -> int:
    if "--fetch-platform" in argv:
        from .fetch_platform import main as fetch_main
        rc = fetch_main([])
        if rc != 0 or "--genome-wide" not in argv:
            return rc

    if "--module" in argv:
        print("[coexpr] EJE DENOISED (module eigengene) — eje robusto vs ruido de n pequeño...")
        m = write_module_reports(module_k=60, min_abs_corr=0.5, fdr_alpha=0.10)
        if not m.get("available"):
            print(f"[coexpr] module no disponible: {m.get('reason')}")
            print("[coexpr] corré primero: python -m branches.coexpression_hypothesis --fetch-platform")
            return 1
        import json as _json
        from .report import MOD_SUMMARY as _M
        s = _json.loads(_M.read_text(encoding="utf-8"))
        print(f"[coexpr] reportes:\n  {m['summary']}\n  {m['html']}")
        print(f"[coexpr] MÓDULO del eje ({s.get('module_size')} genes, contexto): "
              f"{', '.join(s.get('module_genes', [])[:12])}...")
        print(f"[coexpr] genes FUERA del módulo testeados={s.get('n_genes_tested')} · "
              f"FDR-significativos (q<{s.get('fdr_alpha')})={s.get('n_fdr_significant')} (honesto)")
        print("[coexpr] El módulo es el eje denoised (correlación, NO presentación). Si 0 "
              "fuera del módulo pasan FDR, el límite es el tamaño muestral, no el método. NUNCA lab-ready.")
        return 0

    if "--genome-wide" in argv:
        print("[coexpr] barrido GENOME-WIDE de co-expresión con el eje CYP11B2...")
        print("[coexpr] red AMPLIA (|r|>=0.5) + FDR Benjamini-Hochberg por candidato.")
        gw = write_genome_wide_reports(top_n=40, min_abs_corr=0.5, only_new=True,
                                       fdr_alpha=0.10)
        if not gw.get("available"):
            print(f"[coexpr] genome-wide no disponible: {gw.get('reason')}")
            print("[coexpr] corré primero: python -m branches.coexpression_hypothesis --fetch-platform")
            return 1
        import json as _json
        from .report import GW_SUMMARY as _S
        s = _json.loads(_S.read_text(encoding="utf-8"))
        print(f"[coexpr] reportes genome-wide:\n  {gw['summary']}\n  {gw['csv']}\n  {gw['html']}")
        print(f"[coexpr] genes testeados={s.get('n_genes_tested')} · "
              f"pool |r|>=0.5={s.get('n_candidates_raw')} · "
              f"FDR-significativos (q<{s.get('fdr_alpha')})={s.get('n_fdr_significant')} · "
              f"mostrados={gw['n_candidates']}")
        print("[coexpr] Abanico AMPLIADO con ruido CONTROLADO (q-valor). Correlación, "
              "NO presentación. NO valida para laboratorio.")
        return 0

    print("[coexpr] midiendo co-expresión con el eje CYP11B2 en GSE64957...")
    out = write_reports()
    c = out["counts"]
    if not c.get("generated"):
        print("[coexpr] sin datos: GSE64957 / probe-map ausentes o sin clases.")
        print(f"[coexpr] reporte: {out['summary']}")
        return 0
    print(f"[coexpr] reportes:\n  {out['summary']}\n  {out['csv']}\n  {out['html']}")
    print(f"[coexpr] hipótesis: EXPERT={c['EXPERT-REVIEW-READY']} "
          f"AMBER={c['AMBER-HYPOTHESIS']} WEAK={c['WEAK-HYPOTHESIS']} "
          f"DISCARD={c['DISCARD-HYPOTHESIS']} | lab-ready={c['lab_ready']}")
    print("[coexpr] Correlación con el eje, NO presentación. NO valida para laboratorio.")
    print("[coexpr] Para MÁS candidatos (todo el transcriptoma): --fetch-platform --genome-wide")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
