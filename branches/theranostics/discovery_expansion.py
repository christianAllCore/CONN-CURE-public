"""discovery_expansion.py — DISCOVERY_EXPANSION_ONLY.

Genera una salida exploratoria para ampliar hipotesis SIN relajar el filtro final.

Reglas duras:
  - NO toca multiagente_conn/.
  - NO cambia scoring.
  - NO convierte AMBER/RED en GREEN.
  - NO declara candidatos seguros ni lab-ready.
  - Solo organiza candidatos/hipotesis A FALSAR.

Uso:
    python -m branches.theranostics.discovery_expansion

Salida:
    docs/DISCOVERY_EXPANSION_CANDIDATES_TO_FALSIFY.md
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
HPA_CROSS = HERE / "examples" / "hpa_crosscheck.csv"
OUT = ROOT / "docs" / "DISCOVERY_EXPANSION_CANDIDATES_TO_FALSIFY.md"

BUCKETS = [
    "MS-testable peptide-HLA hypotheses",
    "Diagnostic / localization hypotheses",
    "Surfaceome / protein-in-situ hypotheses pending evidence",
    "Second-dataset APA replication hypotheses",
    "Manual unknown-resolution hypotheses",
]

SURFACE_BUCKET_HINTS = {
    "yes": "superficie HPA explicita; requiere ventana APA/adrenal normal + proteina in situ",
    "unknown": "unknown HPA: NO es no-superficie; requiere UniProt/HPA manual/IHC",
    "no": "otra localizacion HPA; no tratar como superficie sin evidencia nueva",
}


def _read_hpa_rows(path: Path = HPA_CROSS) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def _group_hpa(rows: Iterable[dict[str, str]]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        gene = (r.get("gene") or "").strip().upper()
        flag = (r.get("hpa_plasma_membrane") or "unknown").strip().lower() or "unknown"
        if gene:
            grouped[flag].append(gene)
    return {k: sorted(v) for k, v in grouped.items()}


def _fmt_genes(items: list[str]) -> str:
    return ", ".join(items) if items else "ninguno registrado"


def build_text() -> str:
    """Construye el documento de expansion exploratoria sin tocar scoring."""
    rows = _read_hpa_rows()
    grouped = _group_hpa(rows)
    yes = grouped.get("yes", [])
    unknown = grouped.get("unknown", [])
    no = grouped.get("no", [])

    L: list[str] = []
    L.append("# Discovery expansion — candidatos a falsar, NO lab-ready")
    L.append("")
    L.append("> Modo: **DISCOVERY_EXPANSION_ONLY**. Esta salida amplia la busqueda exploratoria, pero mantiene el filtro final duro.")
    L.append("")
    L.append("## Estado duro que NO se cambia")
    L.append("")
    L.append("- **Candidatos seguros / lab-ready: 0**.")
    L.append("- **NO cambia el scoring**.")
    L.append("- **NO convierte AMBER/RED en GREEN**.")
    L.append("- **NO toca `multiagente_conn/`**.")
    L.append("- **NO usa unknown como yes** y tampoco unknown como no.")
    L.append("")
    L.append("## Objetivo")
    L.append("")
    L.append("Encontrar nuevas hipotesis a falsar sin bajar la seguridad del proyecto. La salida sirve para decidir que revisar, no para declarar ganadores.")
    L.append("")
    L.append("## Regla de oro")
    L.append("")
    L.append("**Filtro final = duro. Busqueda exploratoria = amplia. Aprobacion = ninguna sin evidencia externa.**")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## 1. MS-testable peptide-HLA hypotheses")
    L.append("")
    L.append("**Pregunta:** que hipotesis peptido-HLA merecen revision MS sin exponer secuencias en documentos publicos?")
    L.append("")
    L.append("| Item | Decision conservadora | Siguiente evidencia | Falsador principal |")
    L.append("|---|---|---|---|")
    L.append("| Panel corto no confidencial | Mantener como AMBER/testable, no lab-ready | LC-MS/MS inmunopeptidomica en APA + HLA tipado | No deteccion reproducible de pMHC compatible |")
    L.append("| Secuencias/scores/ranking | Mantener fuera del documento publico | Compartir solo bajo NDA o colaboracion formal | Riesgo IP/confidencialidad o mala interpretacion |")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## 2. Diagnostic / localization hypotheses")
    L.append("")
    L.append("**Pregunta:** que blancos podrian ayudar a localizar APA sin asumir accion dirigida?")
    L.append("")
    L.append("| Item | Decision conservadora | Siguiente evidencia | Falsador principal |")
    L.append("|---|---|---|---|")
    L.append("| MC2R y comparadores de fondo adrenal | Solo diagnostico/localizacion AMBER; no intervencion | Contraste tumor/fondo real + ligando no agonista | Fondo adrenal normal alto |")
    L.append("| GIPR / HTR4 / LHCGR | Explorar por subtipo, no universalizar | Proteina in situ por subtipo + segundo dataset | Dependencia estrecha de subtipo o fondo normal |")
    L.append("| CXCR4 / comparadores publicados | Usar como referencia, no como prueba del pipeline | Revision literatura + contraste real | Senal normal dominante |")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## 3. Surfaceome / protein-in-situ hypotheses pending evidence")
    L.append("")
    L.append("**Pregunta:** que genes merecen revision manual de superficie/proteina antes de descartarlos o elevarlos?")
    L.append("")
    L.append("| HPA flag | Genes | Lectura correcta |")
    L.append("|---|---|---|")
    L.append(f"| yes | {_fmt_genes(yes)} | {SURFACE_BUCKET_HINTS['yes']} |")
    L.append(f"| unknown | {_fmt_genes(unknown)} | {SURFACE_BUCKET_HINTS['unknown']} |")
    L.append(f"| no | {_fmt_genes(no)} | {SURFACE_BUCKET_HINTS['no']} |")
    L.append("")
    L.append("**Accion:** revisar manualmente UniProt/HPA/literatura para unknowns. No elevar a candidato sin proteina in situ y ventana APA/adrenal normal.")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## 4. Second-dataset APA replication hypotheses")
    L.append("")
    L.append("**Pregunta:** que senales sobreviven fuera del dataset actual?")
    L.append("")
    L.append("| Accion | Decision conservadora | Falsador principal |")
    L.append("|---|---|---|")
    L.append("| Importar otro dataset APA/ZG/ZF | Mantener como P1 antes de surfaceome ampliado | Senal no replica o cambia de direccion |")
    L.append("| Comparar APA vs adrenal normal/zonal | No usar bulk como proteina final | Dilucion zonal o fondo normal alto |")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## 5. Manual unknown-resolution hypotheses")
    L.append("")
    L.append("**Pregunta:** que unknowns valen una revision humana antes de cerrar la puerta?")
    L.append("")
    L.append("| Entrada | Salida esperada | Regla |")
    L.append("|---|---|---|")
    L.append("| HPA unknown | yes/no/unknown refinado por fuente manual | unknown no aprueba ni descarta |")
    L.append("| UniProt subcellular | localizacion revisada | citar fuente en notas internas |")
    L.append("| IHC/proteina in situ | evidencia zonal | solo con dato real, no inferido |")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## Comando para regenerar")
    L.append("")
    L.append("```bat")
    L.append("python -m branches.theranostics.discovery_expansion")
    L.append("```")
    L.append("")
    L.append("## Frase oficial")
    L.append("")
    L.append("> No hay candidatos lab-ready. Si hay hipotesis priorizadas a falsar, separadas por MS, localizacion, surfaceome/proteina in situ, segundo dataset y revision manual de unknowns.")
    L.append("")
    L.append("## Que NO hacer")
    L.append("")
    L.append("- No suavizar el filtro final para fabricar resultados.")
    L.append("- No mezclar diagnostico/localizacion con accion dirigida.")
    L.append("- No exponer secuencias/scores/ranking en documentos publicos.")
    L.append("- No usar RNA como proteina definitiva.")
    L.append("- No tratar HPA unknown como superficie confirmada.")
    return "\n".join(L) + "\n"


def write_report(out: Path | None = None) -> Path:
    """Escribe el documento de expansion exploratoria."""
    out = out or OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_text(), encoding="utf-8")
    return out


def main() -> int:
    p = write_report()
    print(f"[discovery_expansion] escrito: {p}")
    print("[discovery_expansion] Candidatos seguros / lab-ready: 0")
    print("[discovery_expansion] Salida: hipotesis a falsar, NO candidatos finales")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
