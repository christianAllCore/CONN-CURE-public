"""engine.py — Co-expresión con el eje de enfermedad (CYP11B2) en GSE64957.

Para cada gen disponible mide:
  1) Pearson con CYP11B2 a través de las muestras APA (eje aldosterona-sintasa).
  2) Diferencial APA vs adrenal normal (media APA − media normal).
  3) Coherencia de dirección con el modelo lineal APA-vs-normal (si está).

Combina las tres en una "ligadura al eje" 0-100 (COMPUTACIONAL) y clasifica la
hipótesis. NUNCA lab-ready. Sin numpy: estadística en Python puro para portabilidad
(reusa el data_loader ya escrito por la rama apa_predictive_model).
"""
from __future__ import annotations

import math
from typing import Optional

# Ancla del eje de enfermedad: marcador de aldosterona-sintasa.
AXIS_GENE = "CYP11B2"


def _load_dataset() -> Optional[dict]:
    """Reusa el loader real de GSE64957 (APA=1 vs ZG/ZF normal=0, Conn)."""
    try:
        from branches.apa_predictive_model.data_loader import apa_vs_normal_dataset
    except Exception:
        return None
    return apa_vs_normal_dataset(only_conn=True)


def _pearson(xs: list[float], ys: list[float]) -> Optional[float]:
    n = len(xs)
    if n < 3 or n != len(ys):
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0 or syy <= 0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy)


# ── Estadistica para CONTROLAR el ruido al ampliar el abanico ────────────────
# p-valor EXACTO de una correlacion de Pearson (test t, sin asumir nada raro) +
# FDR Benjamini-Hochberg. Python puro (sin scipy/numpy). Permite ampliar la red
# (mas genes) midiendo cuanto de eso es azar -> ampliar sin ruido descontrolado.

def _betacf(a: float, b: float, x: float) -> float:
    MAXIT, EPS, FPMIN = 200, 3e-7, 1e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < EPS:
            break
    return h


def _betai(a: float, b: float, x: float) -> float:
    """Beta incompleta regularizada I_x(a,b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    bt = math.exp(lbeta + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def pearson_pvalue(r: float, n: int) -> float:
    """p-valor de DOS COLAS de una correlacion de Pearson r con n puntos."""
    if n <= 2:
        return 1.0
    if r is None:
        return 1.0
    if abs(r) >= 1.0:
        return 0.0
    df = n - 2
    t2 = (r * r) * df / (1.0 - r * r)
    x = df / (df + t2)
    return max(0.0, min(1.0, _betai(df / 2.0, 0.5, x)))


def bh_qvalues(pvalues_asc: list[float], m_tests: int) -> list[float]:
    """FDR Benjamini-Hochberg. pvalues_asc: p-valores YA ordenados ascendente
    (los candidatos = los menores p). m_tests: nº total de pruebas (todos los genes).
    Devuelve q-valores monotonos en el mismo orden."""
    q = [1.0] * len(pvalues_asc)
    prev = 1.0
    for i in range(len(pvalues_asc) - 1, -1, -1):
        rank = i + 1
        val = pvalues_asc[i] * m_tests / rank
        prev = min(prev, val)
        q[i] = min(prev, 1.0)
    return q


def _column(X: list[list[float]], j: int) -> list[float]:
    return [row[j] for row in X]


def _model_coefs() -> dict[str, float]:
    try:
        from branches.apa_predictive_model.model import train_apa_model
        m = train_apa_model() or {}
        return m.get("coefficients", {}) if m.get("model_available") else {}
    except Exception:
        return {}


def _band(value: float, hi: float, mid: float) -> str:
    if value >= hi:
        return "high"
    if value >= mid:
        return "medium"
    return "low"


def compute() -> dict:
    """Devuelve {available, axis_gene, n_apa, n_normal, n_patients, candidates,
    external_expansion}. candidates: lista de dicts ordenada por axis_linkage_score.
    """
    ds = _load_dataset()
    if ds is None:
        return {
            "available": False,
            "reason": ("GSE64957 no disponible (matrix/probe-map ausentes) o sin "
                       "clases suficientes."),
            "axis_gene": AXIS_GENE,
            "candidates": [],
            "external_expansion": _external_expansion_note(),
        }

    genes: list[str] = ds["genes"]
    X: list[list[float]] = ds["X"]
    y: list[int] = ds["y"]
    n_patients = len(set(ds["groups"]))

    if AXIS_GENE not in genes:
        return {
            "available": False,
            "reason": f"{AXIS_GENE} (ancla del eje) no está en los probes mapeados.",
            "axis_gene": AXIS_GENE,
            "candidates": [],
            "external_expansion": _external_expansion_note(),
        }

    axis_idx = genes.index(AXIS_GENE)
    apa_rows = [row for row, label in zip(X, y) if label == 1]
    normal_rows = [row for row, label in zip(X, y) if label == 0]
    axis_apa = _column(apa_rows, axis_idx)
    coefs = _model_coefs()

    rows = []
    for j, gene in enumerate(genes):
        if gene == AXIS_GENE:
            continue
        gene_apa = _column(apa_rows, j)
        corr = _pearson(gene_apa, axis_apa)
        mean_apa = sum(_column(apa_rows, j)) / max(1, len(apa_rows))
        mean_normal = sum(_column(normal_rows, j)) / max(1, len(normal_rows))
        differential = mean_apa - mean_normal
        coef = coefs.get(gene)

        # Coherencia de dirección: ¿la correlación con el eje y el diferencial
        # apuntan en el mismo sentido positivo (sube con la enfermedad)?
        corr_v = 0.0 if corr is None else corr
        coherent = corr_v > 0 and differential > 0
        if coef is not None:
            coherent = coherent and coef > 0

        # Score de ligadura al eje (0-100, COMPUTACIONAL):
        #  - correlación positiva con CYP11B2 (hasta 55 pts)
        #  - diferencial positivo APA vs normal (hasta 30 pts)
        #  - coherencia con el modelo (15 pts)
        pts = 0.0
        pts += max(0.0, corr_v) * 55.0
        pts += min(1.0, max(0.0, differential / 2.0)) * 30.0   # ~2 log2 satura
        if coef is not None and coef > 0 and corr_v > 0:
            pts += 15.0
        score = round(max(0.0, min(100.0, pts)), 1)

        if corr is None:
            linkage = "unknown"
        elif corr_v <= -0.3:
            linkage = "anti_correlated"
        else:
            linkage = _band(corr_v, 0.6, 0.3)  # high|medium|low

        # Estado de la HIPÓTESIS (nunca lab-ready):
        if linkage == "anti_correlated":
            status = "DISCARD-HYPOTHESIS"
        elif linkage in ("high", "medium") and coherent and score >= 45:
            status = "EXPERT-REVIEW-READY"
        elif linkage in ("high", "medium", "low") and score >= 25:
            status = "AMBER-HYPOTHESIS"
        else:
            status = "WEAK-HYPOTHESIS"

        rows.append({
            "gene": gene,
            "axis_correlation": None if corr is None else round(corr, 3),
            "linkage": linkage,
            "apa_vs_normal_log2": round(differential, 3),
            "model_coef": None if coef is None else round(coef, 3),
            "direction_coherent": coherent,
            "axis_linkage_score": score,
            "hypothesis_status": status,
            "lab_ready": False,
            "why": _why(linkage, coherent, corr_v, differential, coef),
            "next_evidence_needed": (
                "Co-expresión = CORRELACIÓN, no presentación ni causalidad. "
                "Falta: confirmar superficie (IHC), 2do dataset independiente, "
                "y revisión experta. La expansión genome-wide está pendiente "
                "(ver external_expansion)."),
        })

    rows.sort(key=lambda r: (-r["axis_linkage_score"], r["gene"]))
    return {
        "available": True,
        "axis_gene": AXIS_GENE,
        "dataset": "GSE64957 (APA vs ZG/ZF normal, Conn's)",
        "n_apa": ds["n_apa"],
        "n_normal": ds["n_normal"],
        "n_patients": n_patients,
        "n_genes_evaluated": len(rows),
        "candidates": rows,
        "external_expansion": _external_expansion_note(),
    }


def _why(linkage: str, coherent: bool, corr: float, diff: float,
         coef: Optional[float]) -> str:
    if linkage == "anti_correlated":
        return (f"DESCARTE: co-varía en sentido OPUESTO al eje CYP11B2 "
                f"(r={corr:.2f}); baja cuando sube la firma de aldosterona-sintasa.")
    if linkage == "unknown":
        return "Desconocido: varianza insuficiente para estimar correlación."
    sign = "coherente" if coherent else "señal mixta"
    extra = "" if coef is None else f"; coef modelo={coef:.2f}"
    return (f"Ligadura {linkage} al eje CYP11B2 (r={corr:.2f}, "
            f"diferencial APA-normal={diff:.2f} log2; {sign}{extra}). "
            "Hipótesis de co-expresión para revisión, NO presentación demostrada.")


def _external_expansion_note() -> dict:
    """El hallazgo más valioso podría estar FUERA de los 12 genes-semilla.

    Para un barrido genome-wide se necesita el mapa probe->gen COMPLETO de la
    plataforma GPL10739 (hoy sólo hay probes de los genes-semilla). Eso es
    EVIDENCIA/DATO externo, no más cómputo.
    """
    return {
        "status": "pending",
        "what": ("Barrido de co-expresión GENOME-WIDE sobre la matriz completa de "
                 "GSE64957 (no sólo los 12 genes-semilla)."),
        "blocker": ("Falta el mapa probe->gen completo de la plataforma GPL10739 "
                    "(actualmente sólo se mapearon los probes de los genes-semilla)."),
        "resource": "GEO Platform GPL10739 (annotation SOFT/full table)",
        "honest_note": ("Esto es un dato externo a conseguir, NO un fix de software. "
                        "Sin la anotación completa, el agente sólo puede co-expresar "
                        "los genes ya mapeados."),
    }
