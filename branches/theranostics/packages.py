"""packages.py — 3 PAQUETES PRESENTABLES a laboratorio (reencuadre honesto).

NO busca "candidato seguro". Organiza el estado in silico en 3 preguntas
presentables a un experto/lab, cada una con: pregunta, salida, estado y la
SIGUIENTE evidencia requerida. Genera docs/PRESENTABLE_PACKAGES.md con conteos
en vivo del portafolio. Re-ejecutable.

Uso:  python -m branches.theranostics.packages
"""
from __future__ import annotations
import csv
from pathlib import Path

from .report import run_default_analysis

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
HPA_CROSS = HERE / "examples" / "hpa_crosscheck.csv"
OUT = ROOT / "docs" / "PRESENTABLE_PACKAGES.md"


def _hpa_counts() -> tuple[int, int, int, int]:
    """(yes, no, unknown, total) desde el cross-check de HPA si existe."""
    if not HPA_CROSS.exists():
        return 0, 0, 0, 0
    yes = no = unk = 0
    with HPA_CROSS.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        v = (r.get("hpa_plasma_membrane") or "").strip().lower()
        if v == "yes":
            yes += 1
        elif v == "no":
            no += 1
        else:
            unk += 1
    return yes, no, unk, len(rows)


def build_text() -> str:
    a = run_default_analysis()
    rows = a.get("candidate_rows", [])
    port = a.get("portfolio", {})
    primary = int(port.get("primary", 0) or 0)
    generated = int(port.get("generated", 0) or 0)
    diag = [r["gene"] for r in rows
            if r.get("imaging_status") in ("AMBER", "GREEN")]
    diag_txt = ", ".join(diag) if diag else "ninguno con contraste suficiente"
    yes, no_, unk, total = _hpa_counts()

    L = []
    L.append("# Paquetes PRESENTABLES a laboratorio (reencuadre honesto)")
    L.append("")
    L.append("> Señal in silico, hypothesis-generating. NO es evidencia biológica "
             "confirmada. No se afirma una solución médica ni un candidato seguro. "
             "El objetivo NO es forzar un GREEN, sino dejar 3 preguntas claras y "
             "falsables para un experto/lab.")
    L.append("")
    L.append("## Resumen para la GUI / portada")
    L.append(f"- **Candidatos seguros (lab-ready): 0** (de {generated} hipótesis generadas; "
             f"{primary} primarios).")
    L.append("- **Hipótesis presentables: SÍ** (3 paquetes abajo).")
    L.append("- **Siguiente evidencia requerida: MS / IHC / 2º dataset APA / Dimensión 5.**")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## Paquete 1 — MS-inmunopeptidómica (péptido-HLA)")
    L.append("- **Pregunta:** ¿estos péptidos HLA se presentan NATURALMENTE en APA?")
    L.append("- **Salida (primer contacto):** lista corta NO confidencial, sin scores "
             "sensibles ni secuencias.")
    L.append("- **Confidencialidad:** la lista a nivel de candidato (secuencias) "
             "solo se compartiría bajo NDA o colaboración formal "
             "(targeted MS sí requiere secuencias).")
    L.append("- **Estado:** hipótesis **AMBER** hasta LC-MS/MS inmunopeptidómica.")
    L.append("- **Siguiente evidencia:** LC-MS/MS en tejido APA con HLA tipado "
             "(feedback Arie Admon). Densidad pMHC baja → solo alta avidez "
             "(TCR/biespecífico/CAR), NO molécula pequeña.")
    L.append("")
    L.append("## Paquete 2 — Surfaceome / proteína in situ (teranóstico)")
    L.append("- **Pregunta:** ¿existe un blanco de SUPERFICIE APA vs adrenal normal?")
    L.append("- **Salida:** matriz de candidatos A FALSAR (no a confirmar).")
    L.append(f"- **Estado:** sin blanco con ventana fuerte + ligando + superficie + "
             f"internalización. HPA API anotó plasma-membrana EXPLÍCITA en "
             f"{yes}/{total}; varios receptores quedan **UNKNOWN** "
             f"({unk}/{total}, no caracterizados — NO implica 'no superficie') y "
             f"requieren UniProt / HPA manual / IHC. CACNA1D = nuclear membrane y "
             f"CYP11B2 = mitocondria (otra localización, no superficie).")
    L.append("- **Siguiente evidencia:** Dimensión 5 (proteína in-situ Gómez-Sánchez), "
             "IHC, y un 2º dataset APA independiente. Datos: GTEx + UniProt + "
             "GSE64957 + HPA (`fetch_hpa`, subcelular + RNA; no IHC completa).")
    L.append("")
    L.append("## Paquete 3 — Diagnóstico-primero (localización)")
    L.append("- **Pregunta:** ¿algún blanco permite LOCALIZAR APA sin encender toda la adrenal?")
    L.append(f"- **Salida:** hipótesis DIAGNÓSTICAS (de localización): {diag_txt}.")
    L.append("- **Alcance:** solo localización/contraste. NO entrega, NO ablación, "
             "NO silenciamiento, NO afirmación de intervención clínica.")
    L.append("- **Estado:** MC2R y comparadores como **hipótesis diagnósticas** "
             "(imaging AMBER por fondo adrenal alto), NO leads de intervención.")
    L.append("- **Siguiente evidencia:** contraste tumor/fondo real (PET/SPECT), "
             "ligando no agonista radio-marcable, revisión experta.")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## Qué NO hacer")
    L.append("No forzar GREEN. No inventar candidatos. No afirmar una solución médica "
             "ni evidencia confirmada. Si no hay evidencia externa, la ruta queda "
             "como hipótesis pendiente.")
    L.append("")
    return "\n".join(L)


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_text(), encoding="utf-8")
    print(f"[packages] 3 paquetes presentables -> {OUT}")
    print("[packages] Candidatos seguros: 0 | Hipotesis presentables: SI | "
          "Falta: MS / IHC / 2o dataset / Dim 5")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
