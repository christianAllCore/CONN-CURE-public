"""engine.py — Huella esteroidea para estratificar subtipo de APA (accesible, sin AVS/PET).

Ciencia de base (asociaciones PUBLICADAS, no inventadas; requieren validacion local):
- Los APA con mutacion **KCNJ5** tienden a ser mas grandes, "tipo zona fasciculata",
  y producen niveles ALTOS de esteroides hibridos **18-oxocortisol** y 18-hidroxicortisol;
  mas frecuentes en mujeres jovenes y en poblaciones de Asia Oriental.
- Los APA con **CACNA1D / ATP1A1 / ATP2B3** tienden a ser mas chicos, "tipo zona
  glomerulosa", con 18-oxocortisol mas BAJO; mas frecuentes en hombres mayores.
- El **18-oxocortisol** es el discriminador esteroideo mas util; se mide por LC-MS/MS
  (sangre/orina), MUCHO mas accesible que AVS o PET-metomidato.

Esto es una capa de DISPONIBILIDAD/HIPOTESIS: NO es un test diagnostico, hay solapamiento
entre subtipos, NO reemplaza el genotipado del tumor ni el AVS. Estado maximo: revision
por experto. lab_ready nunca True.
"""
from __future__ import annotations
import html
import json
from datetime import datetime
from pathlib import Path

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "diagnostic_stratification.json"

# Subtipo -> firma esteroidea accesible (asociaciones publicadas, con incertidumbre).
SUBTYPE_SIGNATURES = {
    "KCNJ5": {
        "es": dict(
            patron="Tumor mas grande, tipo zona fasciculata.",
            huella="18-oxocortisol y 18-hidroxicortisol ALTOS (hibridos).",
            demografia="Mas frecuente en mujeres jovenes; alta prevalencia en Asia Oriental.",
            discriminador="18-oxocortisol elevado = senal fuerte hacia KCNJ5."),
        "en": dict(
            patron="Larger tumor, zona-fasciculata-like.",
            huella="HIGH 18-oxocortisol and 18-hydroxycortisol (hybrids).",
            demografia="More frequent in younger women; high prevalence in East Asia.",
            discriminador="Elevated 18-oxocortisol = strong signal toward KCNJ5."),
        "hybrid_steroids": "high",
    },
    "CACNA1D_ATP1A1_ATP2B3": {
        "es": dict(
            patron="Tumor mas chico, tipo zona glomerulosa.",
            huella="18-oxocortisol BAJO; perfil mas 'glomerulosa'.",
            demografia="Mas frecuente en hombres mayores.",
            discriminador="18-oxocortisol bajo + tumor chico = hacia CACNA1D/ATP."),
        "en": dict(
            patron="Smaller tumor, zona-glomerulosa-like.",
            huella="LOW 18-oxocortisol; more 'glomerulosa' profile.",
            demografia="More frequent in older men.",
            discriminador="Low 18-oxocortisol + small tumor = toward CACNA1D/ATP."),
        "hybrid_steroids": "low",
    },
    "no_mutation_or_other": {
        "es": dict(
            patron="Sin driver identificado o variante rara.",
            huella="Perfil inespecifico; requiere mas estudio.",
            demografia="Variable.",
            discriminador="No concluyente por huella; considerar genotipado si hay tejido."),
        "en": dict(
            patron="No identified driver or rare variant.",
            huella="Nonspecific profile; needs more study.",
            demografia="Variable.",
            discriminador="Inconclusive by fingerprint; consider genotyping if tissue."),
        "hybrid_steroids": "unknown",
    },
}

# Accesibilidad relativa (lo que motiva esta rama para LATAM).
ACCESSIBILITY = {
    "es": [
        ("Panel de esteroides por LC-MS/MS (sangre/orina)", "ALTA — labs de referencia regionales",
         "barato, no invasivo, sin ciclotron"),
        ("AVS (muestreo de vena adrenal)", "BAJA en LATAM", "invasivo, requiere intervencionista experto"),
        ("PET con metomidato (CYP11B2)", "MUY BAJA", "requiere ciclotron; pocos centros en el mundo"),
    ],
    "en": [
        ("Steroid panel by LC-MS/MS (serum/urine)", "HIGH — regional reference labs",
         "cheap, non-invasive, no cyclotron"),
        ("AVS (adrenal vein sampling)", "LOW in LATAM", "invasive, needs expert interventionalist"),
        ("Metomidate PET (CYP11B2)", "VERY LOW", "needs cyclotron; few centers worldwide"),
    ],
}

DISCLAIMER = dict(
    es=("Capa de hipotesis/literatura. NO es un test diagnostico, NO reemplaza AVS ni "
        "genotipado, hay solapamiento entre subtipos. Requiere validacion clinica local. "
        "Estado maximo: revision por experto."),
    en=("Hypothesis/literature layer. NOT a diagnostic test, NOT a replacement for AVS or "
        "genotyping, subtypes overlap. Requires local clinical validation. Maximum status: "
        "expert review."))


def build_rows() -> list[dict]:
    lng = "en" if L("es", "en") == "en" else "es"
    rows = []
    for subtype, data in SUBTYPE_SIGNATURES.items():
        d = data[lng]
        rows.append({
            "subtype": subtype,
            "tumor_pattern": d["patron"],
            "steroid_fingerprint": d["huella"],
            "demographics": d["demografia"],
            "discriminator": d["discriminador"],
            "hybrid_steroids": data["hybrid_steroids"],
            "validation_needed": L(
                "Cohorte local APA con genotipo conocido + panel LC-MS/MS para calibrar el "
                "punto de corte de 18-oxocortisol. NO usar para decisiones clinicas aun.",
                "Local APA cohort with known genotype + LC-MS/MS panel to calibrate the "
                "18-oxocortisol cutoff. Do NOT use for clinical decisions yet."),
            "max_status": "expert-review",
            "lab_ready": False,
        })
    return rows


def build_summary() -> dict:
    lng = "en" if L("es", "en") == "en" else "es"
    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "goal": L("Estratificar subtipo de APA con una senal accesible (huella esteroidea) "
                  "donde no hay AVS ni PET. Util sobre todo para LATAM.",
                  "Stratify APA subtype with an accessible signal (steroid fingerprint) where "
                  "AVS and PET are unavailable. Useful especially for LATAM."),
        "key_analyte": "18-oxocortisol (LC-MS/MS)",
        "accessibility": [
            {"method": m, "access": a, "note": n} for (m, a, n) in ACCESSIBILITY[lng]],
        "subtypes": build_rows(),
    }


def build_markdown(summary: dict) -> str:
    out = [L("# ESTRATIFICACION ACCESIBLE: subtipo de APA por huella esteroidea",
             "# ACCESSIBLE STRATIFICATION: APA subtype by steroid fingerprint"), "",
           f"> {summary['disclaimer']}", "",
           f"{L('Generado', 'Generated')}: {summary['generated']}", "",
           f"**{L('Objetivo', 'Goal')}:** {summary['goal']}", "",
           f"**{L('Analito clave', 'Key analyte')}:** {summary['key_analyte']}", "",
           L("## Accesibilidad (por qué esta ruta importa en LATAM)",
             "## Accessibility (why this route matters in LATAM)")]
    out.append("| " + " | ".join([L("Metodo", "Method"), L("Acceso", "Access"),
                                   L("Nota", "Note")]) + " |")
    out.append("|---|---|---|")
    for a in summary["accessibility"]:
        out.append(f"| {a['method']} | {a['access']} | {a['note']} |")
    out.append("")
    out.append(L("## Subtipo -> huella esteroidea", "## Subtype -> steroid fingerprint"))
    out.append("| " + " | ".join([L("Subtipo", "Subtype"), L("Patron tumor", "Tumor pattern"),
                                   L("Huella esteroidea", "Steroid fingerprint"),
                                   L("Discriminador", "Discriminator")]) + " |")
    out.append("|---|---|---|---|")
    for r in summary["subtypes"]:
        out.append(f"| {r['subtype']} | {r['tumor_pattern']} | {r['steroid_fingerprint']} "
                   f"| {r['discriminator']} |")
    out.append("")
    out.append(L("## Cómo validarlo barato (honesto)", "## How to validate it cheaply (honest)"))
    out.append(L("- Cohorte local de APA con genotipo conocido (post-cirugia) + panel "
                 "LC-MS/MS de esteroides → calibrar el corte de 18-oxocortisol.",
                 "- Local APA cohort with known genotype (post-surgery) + LC-MS/MS steroid "
                 "panel → calibrate the 18-oxocortisol cutoff."))
    out.append(L("- NO reemplaza AVS ni genotipado; es un triage accesible. lab_ready=False.",
                 "- Does NOT replace AVS or genotyping; it is an accessible triage. lab_ready=False."))
    return "\n".join(out)


def write_reports() -> dict:
    summary = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "DIAGNOSTIC_STRATIFICATION.md").write_text(build_markdown(summary), encoding="utf-8")
    cols = list(summary["subtypes"][0].keys()) if summary["subtypes"] else []
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols) + "</tr>"
                   for r in summary["subtypes"])
    (REPORTS / "diagnostic_stratification.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Diagnostic stratification</title>"
        "<style>body{font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:16px}"
        "table{border-collapse:collapse}td,th{border:1px solid #1e3a5f;padding:5px;font-size:12px}"
        ".d{color:#facc15}</style>"
        f"<h2>APA subtype by steroid fingerprint</h2><p class=d>{html.escape(summary['disclaimer'])}</p>"
        f"<table><tr>{''.join('<th>'+c+'</th>' for c in cols)}</tr>{body}</table>",
        encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "subtypes": len(summary["subtypes"]),
            "md": str(DOCS / "DIAGNOSTIC_STRATIFICATION.md")}


def main() -> int:
    out = write_reports()
    print(f"[diagnostic] resumen: {out['summary']} ({out['subtypes']} subtipos)")
    print("[diagnostic] huella esteroidea (18-oxocortisol) - accesible LATAM. NO diagnostico, lab_ready=False.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
