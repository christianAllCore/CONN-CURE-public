"""genome_wide.py — Barrido de co-expresion GENOME-WIDE con el eje CYP11B2.

Usa el mapa probe->gen COMPLETO (descargado por fetch_platform) para medir, a traves
de TODO el transcriptoma de GSE64957, que genes co-varian con la firma de
aldosterona-sintasa (CYP11B2) en APA. Asi el "mejor hallazgo" puede estar FUERA de
los 12 genes-semilla -> mas candidatos.

REGLA DURA: sigue siendo CORRELACION, no causalidad ni presentacion. NUNCA lab-ready.
Sin numpy: estadistica en Python puro (memoria acotada: genes x ~55 muestras).
"""
from __future__ import annotations
import gzip
import json
import math
from pathlib import Path
from typing import Optional

from .engine import AXIS_GENE, _band, _pearson, bh_qvalues, pearson_pvalue

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
FULL_MAP = DATA / "GPL10739_full_probe_to_gene.json"

THERA_DATA = HERE.parent / "theranostics" / "data"
MATRIX = THERA_DATA / "GSE64957_series_matrix.txt.gz"

SEED_GENES = {"CXCR4", "HTR4", "DLK1", "GIPR", "CACNA1D", "CYP11B2", "MC2R",
              "KCNJ5", "LHCGR", "AGTR1", "NCAM1", "ATP1A1"}


def available() -> bool:
    return FULL_MAP.exists() and MATRIX.exists()


def _split_quoted(line: str) -> list[str]:
    parts = line.rstrip("\n").split("\t")[1:]
    return [p.strip().strip('"') for p in parts]


def _load_samples() -> tuple[list[str], list[dict]]:
    titles: list[str] = []
    sources: list[str] = []
    gsms: list[str] = []
    with gzip.open(MATRIX, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("!Sample_title"):
                titles = _split_quoted(line)
            elif line.startswith("!Sample_source_name_ch1"):
                sources = _split_quoted(line)
            elif line.startswith("!Sample_geo_accession"):
                gsms = _split_quoted(line)
            elif line.startswith("!series_matrix_table_begin"):
                break
    samples = []
    for i in range(len(gsms)):
        title = titles[i] if i < len(titles) else ""
        src = sources[i] if i < len(sources) else ""
        label = title.split(" of ")[0].strip().upper() if " of " in title else ""
        patient = title.split(" of ")[-1].strip() if " of " in title else f"S{i}"
        disease = ("Conn" if "conn" in src.lower()
                   else ("Pheo" if "pheo" in src.lower() else src))
        samples.append({"gsm": gsms[i], "label": label, "patient": patient,
                        "disease": disease})
    return gsms, samples


def _load_matrix_data() -> dict:
    """Carga la matriz GSE64957 + el mapa completo GPL10739 una sola vez.
    Devuelve dict con n / apa_idx / normal_idx / gene_sums / gene_counts / gene_vec,
    o {'available': False, 'reason': ...}. Compartido por compute() y compute_module()."""
    if not available():
        return {"available": False,
                "reason": ("Falta el mapa completo GPL10739 o la matriz. Corre primero "
                           "fetch_platform (descarga opt-in).")}
    gene_to_probes = json.loads(FULL_MAP.read_text(encoding="utf-8"))
    probe_to_gene: dict[str, str] = {}
    for gene, probes in gene_to_probes.items():
        for p in probes:
            probe_to_gene[str(p)] = gene

    gsms, samples = _load_samples()
    n = len(gsms)
    apa_idx = [i for i, s in enumerate(samples)
               if s["label"] == "APA" and s["disease"] == "Conn"]
    normal_idx = [i for i, s in enumerate(samples)
                  if s["label"] in ("ZG", "ZF") and s["disease"] == "Conn"]
    if not apa_idx or not normal_idx:
        return {"available": False,
                "reason": "No se pudieron identificar muestras APA vs ZG/ZF (Conn)."}

    gene_sums: dict[str, list[float]] = {}
    gene_counts: dict[str, list[int]] = {}
    in_table = False
    header_seen = False
    with gzip.open(MATRIX, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("!series_matrix_table_begin"):
                in_table = True
                continue
            if line.startswith("!series_matrix_table_end"):
                break
            if not in_table:
                continue
            cells = line.rstrip("\n").split("\t")
            if not header_seen:
                header_seen = True
                continue
            probe = cells[0].strip('"')
            gene = probe_to_gene.get(probe)
            if not gene:
                continue
            if gene not in gene_sums:
                gene_sums[gene] = [0.0] * n
                gene_counts[gene] = [0] * n
            gs = gene_sums[gene]
            gc = gene_counts[gene]
            for i, raw in enumerate(cells[1:]):
                if i >= n:
                    break
                raw = raw.strip().strip('"')
                if raw in ("", "NA", "null", "None"):
                    continue
                try:
                    v = float(raw)
                except ValueError:
                    continue
                gs[i] += v
                gc[i] += 1

    def gene_vec(gene: str) -> Optional[list[float]]:
        if gene not in gene_sums:
            return None
        gs, gc = gene_sums[gene], gene_counts[gene]
        return [gs[i] / gc[i] if gc[i] else float("nan") for i in range(n)]

    return {"available": True, "n": n, "apa_idx": apa_idx, "normal_idx": normal_idx,
            "gene_sums": gene_sums, "gene_counts": gene_counts, "gene_vec": gene_vec}


def compute(top_n: int = 40, min_abs_corr: float = 0.5,
            only_new: bool = True, fdr_alpha: float = 0.10,
            max_candidates: int = 150) -> dict:
    """Barrido genome-wide. Devuelve hipotesis nuevas co-expresadas con el eje,
    con FDR (Benjamini-Hochberg) por candidato para AMPLIAR sin ruido escondido.

    top_n: minimo a devolver. min_abs_corr: umbral de |r| para entrar al pool.
    fdr_alpha: q-valor para marcar 'significativo'. max_candidates: tope del
    abanico ampliado (todos los FDR-significativos hasta este tope). only_new:
    excluir los 12 genes-semilla (para resaltar candidatos NUEVOS).
    """
    data = _load_matrix_data()
    if not data.get("available"):
        return {"available": False, "reason": data.get("reason", ""), "candidates": []}
    n = data["n"]
    apa_idx = data["apa_idx"]
    normal_idx = data["normal_idx"]
    gene_sums = data["gene_sums"]
    _gene_vec = data["gene_vec"]

    axis_vec = _gene_vec(AXIS_GENE)
    if axis_vec is None:
        return {"available": False,
                "reason": f"{AXIS_GENE} no presente en el barrido.", "candidates": []}
    axis_apa = [axis_vec[i] for i in apa_idx]
    if any(v != v for v in axis_apa):
        return {"available": False,
                "reason": f"{AXIS_GENE} con valores faltantes en APA.", "candidates": []}

    rows = []
    m_tests = 0   # nº total de genes con correlacion valida (para el FDR)
    n_corr = len(apa_idx)
    for gene in gene_sums:
        if gene == AXIS_GENE:
            continue
        if only_new and gene in SEED_GENES:
            continue
        vec = _gene_vec(gene)
        if vec is None:
            continue
        gene_apa = [vec[i] for i in apa_idx]
        if any(v != v for v in gene_apa):
            continue
        corr = _pearson(gene_apa, axis_apa)
        if corr is None:
            continue
        m_tests += 1   # gen testeado (cuenta para la correccion por multiplicidad)
        if abs(corr) < min_abs_corr:
            continue
        mean_apa = sum(vec[i] for i in apa_idx) / len(apa_idx)
        mean_normal = sum(vec[i] for i in normal_idx if vec[i] == vec[i]) / max(
            1, sum(1 for i in normal_idx if vec[i] == vec[i]))
        differential = mean_apa - mean_normal
        corr_v = corr
        pts = max(0.0, corr_v) * 55.0
        pts += min(1.0, max(0.0, differential / 2.0)) * 30.0
        if corr_v > 0 and differential > 0:
            pts += 15.0
        score = round(max(0.0, min(100.0, pts)), 1)
        if corr_v <= -0.3:
            linkage = "anti_correlated"
        else:
            linkage = _band(corr_v, 0.6, 0.3)
        coherent = corr_v > 0 and differential > 0
        # Genome-wide = CORRELACION que AUN NO paso los gates de seguridad. Por eso
        # NO usa 'EXPERT-REVIEW-READY' (sugeriria que ya paso el filtro): vocabulario
        # honesto de DESCUBRIMIENTO. El gating real lo hace genome_wide_gates.py.
        if linkage in ("high", "medium") and coherent and score >= 45:
            status = "DISCOVERY-CORRELATION"
        elif linkage in ("high", "medium", "low") and score >= 25:
            status = "DISCOVERY-WEAK"
        elif linkage == "anti_correlated":
            status = "DISCARD-HYPOTHESIS"
        else:
            status = "WEAK-HYPOTHESIS"
        rows.append({
            "gene": gene,
            "axis_correlation": round(corr, 3),
            "p_value": pearson_pvalue(corr, n_corr),
            "linkage": linkage,
            "apa_vs_normal_log2": round(differential, 3),
            "axis_linkage_score": score,
            "hypothesis_status": status,
            "is_novel_vs_seed": gene not in SEED_GENES,
            "lab_ready": False,
            "next_evidence_needed": (
                "Co-expresion GENOME-WIDE = CORRELACION con el eje, NO presentacion. "
                "Falta: confirmar superficie (IHC), 2do dataset independiente y "
                "revision experta. Candidato NUEVO fuera de la semilla."),
        })

    # ── FDR (Benjamini-Hochberg) sobre TODOS los genes testeados ──────────────
    # Los candidatos (|r|>=umbral) son los de MENOR p; su rango global = posicion
    # ordenada por p. Asi ampliar el abanico no mete ruido escondido: cada
    # candidato lleva su q-valor (tasa de falsos esperada).
    rows.sort(key=lambda r: r["p_value"])
    qvals = bh_qvalues([r["p_value"] for r in rows], max(m_tests, len(rows)))
    for r, q in zip(rows, qvals):
        r["q_value"] = q
        r["fdr_significant"] = bool(q < fdr_alpha)
        r["p_value"] = round(r["p_value"], 6)
        r["q_value"] = round(q, 6)

    n_sig = sum(1 for r in rows if r["fdr_significant"])
    # Conjunto AMPLIADO honesto: todos los FDR-significativos (tope max_candidates);
    # si hay menos que top_n, completar con los mejores por score para no quedar corto.
    rows.sort(key=lambda r: (-r["axis_linkage_score"], r["gene"]))
    significant = [r for r in rows if r["fdr_significant"]]
    if len(significant) >= top_n:
        selected = significant[:max_candidates]
    else:
        extra = [r for r in rows if not r["fdr_significant"]]
        selected = (significant + extra)[:top_n]

    return {
        "available": True,
        "axis_gene": AXIS_GENE,
        "dataset": "GSE64957 genome-wide (APA vs ZG/ZF normal, Conn's)",
        "n_apa": len(apa_idx),
        "n_normal": len(normal_idx),
        "n_genes_scanned": len(gene_sums),
        "n_genes_tested": m_tests,
        "min_abs_corr": min_abs_corr,
        "fdr_alpha": fdr_alpha,
        "n_candidates_raw": len(rows),
        "n_fdr_significant": n_sig,
        "only_new_vs_seed": only_new,
        "candidates": selected,
    }


def _zscore(vals: list[float]) -> Optional[list[float]]:
    """z-score de una lista (muestra). Devuelve None si varianza ~0."""
    clean = [v for v in vals if v == v]
    if len(clean) < 2:
        return None
    m = sum(clean) / len(clean)
    var = sum((v - m) ** 2 for v in clean) / (len(clean) - 1)
    sd = var ** 0.5
    if sd <= 0:
        return None
    return [(v - m) / sd if v == v else float("nan") for v in vals]


def compute_module(top_n: int = 40, module_k: int = 60, min_abs_corr: float = 0.5,
                   fdr_alpha: float = 0.10, max_candidates: int = 150,
                   only_new: bool = True) -> dict:
    """Eje de enfermedad DENOISED (module eigengene, estilo WGCNA).

    En vez de un solo gen ruidoso (CYP11B2) sobre n=14, construye el MODULO de los
    top-K genes mas co-expresados con CYP11B2 y usa su EIGENGENE (media de z-scores
    por muestra) como eje. Re-correlaciona TODO el transcriptoma con ese eje robusto.
    Un eje promediado reduce el ruido de muestra pequena -> mas/mejores candidatos
    pueden superar el FDR, de forma defendible. Sigue siendo CORRELACION, NUNCA lab-ready.
    """
    data = _load_matrix_data()
    if not data.get("available"):
        return {"available": False, "reason": data.get("reason", ""), "candidates": []}
    n = data["n"]
    apa_idx = data["apa_idx"]
    normal_idx = data["normal_idx"]
    gene_sums = data["gene_sums"]
    _gene_vec = data["gene_vec"]
    n_corr = len(apa_idx)

    axis_vec = _gene_vec(AXIS_GENE)
    if axis_vec is None:
        return {"available": False, "reason": f"{AXIS_GENE} no presente.", "candidates": []}
    axis_apa = [axis_vec[i] for i in apa_idx]
    if any(v != v for v in axis_apa):
        return {"available": False, "reason": f"{AXIS_GENE} con faltantes en APA.", "candidates": []}

    # 1) Módulo = top-K genes por |r| con CYP11B2 (en muestras APA) + el ancla.
    apa_vecs: dict[str, list[float]] = {}
    corrs: list[tuple[float, str]] = []
    for gene in gene_sums:
        if gene == AXIS_GENE:
            continue
        vec = _gene_vec(gene)
        if vec is None:
            continue
        ga = [vec[i] for i in apa_idx]
        if any(v != v for v in ga):
            continue
        apa_vecs[gene] = ga
        c = _pearson(ga, axis_apa)
        if c is not None:
            corrs.append((abs(c), gene))
    corrs.sort(reverse=True)
    module_genes = [AXIS_GENE] + [g for _, g in corrs[:module_k]]
    module_set = set(module_genes)

    # 2) Eigengene = media de z-scores del módulo por muestra APA.
    z_cols = []
    for g in module_genes:
        ga = axis_apa if g == AXIS_GENE else apa_vecs.get(g)
        if ga is None:
            continue
        z = _zscore(ga)
        if z is not None:
            z_cols.append(z)
    if len(z_cols) < 3:
        return {"available": False, "reason": "Módulo insuficiente para eigengene.",
                "candidates": []}
    eigengene = [sum(z_cols[k][i] for k in range(len(z_cols))) / len(z_cols)
                 for i in range(n_corr)]

    # 3) Re-correlacionar genes FUERA del módulo con el eigengene + diferencial + FDR.
    # HONESTIDAD: los genes del módulo correlacionan con su PROPIO eigengene por
    # construcción (circular) -> se EXCLUYEN de la prueba de descubrimiento. El módulo
    # se reporta aparte como 'eje denoised' (contexto), no como hallazgos nuevos.
    rows = []
    m_tests = 0
    for gene, ga in apa_vecs.items():
        if only_new and gene in SEED_GENES:
            continue
        if gene in module_set:
            continue
        c = _pearson(ga, eigengene)
        if c is None:
            continue
        m_tests += 1
        if abs(c) < min_abs_corr:
            continue
        vec = _gene_vec(gene)
        mean_apa = sum(vec[i] for i in apa_idx) / len(apa_idx)
        nv = [vec[i] for i in normal_idx if vec[i] == vec[i]]
        mean_normal = sum(nv) / max(1, len(nv))
        diff = mean_apa - mean_normal
        pts = (max(0.0, c) * 55.0 + min(1.0, max(0.0, diff / 2.0)) * 30.0
               + (15.0 if c > 0 and diff > 0 else 0.0))
        score = round(max(0.0, min(100.0, pts)), 1)
        linkage = "anti_correlated" if c <= -0.3 else _band(c, 0.6, 0.3)
        coherent = c > 0 and diff > 0
        if linkage in ("high", "medium") and coherent and score >= 45:
            status = "DISCOVERY-CORRELATION"
        elif linkage in ("high", "medium", "low") and score >= 25:
            status = "DISCOVERY-WEAK"
        elif linkage == "anti_correlated":
            status = "DISCARD-HYPOTHESIS"
        else:
            status = "WEAK-HYPOTHESIS"
        rows.append({
            "gene": gene, "axis_correlation": round(c, 3),
            "p_value": pearson_pvalue(c, n_corr), "linkage": linkage,
            "apa_vs_normal_log2": round(diff, 3), "axis_linkage_score": score,
            "hypothesis_status": status, "is_novel_vs_seed": gene not in SEED_GENES,
            "in_module": gene in module_set, "lab_ready": False,
            "next_evidence_needed": (
                "Co-expresion con el EJE-MODULO (eigengene denoised), NO presentacion. "
                "Falta superficie (IHC), 2do dataset independiente y revision experta."),
        })
    rows.sort(key=lambda r: r["p_value"])
    qv = bh_qvalues([r["p_value"] for r in rows], max(m_tests, len(rows)))
    for r, q in zip(rows, qv):
        r["q_value"] = round(q, 6)
        r["fdr_significant"] = bool(q < fdr_alpha)
        r["p_value"] = round(r["p_value"], 6)
    n_sig = sum(1 for r in rows if r["fdr_significant"])
    rows.sort(key=lambda r: (-r["axis_linkage_score"], r["gene"]))
    sig = [r for r in rows if r["fdr_significant"]]
    selected = (sig[:max_candidates] if len(sig) >= top_n
                else (sig + [r for r in rows if not r["fdr_significant"]])[:top_n])
    # Módulo (eje denoised) como contexto: nombres + |r| con CYP11B2. NO son hallazgos
    # nuevos (definen el eje); se reportan para transparencia.
    module_info = [{"gene": g, "abs_corr_cyp11b2": round(a, 3)} for a, g in corrs[:module_k]]
    return {
        "available": True, "axis_gene": AXIS_GENE, "mode": "module_eigengene",
        "module_size": len(module_genes), "module_k": module_k,
        "module_genes": [g for _, g in corrs[:module_k]],
        "module_info": module_info,
        "module_note": ("El módulo (top genes co-expresados con CYP11B2) define el eje "
                        "denoised; sus miembros correlacionan con su propio eigengene "
                        "(circular) y se EXCLUYEN del descubrimiento. Los 'candidates' "
                        "son genes FUERA del módulo: descubrimiento honesto con FDR."),
        "dataset": "GSE64957 genome-wide module-eigengene (APA vs ZG/ZF normal, Conn's)",
        "n_apa": len(apa_idx), "n_normal": len(normal_idx),
        "n_genes_scanned": len(gene_sums), "n_genes_tested": m_tests,
        "min_abs_corr": min_abs_corr, "fdr_alpha": fdr_alpha,
        "n_candidates_raw": len(rows), "n_fdr_significant": n_sig,
        "only_new_vs_seed": only_new, "candidates": selected,
    }
