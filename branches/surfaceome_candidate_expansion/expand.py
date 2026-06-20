"""expand.py — Surfaceome candidate expansion (replicacion-first, gates estrictos).

Pipeline honesto:
  1) pool = genes UP en los 2 datasets INDEPENDIENTES (GSE156931 + GSE60042),
     RECHAZANDO discordantes. (offline, reproducible desde los CSV del repo).
  2) superficie: cruce con HPA (cacheado; opt-in --fetch-hpa para refrescar online).
  3) gates + comparacion vs HTR4 + criterio de muerte / experimento mas barato.

LIMITES HONESTOS:
  - Los datasets 2/3 son log2FC POR GEN (agregado), no por-muestra: no se puede
    calcular robustez por-muestra/outlier para ellos (solo GSE64957 es por-muestra).
  - normal-adrenal y off-target genome-wide NO estan localmente para genes arbitrarios
    -> quedan 'unknown' hasta consulta GTEx/HPA. Por eso NINGUN candidato nuevo puede
    superar a HTR4 sin evidencia de superficie + seguridad: se marca explicitamente.
"""
from __future__ import annotations
import csv
import html
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from branches.apa_predictive_model.cross_dataset import (
    load_second_dataset, load_third_dataset)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
HPA_CACHE = HERE / "surfaceome_hpa_cache.csv"
THERA_HPA = ROOT / "branches" / "theranostics" / "examples" / "hpa_crosscheck.csv"

POOL_THRESHOLD = 0.5     # log2FC minimo en AMBOS independientes (fold meaningful)
FLAT = 0.15
HTR4_REF = "HTR4"        # candidato a batir

DISCLAIMER = ("Señal in silico. NO cura/tratamiento/validado/lab-ready. Replicacion = "
              "robustez computacional, NO exito wet-lab. Cada candidato tiene criterio "
              "de muerte. Cheapest-first (IHC) antes de cualquier gasto.")


def replicated_pool(min_log2fc: float = POOL_THRESHOLD) -> list[dict]:
    """Genes UP en los 2 datasets independientes; descarta discordantes."""
    d2, d3 = load_second_dataset(), load_third_dataset()
    pool = []
    for g in set(d2) & set(d3):
        v2, v3 = d2[g], d3[g]
        # rechazar discordante (uno sube, otro baja, ambos no planos)
        if (v2 > FLAT and v3 < -FLAT) or (v2 < -FLAT and v3 > FLAT):
            continue
        if v2 >= min_log2fc and v3 >= min_log2fc:
            pool.append({
                "gene": g,
                "log2fc_GSE156931": round(v2, 3),
                "log2fc_GSE60042": round(v3, 3),
                "mean_log2fc": round((v2 + v3) / 2, 3),
                "replication": "up_in_2_independent",
            })
    pool.sort(key=lambda r: -r["mean_log2fc"])
    return pool


def _load_surface_map() -> dict[str, str]:
    """{GENE: surface_evidence} desde cache HPA expansion + crosscheck teranostico."""
    out: dict[str, str] = {}
    for path in (THERA_HPA, HPA_CACHE):
        if path.exists():
            for r in csv.DictReader(path.open(encoding="utf-8", newline="")):
                g = str(r.get("gene", "")).strip().upper()
                pm = (r.get("hpa_plasma_membrane") or "").strip().lower()
                sub = (r.get("hpa_subcellular_main") or "").strip().lower()
                if not g:
                    continue
                if pm == "yes":
                    out[g] = "confirmed"
                elif pm == "no":
                    out[g] = "no"
                elif "plasma membrane" in sub:
                    out[g] = "confirmed"
                elif sub:
                    out[g] = "no"
                else:
                    out.setdefault(g, "unknown")
    return out


def fetch_hpa_for(genes: list[str], limit: int = 60) -> Path:
    """OPT-IN online: consulta HPA (subcelular) para los top genes -> cache CSV."""
    from branches.theranostics.fetch_hpa import api_crosscheck, CROSS_COLUMNS
    rows = api_crosscheck(genes[:limit])
    with HPA_CACHE.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CROSS_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return HPA_CACHE


def build_rows(fetch_hpa: bool = False, top: int = 60) -> dict:
    pool = replicated_pool()
    if fetch_hpa and pool:
        try:
            fetch_hpa_for([r["gene"] for r in pool], limit=top)
        except Exception as exc:  # noqa: BLE001
            print(f"[surfaceome] HPA online fallo (sigo offline): {exc}")
    surf = _load_surface_map()
    htr4_mean = next((r["mean_log2fc"] for r in pool if r["gene"] == HTR4_REF), None)

    out = []
    for r in pool[:top]:
        g = r["gene"]
        surface = surf.get(g, "unknown")
        # modalidad: solo superficie confirmada habilita teranostico/delivery
        if surface == "confirmed":
            modality = "theranostic/imaging (superficie confirmada — falta ventana+off-target)"
        elif surface == "no":
            modality = "marker only (intracelular/no superficie)"
        else:
            modality = "unknown (requiere HPA/IHC para clasificar)"
        # vs HTR4: nadie 'gana' sin superficie confirmada + seguridad (no local)
        beats = (htr4_mean is not None and r["mean_log2fc"] > htr4_mean
                 and surface == "confirmed")
        if surface != "confirmed":
            beats_txt = ("NO supera a HTR4: superficie no confirmada (HPA/IHC pendiente). "
                         "Replica, pero sin evidencia de membrana no es mejor blanco.")
        elif beats:
            beats_txt = ("Replica MAS fuerte que HTR4 y superficie confirmada; "
                         "PERO off-target/adrenal-normal genome-wide NO evaluados -> "
                         "candidato a IHC junto a HTR4, NO 'mejor' aun.")
        else:
            beats_txt = "Superficie confirmada pero replica igual/menos que HTR4."
        waste = "MEDIUM" if surface == "confirmed" else "HIGH"
        out.append({
            "gene": g,
            "reason_found": "up_in_2_independent (replicacion APA-vs-normal)",
            "log2fc_GSE156931": r["log2fc_GSE156931"],
            "log2fc_GSE60042": r["log2fc_GSE60042"],
            "mean_log2fc": r["mean_log2fc"],
            "replication": r["replication"],
            "surface_evidence": surface,
            "normal_adrenal_risk": "unknown (genome-wide; requiere GTEx/HPA)",
            "offtarget_risk": "unknown (genome-wide; requiere GTEx/HPA)",
            "modality": modality,
            "vs_htr4": beats_txt,
            "cheapest_next_experiment": (
                "HPA/IHC de superficie en APA vs adrenal normal (mismo filtro barato "
                "que HTR4) ANTES de cualquier ligando/PET."),
            "kill_criterion": (
                "MUERE si HPA/IHC no muestra proteina de superficie en APA, o si "
                "aparece discordante al sumar mas datasets, o off-target alto en "
                "tejido vital."),
            "go_criterion": (
                "GO a IHC solo si HPA sugiere membrana plasmatica; aun asi revision "
                "experta, NO lab-ready."),
            "wasted_money_risk": waste,
            "risk_for_cheap_IHC": waste,
            "risk_for_expensive_lab": "HIGH (PET/ligando/entrega bloqueados hasta IHC)",
            "lab_ready": False,
        })
    return {"htr4_mean_log2fc": htr4_mean, "pool_size": len(pool), "rows": out}


def write_reports(fetch_hpa: bool = False) -> dict:
    res = build_rows(fetch_hpa=fetch_hpa)
    rows = res["rows"]
    DOCS.mkdir(parents=True, exist_ok=True)
    confirmed = [r["gene"] for r in rows if r["surface_evidence"] == "confirmed"]
    L = ["# SURFACEOME CANDIDATE EXPANSION", "", f"> {DISCLAIMER}", "",
         f"Generado: {datetime.now().isoformat(timespec='seconds')}", "",
         f"Pool replicado (UP en GSE156931 **y** GSE60042, log2FC≥{POOL_THRESHOLD}, "
         f"sin discordancia): **{res['pool_size']} genes**.",
         f"HTR4 mean log2FC (referencia a batir): **{res['htr4_mean_log2fc']}**.",
         f"Con superficie CONFIRMADA por HPA en el top: **{len(confirmed)}** "
         f"({', '.join(confirmed) or 'ninguno'}).", "",
         "## Veredicto honesto",
         "- La replicacion **reduce falsos positivos** (descarta lo que solo aparecia "
         "en un dataset), pero **NO** confirma superficie, ventana ni seguridad.",
         "- **Ningun candidato nuevo SUPERA a HTR4 todavia**: ninguno tiene a la vez "
         "replicacion fuerte + superficie confirmada + off-target/adrenal evaluados. "
         "Los que replican y tienen membrana confirmada son **co-candidatos a IHC** "
         "junto a HTR4, no 'mejores'.",
         "- Falsos positivos a vigilar: alto log2FC por **una sonda/outlier** "
         "(los datasets 2/3 son agregados; no hay robustez por-muestra para ellos).",
         "", "## Candidatos (top del pool replicado)",
         "| Gen | log2FC GSE156931 | log2FC GSE60042 | media | superficie | modalidad | vs HTR4 | riesgo gasto |",
         "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['gene']} | {r['log2fc_GSE156931']} | {r['log2fc_GSE60042']} | "
                 f"{r['mean_log2fc']} | {r['surface_evidence']} | {r['modality']} | "
                 f"{r['vs_htr4']} | **{r['wasted_money_risk']}** |")
    (DOCS / "SURFACEOME_CANDIDATE_EXPANSION.md").write_text("\n".join(L), encoding="utf-8")
    cols = list(rows[0].keys()) if rows else ["gene"]
    with (DOCS / "SURFACEOME_CANDIDATE_EXPANSION.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols)
                   + "</tr>" for r in rows)
    (DOCS / "SURFACEOME_CANDIDATE_EXPANSION.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Surfaceome expansion</title>"
        "<style>body{font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:16px}"
        "td,th{border:1px solid #1e3a5f;padding:5px;font-size:12px}table{border-collapse:collapse}"
        ".d{color:#facc15}</style>"
        f"<h2>Surfaceome Candidate Expansion</h2><p class=d>{html.escape(DISCLAIMER)}</p>"
        f"<table><tr>{''.join('<th>'+c+'</th>' for c in cols)}</tr>{body}</table>",
        encoding="utf-8")
    return {"pool_size": res["pool_size"], "confirmed_surface": confirmed,
            "md": str(DOCS / "SURFACEOME_CANDIDATE_EXPANSION.md")}
