"""derisk.py — Wet-lab SPEND de-risking (antes de gastar plata en laboratorio).

NO busca cura. NO promueve candidatos debiles. NO marca lab-ready. Para cada
hipotesis dice: que la APOYA, que la DEBILITA, su criterio de MUERTE, el
experimento MAS BARATO siguiente, y el riesgo de DESPERDICIAR plata (LOW/MED/HIGH).

Genera:
  <here>/dataset_manifest.json
  docs/WETLAB_SPEND_DECISION_MATRIX.{md,csv,html}
"""
from __future__ import annotations
import csv
import glob
import html
import json
from datetime import datetime
from pathlib import Path

from . import data_loader
from .cross_dataset import load_second_dataset, load_third_dataset
from .sample_robustness import compute_robustness, is_robust
from .validate import validate_candidates

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
MANIFEST = HERE / "dataset_manifest.json"

DISCLAIMER = ("Señal in silico. NO cura, NO tratamiento, NO validado, NO lab-ready. "
              "GREEN/score = solo computacional. Cada candidato tiene criterio de "
              "MUERTE. No gastar en wet-lab sin plan cheapest-first con STOP/GO.")

# Genes que son neoantigenos peptido-HLA (ruta distinta a teranostica de superficie)
PEPTIDE_DRIVER_GENES = {"CACNA1D", "KCNJ5", "ATP1A1", "ATP2B3"}


def _sanity(v) -> str:
    if v is None:
        return "N/A (gen no medido)"
    return f"PASS (up, log2FC {v:.2f})" if v > 0 else f"FAIL (no sube: {v:.2f})"


def build_manifest() -> dict:
    d2 = load_second_dataset()
    d3 = load_third_dataset()
    man = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": DISCLAIMER,
        "cyp11b2_note": "CYP11B2 (aldosterona sintasa) DEBE subir en APA: control de sanidad por dataset.",
        "datasets": [
            {"dataset_id": "GSE64957", "role": "primary_model",
             "platform": "Affymetrix GPL10739", "comparison": "APA vs ZG/ZF (Conn's)",
             "n_APA": 14, "n_normal": 27, "paired": False,
             "genes_parsed": "12 seed (modelo) / matrix completo" if data_loader.available() else 0,
             "cyp11b2_sanity": "PASS (model coef +0.91)" if data_loader.available() else "N/A (matrix ausente)",
             "active": data_loader.available(),
             "source": "GEO GSE64957"},
            {"dataset_id": "GSE156931", "role": "independent_replication",
             "platform": "Illumina GPL6883", "comparison": "APA vs AAG (adrenal adyacente)",
             "paired": False, "genes_parsed": len(d2),
             "cyp11b2_sanity": _sanity(d2.get("CYP11B2")), "active": bool(d2),
             "source": "GEO GSE156931"},
            {"dataset_id": "GSE60042", "role": "independent_replication",
             "platform": "Agilent GPL14550", "comparison": "APA vs AAG (pareado)",
             "paired": True, "genes_parsed": len(d3),
             "cyp11b2_sanity": _sanity(d3.get("CYP11B2")), "active": bool(d3),
             "source": "GEO GSE60042"},
        ],
    }
    man["triple_replication_active"] = bool(d2) and bool(d3)
    return man


def write_manifest() -> Path:
    MANIFEST.write_text(json.dumps(build_manifest(), indent=2, ensure_ascii=False),
                        encoding="utf-8")
    return MANIFEST


# ---------------- Matriz de decision de gasto ----------------

def _waste_risk(c: dict) -> str:
    """Riesgo de DESPERDICIAR el experimento BARATO (IHC). Alto = no gastar.

    Un candidato NO puede ser LOW si no es robusto por-muestra (outlier/probe/
    inconsistencia entre pacientes) o si es discordante entre datasets.
    """
    if c["final_status"] == "RED" or c["cross_dataset_consistency"] == "discordant":
        return "HIGH"
    if not is_robust(c["gene"]):
        return "HIGH"          # falso positivo por-muestra (outlier/probe/inconsistente)
    triple = c["cross_dataset_consistency"] == "triple_confirmed"
    if (c["final_status"] == "EXPERT-REVIEW-READY" and triple
            and c["whole_body_offtarget_penalty"] == "low"
            and c["normal_adrenal_penalty"] != "high"
            and c["surface_evidence"] != "no"):
        return "LOW"
    return "MEDIUM"


def _dual_risk(c: dict, ihc_risk: str) -> dict:
    """P2: separar riesgo del experimento BARATO (IHC) del LAB CARO. El caro queda
    BLOQUEADO hasta que el barato pase (en software nunca hay resultado de IHC)."""
    is_pep = c["gene"] in PEPTIDE_DRIVER_GENES
    if ihc_risk == "LOW":
        allowed = "IHC barato (APA vs adrenal normal)"
    elif c["surface_evidence"] == "no" and ihc_risk != "HIGH":
        allowed = "IHC confirmatoria de marcador (intracelular)"
    else:
        allowed = "NINGUNO — no gastar"
    return {
        "risk_for_cheap_IHC": ihc_risk,
        "risk_for_PET_or_ligand": "HIGH (bloqueado hasta que IHC confirme membrana + APA>normal)",
        "risk_for_delivery_or_ablation": "HIGH (sin evidencia de internalizacion)",
        "risk_for_T_cell_assay": ("HIGH (ruta peptido-HLA: bloqueado hasta MS de presentacion)"
                                  if is_pep else "N/A (no es ruta peptido-HLA)"),
        "allowed_next_spend": allowed,
        "blocked_spend": ("PET / ligando / anticuerpo / entrega / ablacion (hasta IHC); "
                          "ensayos de celulas T (hasta MS de presentacion natural)"),
    }


def _route(c: dict) -> str:
    if c["surface_evidence"] == "no":
        return "marcador/silencing (intracelular)"
    if c["normal_adrenal_penalty"] == "high":
        return "imaging/diagnostico (fondo adrenal alto)"
    return "teranostico de superficie (candidato)"


def _cheapest_experiment(c: dict) -> str:
    if c["final_status"] == "RED":
        return "NINGUNO — no gastar. Ver criterio de muerte."
    if c["surface_evidence"] == "no":
        return ("No es blanco de superficie (intracelular). Solo IHC confirmatoria "
                "de marcador APA; NO gastar en ligando/PET/entrega.")
    # superficie annotated/unknown/confirmed -> IHC primero
    return ("IHC de proteina en tejido APA vs adrenal normal (lo MAS barato) ANTES "
            "de ligando/PET/anticuerpo. Confirmar superficie + ventana APA>normal.")


def _kill_criterion(c: dict) -> str:
    parts = []
    if c["cross_dataset_consistency"] == "discordant":
        parts.append("YA discordante entre datasets independientes (señal poco fiable).")
    if c["whole_body_offtarget_penalty"] == "high":
        parts.append("off-target ALTO en tejido vital (riesgo sistemico).")
    if c["apa_specificity"] == "negative":
        parts.append("baja en APA vs adrenal normal (no especifico).")
    parts.append("MUERE si IHC no muestra proteina en superficie de APA, o si es "
                 "igual/mayor en adrenal normal (sin ventana).")
    if c["normal_adrenal_penalty"] == "high":
        parts.append("MUERE como terapia si IHC confirma expresion alta en corteza normal.")
    return " ".join(parts)


def _go_criterion(c: dict) -> str:
    if c["final_status"] == "RED":
        return "Sin GO: descartado por criterio de muerte ya cumplido."
    return ("GO al siguiente paso (mas caro) SOLO si IHC confirma proteina en "
            "superficie de APA con ventana clara vs adrenal normal Y off-target bajo. "
            "Aun asi: revision experta, NO lab-ready.")


def build_rows() -> list[dict]:
    res = validate_candidates()
    rob = compute_robustness()
    out = []
    for c in res["candidates"]:
        ihc_risk = _waste_risk(c)
        rb = rob.get(c["gene"], {})
        row = {
            "candidate": c["gene"],
            "route": _route(c),
            "status": c["final_status"],
            "supporting": (f"spec {c['apa_specificity']}; xdata "
                           f"{c['cross_dataset_consistency']}; surface {c['surface_evidence']}"),
            "weakening": (f"adrenal-normal {c['normal_adrenal_penalty']}; off-target "
                          f"{c['whole_body_offtarget_penalty']}; "
                          + ("neoantigeno peptido-HLA aparte" if c["gene"] in PEPTIDE_DRIVER_GENES else "—")),
            "replication": c["cross_dataset_consistency"],
            "surface": c["surface_evidence"],
            "normal_adrenal_risk": c["normal_adrenal_penalty"],
            "offtarget_risk": c["whole_body_offtarget_penalty"],
            # P3 robustez por-muestra (GSE64957)
            "sample_consistency_score": rb.get("sample_consistency_score", "n/a"),
            "fraction_apa_above_normal_median": rb.get("fraction_apa_above_normal_median", "n/a"),
            "lopo_direction_stability": rb.get("lopo_direction_stability", "n/a"),
            "outlier_sensitivity": rb.get("outlier_sensitivity", "n/a"),
            "probe_count": rb.get("probe_count", "n/a"),
            "probe_mapping_confidence": rb.get("probe_mapping_confidence", "n/a"),
            "cheapest_next_experiment": _cheapest_experiment(c),
            "kill_criterion": _kill_criterion(c),
            "go_criterion": _go_criterion(c),
            "wasted_money_risk": ihc_risk,   # = risk_for_cheap_IHC (compat)
            "lab_ready": False,
        }
        row.update(_dual_risk(c, ihc_risk))
        out.append(row)
    # ordenar: menor riesgo de desperdicio primero, luego score implicito por estado
    order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
    out.sort(key=lambda r: (order[r["wasted_money_risk"]], r["candidate"]))
    return out


PEPTIDE_NOTE = (
    "## Ruta Peptido-HLA (neoantigenos de mutaciones driver: FLAMAVDNL/CACNA1D, "
    "GVLSGEFLK/CACNA1D, CPEGIILRL/KCNJ5, RWIGAILCF/ATP1A1, ...)\n"
    "- Estado: **AMBER** (presentacion natural NO probada).\n"
    "- REGLA DE GASTO: **NO gastar en ensayos de celulas T (ELISpot/tetrameros) "
    "todavia.** Primero probar PRESENTACION NATURAL.\n"
    "- Cheapest-first: (1) buscar inmunopeptidomica MS publica de APA; (2) tipado "
    "HLA del tejido + MS dirigida del peptido. Solo si el peptido se DETECTA por MS "
    "-> recien ahi ELISpot de IFN-gamma (neoantigeno vs wild-type, control de "
    "reactividad cruzada).\n"
    "- Riesgo si se gasta antes: **ALTO** — la mayoria de peptidos predichos no se "
    "presentan; pagar T-cell sin MS es plata probablemente perdida.\n"
    "- Criterio de muerte: si MS no detecta el peptido en HLA de APA, o si difiere "
    "del wild-type en <2 residuos en posiciones de contacto TCR (riesgo autoinmune).\n"
)


def build_markdown(rows: list[dict], man: dict) -> str:
    L = ["# WET-LAB SPEND DECISION MATRIX", "",
         f"> {DISCLAIMER}", "",
         f"Generado: {datetime.now().isoformat(timespec='seconds')}", ""]
    L.append("## Datasets activos")
    for d in man["datasets"]:
        L.append(f"- **{d['dataset_id']}** ({d['role']}, {d['platform']}): "
                 f"{d['comparison']} · genes={d['genes_parsed']} · "
                 f"CYP11B2 sanity={d['cyp11b2_sanity']} · active={d['active']}")
    L.append(f"\n**Triple-replicacion activa:** {man['triple_replication_active']} "
             "(consistencia confiable solo donde los 3 coinciden).\n")
    L.append("## Ruta teranostica / superficie (re-ranking del modelo APA)")
    L.append("| Candidato | Ruta | Estado | Replicacion | Superficie | Adrenal-normal | Off-target | Experimento mas barato | Criterio de MUERTE | Riesgo de gasto |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        L.append(f"| {r['candidate']} | {r['route']} | {r['status']} | "
                 f"{r['replication']} | {r['surface']} | {r['normal_adrenal_risk']} | "
                 f"{r['offtarget_risk']} | {r['cheapest_next_experiment']} | "
                 f"{r['kill_criterion']} | **{r['wasted_money_risk']}** |")
    L.append("")
    L.append(PEPTIDE_NOTE)
    L.append("## Veredicto de gasto (honesto)")
    low = [r["candidate"] for r in rows if r["wasted_money_risk"] == "LOW"]
    dead = [r["candidate"] for r in rows if r["status"] == "RED"]
    L.append(f"- **Vale el experimento MAS BARATO (IHC) primero:** {', '.join(low) or 'ninguno con riesgo LOW'}.")
    L.append(f"- **Muertos (no gastar):** {', '.join(dead)}.")
    L.append("- **Ningun candidato merece un piloto pagado caro todavia.** El paso "
             "barato (IHC en tejido APA vs adrenal normal) decide GO/STOP antes de "
             "cualquier ligando/PET/T-cell. lab_ready=False en todos.")
    return "\n".join(L)


def write_reports() -> dict:
    man = build_manifest()
    write_manifest()
    rows = build_rows()
    DOCS.mkdir(parents=True, exist_ok=True)
    md = build_markdown(rows, man)
    (DOCS / "WETLAB_SPEND_DECISION_MATRIX.md").write_text(md, encoding="utf-8")
    cols = list(rows[0].keys()) if rows else []
    with (DOCS / "WETLAB_SPEND_DECISION_MATRIX.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols) + "</tr>"
        for r in rows)
    (DOCS / "WETLAB_SPEND_DECISION_MATRIX.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Wet-lab spend matrix</title>"
        "<style>body{font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:16px}"
        "table{border-collapse:collapse}td,th{border:1px solid #1e3a5f;padding:5px;font-size:12px}"
        ".d{color:#facc15}</style>"
        f"<h2>Wet-lab Spend Decision Matrix</h2><p class=d>{html.escape(DISCLAIMER)}</p>"
        f"<table><tr>{''.join('<th>'+c+'</th>' for c in cols)}</tr>{body}</table>",
        encoding="utf-8")
    return {"manifest": str(MANIFEST), "rows": len(rows),
            "md": str(DOCS / "WETLAB_SPEND_DECISION_MATRIX.md")}


def main() -> int:
    out = write_reports()
    print(f"[derisk] manifest: {out['manifest']}")
    print(f"[derisk] matriz ({out['rows']} candidatos): {out['md']}")
    print("[derisk] NO lab-ready. Cheapest-first (IHC) antes de gastar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
