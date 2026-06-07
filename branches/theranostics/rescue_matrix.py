"""
rescue_matrix.py — Matriz de rescate/falsación para candidatos CONN-CURE.

Objetivo:
    Para cada candidato AMBER/RED, documentar:
      - estado actual,
      - qué dato lo rescata,
      - qué dato lo mata definitivamente,
      - qué falta,
      - prioridad,
      - siguiente acción computacional.

Uso:
    python -m branches.theranostics.rescue_matrix

Salidas:
    docs/RESCUE_MATRIX.md
    branches/theranostics/reports/rescue_matrix.csv

No usa red. No toca multiagente_conn. No afirma candidatos lab-ready.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = Path(__file__).resolve().parent / "reports"
DOC_PATH = ROOT / "docs" / "RESCUE_MATRIX.md"
CSV_PATH = REPORT_DIR / "rescue_matrix.csv"


@dataclass(frozen=True)
class RescueRow:
    candidate: str
    current_status: str
    current_interpretation: str
    what_could_rescue_it: str
    what_would_kill_it: str
    missing_data: str
    next_computational_step: str
    priority: str


def build_rows() -> list[RescueRow]:
    """Matriz inicial basada en el estado post-falsación estricta."""
    return [
        RescueRow(
            candidate="MC2R",
            current_status="imaging=AMBER; delivery/silencing/ablation=RED",
            current_interpretation=(
                "Hipótesis diagnóstica exploratoria; no terapia. Receptor ACTH con "
                "riesgo de fondo adrenal y activación esteroidogénica si el ligando es agonista."
            ),
            what_could_rescue_it=(
                "Proteína MC2R alta en APA, baja o espacialmente separada en ZG/ZF; "
                "ligando antagonista o neutro; contraste tumor/adrenal suficiente en otra cohorte."
            ),
            what_would_kill_it=(
                "IHC/proteína alta en zona fasciculata/glomerulosa normal; señal PET/SPECT "
                "de adrenal completa; activación funcional por el ligando."
            ),
            missing_data="IHC/proteína in situ; segundo dataset APA/ZG/ZF; clase funcional de ligando no agonista.",
            next_computational_step="Replicar en segundo dataset; buscar ligandos antagonistas/neutros; modelar background absoluto.",
            priority="P1",
        ),
        RescueRow(
            candidate="CACNA1D",
            current_status="RED en todas las modalidades",
            current_interpretation=(
                "Driver/canal iónico relevante en APA, pero sin ventana APA vs ZG/ZF y sin evidencia de "
                "blanco teranóstico accesible/internalizante."
            ),
            what_could_rescue_it=(
                "Subtipo con sobreexpresión proteica específica de APA y bajo tejido normal; dominio extracelular "
                "accesible; ligando de imagen neutro con afinidad real."
            ),
            what_would_kill_it=(
                "Expresión proteica similar en adrenal normal o tejidos excitables; falta de dominio extracelular útil; "
                "ligando scaffold sin afinidad selectiva."
            ),
            missing_data="Proteína in situ; dominio extracelular útil; ligando real; subtipo APA/mutación.",
            next_computational_step="Mantener como driver/neoantígeno potencial, no como teranóstico directo.",
            priority="P3",
        ),
        RescueRow(
            candidate="CYP11B2",
            current_status="firma APA fuerte; surface_target=RED; silencing=RED/AMBER conceptual",
            current_interpretation=(
                "Excelente marcador biológico de aldosterona/APA, pero intracelular/mitocondrial; no puerta de entrada."
            ),
            what_could_rescue_it=(
                "Co-blanco de superficie específico de CYP11B2+ APA que permita delivery; datos in situ de fracción "
                "CYP11B2+; estrategia reversible de silenciamiento."
            ),
            what_would_kill_it=(
                "Co-blanco ausente; delivery no dirigido a adrenal; riesgo CYP11B1/cortisol; señal similar en zona glomerulosa normal."
            ),
            missing_data="Co-blanco de superficie; fracción CYP11B2+; proteína in situ; safety cortisol.",
            next_computational_step="Buscar co-blancos AND: surface marker + CYP11B2 functional target.",
            priority="P1",
        ),
        RescueRow(
            candidate="CXCR4",
            current_status="diagnostic comparator; therapy=RED",
            current_interpretation=(
                "Útil como comparador de imagen molecular; no lead terapéutico por fondo adrenal/off-target."
            ),
            what_could_rescue_it=(
                "Solo como control/comparador; podría rescatarse para diagnóstico si demuestra contraste tumor/fondo superior en APA real."
            ),
            what_would_kill_it="Alto fondo adrenal en segunda cohorte o bajo contraste lesión/adrenal.",
            missing_data="Contraste imagen real; segundo dataset; proteína en APA vs ZG/ZF.",
            next_computational_step="Mantener en lista de controles negativos/benchmark, no como candidato.",
            priority="P2",
        ),
        RescueRow(
            candidate="GIPR / HTR4 / LHCGR",
            current_status="subtype-specific; no universal; terapia=RED",
            current_interpretation=(
                "Posibles rutas subtipo/paciente-específicas. Riesgo de agonistas y baja cobertura de cohorte."
            ),
            what_could_rescue_it=(
                "Subgrupo APA con alta proteína tumoral y bajo fondo; ligando antagonista/neutro; estratificación por subtipo."
            ),
            what_would_kill_it=(
                "Expresión baja/ausente en APA; expresión alta en adrenal normal; solo ligandos agonistas disponibles."
            ),
            missing_data="Subtipo APA; proteína/IHC; ligando funcionalmente seguro; prevalencia.",
            next_computational_step="Clasificar como subtype-specific y buscar evidencia por subgrupo, no universal.",
            priority="P2",
        ),
        RescueRow(
            candidate="Peptide-HLA",
            current_status="AMBER hasta inmunopeptidómica MS",
            current_interpretation=(
                "Pipeline computacional existe, pero predicción de unión HLA no prueba presentación natural ni densidad."
            ),
            what_could_rescue_it=(
                "Detección directa por LC-MS/MS en APA HLA-tipado; densidad suficiente; baja similitud self y baja presentación wildtype."
            ),
            what_would_kill_it=(
                "No detección en MS no dirigida/dirigida; presentación wildtype/self; densidad demasiado baja."
            ),
            missing_data="Inmunopeptidómica APA; HLA typing; targeted/untargeted MS; densidad pMHC.",
            next_computational_step="Mantener AMBER; preparar lista corta para experto MS sin revelar pipeline completo.",
            priority="P1",
        ),
        RescueRow(
            candidate="Nuevo surfaceome / co-blanco AND",
            current_status="NO EXPLORADO suficientemente",
            current_interpretation=(
                "El candidato seguro quizá no está en los 12 genes semilla. Se requiere expansión de surfaceome/GPCR/transportadores."
            ),
            what_could_rescue_it=(
                "Blanco de superficie alto en APA, bajo en ZG/ZF y órganos críticos, con ligando neutro/internalizante."
            ),
            what_would_kill_it=(
                "Ubiquidad, falta de proteína, ligando agonista, falta de internalización o alto fondo adrenal."
            ),
            missing_data="Lista amplia de surfaceome; segundo dataset; HPA/UniProt/GTEx; Dimensión 5.",
            next_computational_step="Ejecutar surfaceome_expansion.py y priorizar blancos para falsación.",
            priority="P0",
        ),
    ]


def write_csv(rows: Iterable[RescueRow]) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    rows = list(rows)
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(rows[0]).keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))


def write_markdown(rows: Iterable[RescueRow]) -> None:
    ROOT.joinpath("docs").mkdir(exist_ok=True)
    rows = list(rows)

    lines = [
        "# Matriz de rescate y falsación — CONN-CURE",
        "",
        "> Computational signal only — NOT biological validation.",
        "> Esta matriz no busca forzar GREEN; define qué dato rescata o mata cada hipótesis.",
        "",
        "## Lectura ejecutiva",
        "",
        "- No hay candidato terapéutico seguro.",
        "- No hay candidato lab-ready.",
        "- El siguiente avance depende de datos nuevos y expansión de blancos.",
        "- Cada hipótesis debe sobrevivir falsación, no solo mejorar score.",
        "",
        "## Matriz",
        "",
        "| Candidato | Estado actual | Qué lo rescata | Qué lo mata | Dato faltante | Prioridad |",
        "|---|---|---|---|---|---|",
    ]

    for r in rows:
        lines.append(
            "| {candidate} | {status} | {rescue} | {kill} | {missing} | {priority} |".format(
                candidate=r.candidate.replace("|", "/"),
                status=r.current_status.replace("|", "/"),
                rescue=r.what_could_rescue_it.replace("|", "/"),
                kill=r.what_would_kill_it.replace("|", "/"),
                missing=r.missing_data.replace("|", "/"),
                priority=r.priority,
            )
        )

    lines.extend([
        "",
        "## Siguiente acción",
        "",
        "1. Ejecutar `python -m branches.theranostics.surfaceome_expansion`.",
        "2. Buscar segundo dataset APA/ZG/ZF para intentar tumbar MC2R/GIPR/HTR4/LHCGR.",
        "3. Preparar Dimensión 5 con IHC/proteína/fracción CYP11B2+.",
        "4. Mantener Peptide-HLA en AMBER hasta MS.",
        "",
    ])

    DOC_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    rows = build_rows()
    write_csv(rows)
    write_markdown(rows)
    print(f"[OK] CSV: {CSV_PATH}")
    print(f"[OK] MD:  {DOC_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
