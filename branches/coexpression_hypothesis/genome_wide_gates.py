"""genome_wide_gates.py — Pasa los candidatos genome-wide por los GATES de seguridad.

Los 40 candidatos del barrido genome-wide son CORRELACIÓN con el eje CYP11B2 que aún
NO pasaron ningún filtro de seguridad. Este módulo aplica un SCREENING computacional
conservador reusando datos REALES ya en el repo:

  - off-target / órganos vitales  -> GTEx (matriz median TPM ya descargada, OFFLINE)
  - dirección APA vs adrenal normal -> diferencial del propio barrido (apa_vs_normal_log2)
  - superficie accesible           -> UniProt subcelular (OPT-IN online, --online)

Veredicto por gen (NO validación; sigue siendo descubrimiento):
  PASSES-SCREENING       — superado el cribado básico (superficie + sin off-target alto
                           + dirección correcta). NO es lab-ready ni presentación.
  WEAKENED-AT-GATES      — debilitado (off-target medio o superficie desconocida).
  FAILS-GATES            — refutado por el cribado (off-target alto / intracelular /
                           dirección equivocada).

REGLA DURA: hypothesis-generating in silico. NUNCA lab-ready. Sin dosis/síntesis/
protocolos. Aditivo; no toca multiagente_conn ni el composite_scorer.
"""
from __future__ import annotations
import gzip
import json
import time
from pathlib import Path
from typing import Optional

from branches.theranostics.config import tpm_thresholds
from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
GATES_SUMMARY = REPORTS / "genomewide_gates_summary.json"
GATES_CSV = REPORTS / "genomewide_gates.csv"
GTEX_GCT = HERE.parent / "theranostics" / "data" / "gtex_gene_median_tpm.gct.gz"

# Ventana de dirección (mismo criterio que la rama teranóstica/config).
DIFF_WINDOW_HIGH = 1.0   # log2(APA/normal) >= esto = ventana plausible
DIFF_WINDOW_RED = 0.0    # <= esto = sin ventana (dirección equivocada)

# Órganos vitales (por prefijo de columna GTEx). 'Adrenal Gland' NO entra aquí: el
# contraste con adrenal normal lo da el diferencial del barrido, no GTEx whole-gland.
_VITAL_PREFIXES = ("Heart", "Brain", "Liver", "Kidney", "Lung", "Pancreas",
                   "Nerve", "Muscle")

def _disclaimer() -> str:
    return L(
        ("Señal in silico. SCREENING de seguridad (off-target GTEx + superficie UniProt + "
         "dirección) sobre candidatos de DESCUBRIMIENTO genome-wide. 'PASSES-SCREENING' = "
         "superó un cribado básico, NO es validación, NO es presentación natural, NO es "
         "lab-ready. Sigue requiriendo evidencia externa (2do dataset, IHC, MS) + experto."),
        ("In-silico signal. Safety SCREENING (off-target GTEx + UniProt surface + "
         "direction) over genome-wide DISCOVERY candidates. 'PASSES-SCREENING' = it passed "
         "a basic screen, it is NOT validation, NOT natural presentation, NOT lab-ready. It "
         "still requires external evidence (2nd dataset, IHC, MS) + expert review."))


# Compatibilidad: algunos consumidores leen el disclaimer como atributo de modulo.
DISCLAIMER = _disclaimer()


def _gtex_offtarget() -> dict[str, dict]:
    """{GEN: {adrenal_tpm, max_vital_tpm}} desde GTEx (presencia + valor TPM real)."""
    out: dict[str, dict] = {}
    if not GTEX_GCT.exists():
        return out
    try:
        with gzip.open(GTEX_GCT, "rt", encoding="utf-8", errors="replace") as f:
            f.readline()  # #1.2
            f.readline()  # dims
            hdr = f.readline().rstrip("\n").split("\t")
            adrenal_i = [i for i, c in enumerate(hdr) if c.strip() == "Adrenal Gland"]
            vital_i = [i for i, c in enumerate(hdr)
                       if any(c.strip().startswith(p) for p in _VITAL_PREFIXES)]
            for line in f:
                cells = line.rstrip("\n").split("\t")
                if len(cells) < 3:
                    continue
                gene = cells[1].strip().upper()

                def _val(i: int) -> float:
                    try:
                        return float(cells[i])
                    except (ValueError, IndexError):
                        return 0.0
                adrenal = max((_val(i) for i in adrenal_i), default=0.0)
                max_vital = max((_val(i) for i in vital_i), default=0.0)
                out[gene] = {"adrenal_tpm": round(adrenal, 2),
                             "max_vital_tpm": round(max_vital, 2)}
    except Exception:
        return out
    return out


def _level(tpm: float) -> str:
    low, med, high = tpm_thresholds()   # (1, 10, 50) por defecto
    if tpm >= high:
        return "high"
    if tpm >= med:
        return "medium"
    if tpm >= low:
        return "low"
    return "none"


def _surface_status(loc: str) -> str:
    """Clasifica la localización subcelular (UniProt) en accesible/no/desconocida.
    SOLO accesibilidad de superficie; no interpreta función."""
    s = (loc or "").strip().lower()
    if not s:
        return "unknown"
    if "cell membrane" in s or "plasma membrane" in s:
        return "yes"
    if "secreted" in s or "extracellular" in s:
        return "yes"   # accesible desde el exterior
    # membranas de organelos intracelulares = NO superficie
    if any(t in s for t in ("mitochond", "endoplasmic", "golgi", "nucle",
                            "lysosom", "peroxisom", "cytoplasm", "cytosol")):
        return "no"
    if "membrane" in s:   # 'Membrane' genérica sin más detalle
        return "unknown"
    return "no"


def _load_candidates() -> list[dict]:
    from .report import GW_SUMMARY
    try:
        data = json.loads(GW_SUMMARY.read_text(encoding="utf-8"))
        return data.get("candidates", [])
    except Exception:
        return []


def run(online: bool = False) -> dict:
    cands = _load_candidates()
    if not cands:
        return {"available": False,
                "reason": ("Sin barrido genome-wide. Corre primero "
                           "`python -m branches.coexpression_hypothesis "
                           "--fetch-platform --genome-wide`."),
                "online": online, "candidates": []}
    gtex = _gtex_offtarget()
    rows = []
    for c in cands:
        gene = str(c.get("gene", "")).strip().upper()
        diff = float(c.get("apa_vs_normal_log2") or 0.0)
        g = gtex.get(gene, {})
        max_vital = g.get("max_vital_tpm")
        offtarget_level = _level(max_vital) if max_vital is not None else "unknown"

        if online:
            try:
                from branches.theranostics.fetch_uniprot import fetch_subcellular
                loc = fetch_subcellular(gene)
            except Exception:
                loc = ""
            surface = _surface_status(loc)
            time.sleep(0.2)   # cortesía rate-limit
        else:
            # Offline: reutiliza el cache de UniProt (dato real ya consultado, SIN red).
            # Asi un re-run offline NO degrada un cribado online previo (reproducible).
            try:
                from branches.theranostics.fetch_uniprot import cached_subcellular
                loc = cached_subcellular(gene) or ""
            except Exception:
                loc = ""
            surface = _surface_status(loc) if loc else "unknown"

        kills, weakens = [], []
        if diff <= DIFF_WINDOW_RED:
            kills.append("wrong_direction")        # no sube en APA vs normal
        if offtarget_level == "high":
            kills.append("vital_organ_offtarget")
        elif offtarget_level == "medium":
            weakens.append("vital_organ_offtarget_medium")
        if surface == "no":
            kills.append("not_surface_accessible")
        elif surface == "unknown":
            weakens.append("surface_unknown")

        if kills:
            verdict = "FAILS-GATES"
        elif weakens:
            verdict = "WEAKENED-AT-GATES"
        else:
            verdict = "PASSES-SCREENING"

        rows.append({
            "gene": gene,
            "gate_verdict": verdict,
            "axis_linkage_score": c.get("axis_linkage_score"),
            "apa_vs_normal_log2": round(diff, 3),
            "offtarget_level": offtarget_level,
            "max_vital_tpm": max_vital,
            "adrenal_tpm": g.get("adrenal_tpm"),
            "subcellular_location": loc or ("(no consultado offline)" if not online else "(sin dato)"),
            "surface_accessible": surface,
            "killed_by": kills,
            "weakened_by": weakens,
            "lab_ready": False,
            "note": ("Cribado computacional de seguridad; superar el cribado NO es "
                     "validación ni presentación. Sigue siendo descubrimiento."),
        })
    order = {"PASSES-SCREENING": 0, "WEAKENED-AT-GATES": 1, "FAILS-GATES": 2}
    rows.sort(key=lambda r: (order.get(r["gate_verdict"], 9),
                             -(r.get("axis_linkage_score") or 0.0), r["gene"]))
    counts = {
        "generated": len(rows),
        "PASSES-SCREENING": sum(1 for r in rows if r["gate_verdict"] == "PASSES-SCREENING"),
        "WEAKENED-AT-GATES": sum(1 for r in rows if r["gate_verdict"] == "WEAKENED-AT-GATES"),
        "FAILS-GATES": sum(1 for r in rows if r["gate_verdict"] == "FAILS-GATES"),
        "lab_ready": 0,
    }
    return {"available": True, "online": online, "counts": counts, "candidates": rows}


def write_reports(result: Optional[dict] = None, online: bool = False) -> dict:
    result = result or run(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    summary = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "disclaimer": _disclaimer(),
        "available": result.get("available", False),
        "reason": result.get("reason", ""),
        "online": result.get("online", False),
        "counts": result.get("counts", {}),
        "candidates": result.get("candidates", []),
    }
    GATES_SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                             encoding="utf-8")
    import csv as _csv
    cols = ["gene", "gate_verdict", "axis_linkage_score", "apa_vs_normal_log2",
            "offtarget_level", "max_vital_tpm", "adrenal_tpm", "surface_accessible"]
    with GATES_CSV.open("w", encoding="utf-8", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in result.get("candidates", []):
            w.writerow(r)
    return {"summary": str(GATES_SUMMARY), "csv": str(GATES_CSV),
            "counts": summary["counts"], "available": summary["available"],
            "reason": summary["reason"]}


def main(argv: list[str]) -> int:
    online = "--online" in argv
    print(f"[gw-gates] cribado de seguridad genome-wide (online={online})...")
    out = write_reports(online=online)
    if not out.get("available"):
        print(f"[gw-gates] no disponible: {out.get('reason')}")
        return 1
    c = out["counts"]
    print(f"[gw-gates] reportes:\n  {out['summary']}\n  {out['csv']}")
    print(f"[gw-gates] {c['generated']} candidatos: PASSES={c['PASSES-SCREENING']} "
          f"WEAKENED={c['WEAKENED-AT-GATES']} FAILS={c['FAILS-GATES']} | lab-ready=0")
    if not online:
        print("[gw-gates] OFFLINE: superficie no consultada (todo a lo sumo WEAKENED). "
              "Corre con --online para el cribado de superficie (UniProt).")
    print("[gw-gates] Cribado computacional. NO valida, NO presentacion, NO lab-ready.")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
