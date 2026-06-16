"""external_evidence.py — Triage de DISPONIBILIDAD de evidencia externa pública.

Capa aditiva y conservadora sobre los candidatos del barrido genome-wide. SOLO
registra si existe (disponible) o no (falta) evidencia pública para cada gen, como
metadato. NO interpreta biología, NO lee valores de expresión, NO genera protocolos,
NO hace claims terapéuticos ni de validación. Estado máximo: revisión por experto.

Chequeos (estilo metadato, sin interpretación):
  1) ¿Existe registro de expresión en tejido normal? (presencia del símbolo en la
     matriz GTEx ya descargada; NO se leen los TPM).
  2) ¿Existe anotación de proteína/localización? (opt-in online: existencia de
     registro UniProt revisado; offline = desconocido).
  3) ¿Hay suficiente identificador para que un experto lo revise? (símbolo
     reconocido por forma léxica; NO biología).
  4) Si no hay nada -> diferir (DEFER-MISSING-EVIDENCE).

Etiquetas:
  HAS-PARTIAL-EXTERNAL-EVIDENCE  — al menos 1 fuente externa disponible.
  NEEDS-EXTERNAL-EVIDENCE        — identificador revisable, pero sin evidencia
                                   externa confirmada todavía (hay que buscarla).
  DEFER-MISSING-EVIDENCE         — ni identificador revisable ni evidencia -> diferir.
"""
from __future__ import annotations
import gzip
import json
import re
import time
from pathlib import Path
from typing import Optional

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
GW_SUMMARY = REPORTS / "coexpression_genomewide_summary.json"
EV_SUMMARY = REPORTS / "genomewide_external_evidence_summary.json"
EV_CSV = REPORTS / "genomewide_external_evidence.csv"

GTEX_GCT = HERE.parent / "theranostics" / "data" / "gtex_gene_median_tpm.gct.gz"

# Forma léxica de símbolos NO claramente revisables (alias/ORF/LOC sin resolver).
_UNRESOLVED_SYMBOL = re.compile(r"^(C\d+ORF\d+|LOC\d+|LINC\d+|ORF\d+)$", re.IGNORECASE)


def _disclaimer() -> str:
    return L(
        ("Señal in silico. Triage de DISPONIBILIDAD de evidencia pública (metadato): solo "
         "registra si existe o falta evidencia para cada gen. NO interpreta biología, NO "
         "lee valores, NO valida, NO es lab-ready. Estado máximo: revisión por experto."),
        ("In-silico signal. AVAILABILITY triage of public evidence (metadata): it only "
         "records whether evidence exists or is missing for each gene. It does NOT "
         "interpret biology, NOT read values, NOT validate, NOT lab-ready. Maximum status: "
         "expert review."))


# Compatibilidad: algunos consumidores leen el disclaimer como atributo de modulo.
DISCLAIMER = _disclaimer()


def _load_candidates() -> list[dict]:
    if not GW_SUMMARY.exists():
        return []
    try:
        data = json.loads(GW_SUMMARY.read_text(encoding="utf-8"))
    except Exception:
        return []
    return data.get("candidates", [])


_GTEX_SYMBOLS: Optional[set[str]] = None


def _gtex_symbols() -> set[str]:
    """Conjunto de símbolos de gen con registro de expresión en GTEx (presencia,
    NO valores). Cacheado en proceso."""
    global _GTEX_SYMBOLS
    if _GTEX_SYMBOLS is not None:
        return _GTEX_SYMBOLS
    syms: set[str] = set()
    if GTEX_GCT.exists():
        try:
            with gzip.open(GTEX_GCT, "rt", encoding="utf-8", errors="replace") as f:
                f.readline()  # #1.2
                f.readline()  # dims
                f.readline()  # header
                for line in f:
                    cells = line.split("\t")
                    if len(cells) > 1:
                        syms.add(cells[1].strip().upper())
        except Exception:
            syms = set()
    _GTEX_SYMBOLS = syms
    return syms


def _is_reviewable(symbol: str) -> bool:
    """Heurística LÉXICA (no biología): símbolo con forma reconocible y no un alias
    ORF/LOC sin resolver."""
    s = (symbol or "").strip()
    if len(s) < 2 or not any(ch.isalpha() for ch in s):
        return False
    return not bool(_UNRESOLVED_SYMBOL.match(s))


def _uniprot_localization_available(symbol: str, timeout: int = 15) -> Optional[bool]:
    """OPT-IN online: ¿existe un registro UniProt revisado (humano) con campo de
    localización subcelular? Devuelve True/False, o None si falla la red.
    SOLO existencia del registro (metadato); NO se interpreta el contenido."""
    import urllib.parse
    import urllib.request
    q = (f"gene:{symbol} AND organism_id:9606 AND reviewed:true")
    url = ("https://rest.uniprot.org/uniprotkb/search?query="
           + urllib.parse.quote(q)
           + "&fields=accession,cc_subcellular_location&format=json&size=1")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None
    results = data.get("results", [])
    if not results:
        return False
    for c in results[0].get("comments", []):
        if c.get("commentType") == "SUBCELLULAR LOCATION":
            return True
    return False


def triage(online: bool = False) -> dict:
    """Clasifica cada candidato genome-wide por DISPONIBILIDAD de evidencia.
    online=True habilita el chequeo de localización UniProt (existencia de registro)."""
    cands = _load_candidates()
    if not cands:
        return {"available": False,
                "reason": ("No hay candidatos genome-wide. Corre primero "
                           "`python -m branches.coexpression_hypothesis "
                           "--fetch-platform --genome-wide`."),
                "online": online, "candidates": []}
    gtex = _gtex_symbols()
    rows = []
    for c in cands:
        gene = str(c.get("gene", "")).strip().upper()
        expr_available = gene in gtex
        reviewable = _is_reviewable(gene)

        if online:
            loc = _uniprot_localization_available(gene)
            if loc is True:
                localization = "available"
            elif loc is False:
                localization = "missing"
            else:
                localization = "unknown_network_error"
            time.sleep(0.2)  # cortesía rate-limit
        else:
            localization = "unknown_offline"

        axes_available = (1 if expr_available else 0) + (1 if localization == "available" else 0)
        if axes_available >= 1:
            label = "HAS-PARTIAL-EXTERNAL-EVIDENCE"
        elif reviewable:
            label = "NEEDS-EXTERNAL-EVIDENCE"
        else:
            label = "DEFER-MISSING-EVIDENCE"

        rows.append({
            "gene": gene,
            "evidence_label": label,
            "normal_tissue_expression_evidence": "available" if expr_available else "missing",
            "protein_localization_annotation": localization,
            "reviewable_by_expert": reviewable,
            "axes_available": axes_available,
            "lab_ready": False,
            "note": ("Solo DISPONIBILIDAD de evidencia pública (metadato). NO es "
                     "interpretación biológica, validación ni lab-ready."),
        })
    order = {"HAS-PARTIAL-EXTERNAL-EVIDENCE": 0, "NEEDS-EXTERNAL-EVIDENCE": 1,
             "DEFER-MISSING-EVIDENCE": 2}
    rows.sort(key=lambda r: (order.get(r["evidence_label"], 9), r["gene"]))
    counts = {
        "generated": len(rows),
        "HAS-PARTIAL-EXTERNAL-EVIDENCE": sum(
            1 for r in rows if r["evidence_label"] == "HAS-PARTIAL-EXTERNAL-EVIDENCE"),
        "NEEDS-EXTERNAL-EVIDENCE": sum(
            1 for r in rows if r["evidence_label"] == "NEEDS-EXTERNAL-EVIDENCE"),
        "DEFER-MISSING-EVIDENCE": sum(
            1 for r in rows if r["evidence_label"] == "DEFER-MISSING-EVIDENCE"),
        "lab_ready": 0,
    }
    return {"available": True, "online": online, "counts": counts, "candidates": rows}


def write_reports(result: Optional[dict] = None, online: bool = False) -> dict:
    result = result or triage(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    cands = result.get("candidates", [])
    summary = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "disclaimer": _disclaimer(),
        "available": result.get("available", False),
        "reason": result.get("reason", ""),
        "online": result.get("online", False),
        "counts": result.get("counts", {}),
        "candidates": cands,
    }
    EV_SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                          encoding="utf-8")
    import csv as _csv
    cols = ["gene", "evidence_label", "normal_tissue_expression_evidence",
            "protein_localization_annotation", "reviewable_by_expert", "axes_available"]
    with EV_CSV.open("w", encoding="utf-8", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in cands:
            w.writerow(r)
    return {"summary": str(EV_SUMMARY), "csv": str(EV_CSV),
            "counts": summary["counts"], "available": summary["available"],
            "reason": summary["reason"]}


def main(argv: list[str]) -> int:
    online = "--online" in argv
    print(f"[ext-evidence] triage de disponibilidad (online={online})...")
    out = write_reports(online=online)
    if not out.get("available"):
        print(f"[ext-evidence] no disponible: {out.get('reason')}")
        return 1
    c = out["counts"]
    print(f"[ext-evidence] reportes:\n  {out['summary']}\n  {out['csv']}")
    print(f"[ext-evidence] {c['generated']} candidatos: "
          f"HAS-PARTIAL={c['HAS-PARTIAL-EXTERNAL-EVIDENCE']} "
          f"NEEDS={c['NEEDS-EXTERNAL-EVIDENCE']} "
          f"DEFER={c['DEFER-MISSING-EVIDENCE']} | lab-ready={c['lab_ready']}")
    print("[ext-evidence] Solo disponibilidad de evidencia (metadato). NO valida, NO lab-ready.")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
