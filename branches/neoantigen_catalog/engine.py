"""engine.py — Catalogo de neoantigenos de las mutaciones driver de APA.

Honestidad dura: NO se hardcodean secuencias peptidicas inventadas. El catalogo lista
las mutaciones recurrentes DOCUMENTADAS (verificar contra ClinVar/COSMIC) y un generador
(`mutant_windows`) produce las ventanas peptidicas SOLO a partir de una secuencia de
proteina REAL (de UniProt o provista). Cada neoantigeno queda PREDICHO -> AMBER hasta
MS de presentacion (mismo gate que peptide_hla). lab_ready nunca True.
"""
from __future__ import annotations
import html
import json
import re
from datetime import datetime
from pathlib import Path

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "neoantigen_catalog.json"

# UniProt IDs por gen (para que el generador baje la secuencia REAL, opt-in).
UNIPROT = {"KCNJ5": "P48544", "CACNA1D": "Q01668", "ATP1A1": "P05023",
           "ATP2B3": "Q16720", "CACNA1H": "O95180", "CTNNB1": "P35222"}

# Mutaciones recurrentes reportadas en APA (literatura). VERIFICAR ClinVar/COSMIC.
# Tipo: missense (puntual) o indel (in-frame). Los indel cambian la logica de ventana.
RECURRENT_DRIVERS = {
    "KCNJ5":   [("G151R", "missense"), ("L168R", "missense"), ("T158A", "missense"),
                ("E145Q", "missense"), ("G151E", "missense")],
    "CACNA1D": [("G403R", "missense"), ("I750M", "missense"), ("V259D", "missense"),
                ("F747L", "missense"), ("S410L", "missense"), ("P1336R", "missense")],
    "ATP1A1":  [("L104R", "missense"), ("V332G", "missense"), ("G99R", "missense")],
    "ATP2B3":  [("L425_V426del", "indel"), ("V426_V427del", "indel")],
    "CACNA1H": [("M1549V", "missense"), ("S196L", "missense")],
    "CTNNB1":  [("S45P", "missense"), ("S45F", "missense"), ("G34R", "missense")],
}

# Neoantigenos que el proyecto YA tiene (peptide_hla) -> no hay que re-generarlos.
ALREADY_IN_PROJECT = {
    ("CACNA1D", "I750M"): "FLAMAVDNL",
    ("CACNA1D", "S410L"): "GVLSGEFLK",
    ("KCNJ5", "L168R"): "CPEGIILRL",
    ("ATP1A1", "L104R"): "RWIGAILCF",
}

DISCLAIMER = dict(
    es=("Catalogo de hipotesis. Mutaciones recurrentes de literatura (verificar "
        "ClinVar/COSMIC). Las secuencias peptidicas se generan de UniProt REAL, no se "
        "inventan. Cada neoantigeno: PREDICHO -> AMBER hasta MS de presentacion. NO "
        "valida, NO lab_ready. Estado maximo: revision por experto."),
    en=("Hypothesis catalog. Recurrent mutations from literature (verify ClinVar/COSMIC). "
        "Peptide sequences are generated from REAL UniProt, not invented. Each neoantigen: "
        "PREDICTED -> AMBER until presentation MS. NOT validate, NOT lab_ready. Maximum "
        "status: expert review."))

_MISSENSE = re.compile(r"^([A-Z])(\d+)([A-Z])$")


def mutant_windows(sequence: str, mutation: str, lengths=(8, 9, 10, 11)) -> dict:
    """Genera las ventanas peptidicas que CONTIENEN la posicion mutada, a partir de una
    secuencia de proteina REAL. Solo missense. Devuelve windows o un motivo de fallo.
    NO inventa: si la secuencia no coincide con el aminoacido wild-type, lo reporta."""
    m = _MISSENSE.match(mutation)
    if not m:
        return {"ok": False, "reason": "no_missense", "windows": []}
    wt, pos1, mut = m.group(1), int(m.group(2)), m.group(3)
    i = pos1 - 1  # 0-based
    if not sequence or i < 0 or i >= len(sequence):
        return {"ok": False, "reason": "position_out_of_range", "windows": []}
    if sequence[i] != wt:
        return {"ok": False, "reason": f"wt_mismatch (esperaba {wt}, hay {sequence[i]}; isoforma?)",
                "windows": []}
    mutated = sequence[:i] + mut + sequence[i + 1:]
    windows = set()
    for ln in lengths:
        for start in range(max(0, i - ln + 1), min(len(mutated) - ln, i) + 1):
            w = mutated[start:start + ln]
            if len(w) == ln:
                windows.add(w)
    return {"ok": True, "reason": "generated_from_real_sequence",
            "windows": sorted(windows), "count": len(windows)}


def build_catalog() -> list[dict]:
    rows = []
    for gene, muts in RECURRENT_DRIVERS.items():
        for mut, kind in muts:
            known = ALREADY_IN_PROJECT.get((gene, mut))
            rows.append({
                "gene": gene,
                "uniprot": UNIPROT.get(gene, "?"),
                "mutation": mut,
                "type": kind,
                "already_in_project_peptide": known or "",
                "status": ("covered_in_peptide_hla" if known else
                           ("needs_window_generation" if kind == "missense"
                            else "indel_needs_special_handling")),
                "presentation": "PREDICTED_ONLY -> AMBER (MS pending)",
                "next_step": L(
                    "Bajar secuencia UniProt -> generar ventanas (mutant_windows) -> "
                    "prediccion HLA (NetMHCpan/MHCflurry) -> MS de presentacion.",
                    "Fetch UniProt sequence -> generate windows (mutant_windows) -> HLA "
                    "prediction (NetMHCpan/MHCflurry) -> presentation MS."),
                "lab_ready": False,
            })
    return rows


def build_summary() -> dict:
    rows = build_catalog()
    covered = [r for r in rows if r["status"] == "covered_in_peptide_hla"]
    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "genes": sorted(RECURRENT_DRIVERS.keys()),
        "total_mutations": len(rows),
        "covered_in_project": len(covered),
        "needs_generation": len(rows) - len(covered),
        "catalog": rows,
        "note": L("Las mutaciones cubren la mayoria de los APA con driver identificado; "
                  "KCNJ5 (G151R/L168R) es el subtipo mas frecuente. Un panel chico de "
                  "hotspots cubre un gran porcentaje, NO hace falta 'todas' las mutaciones.",
                  "These mutations cover most APA with identified driver; KCNJ5 (G151R/L168R) "
                  "is the most frequent subtype. A small hotspot panel covers a large share; "
                  "you do NOT need 'all' mutations."),
    }


def build_markdown(summary: dict) -> str:
    out = [L("# CATALOGO DE NEOANTIGENOS (mutaciones driver de APA)",
             "# NEOANTIGEN CATALOG (APA driver mutations)"), "",
           f"> {summary['disclaimer']}", "",
           f"{L('Generado', 'Generated')}: {summary['generated']}", "",
           f"**{L('Genes', 'Genes')}:** {', '.join(summary['genes'])}", "",
           f"**{L('Mutaciones', 'Mutations')}:** {summary['total_mutations']} · "
           f"{L('ya en el proyecto', 'already in project')}: {summary['covered_in_project']} · "
           f"{L('faltan generar', 'need generation')}: {summary['needs_generation']}", "",
           f"_{summary['note']}_", "",
           L("| Gen | UniProt | Mutacion | Tipo | Peptido en proyecto | Estado |",
             "| Gene | UniProt | Mutation | Type | Project peptide | Status |"),
           "|---|---|---|---|---|---|"]
    for r in summary["catalog"]:
        out.append(f"| {r['gene']} | {r['uniprot']} | {r['mutation']} | {r['type']} | "
                   f"{r['already_in_project_peptide'] or '—'} | {r['status']} |")
    out.append("")
    out.append(L("**Siguiente paso (honesto):** generar ventanas desde UniProt REAL → "
                 "prediccion HLA → MS. Ningun neoantigeno pasa de AMBER sin MS.",
                 "**Next step (honest):** generate windows from REAL UniProt → HLA "
                 "prediction → MS. No neoantigen leaves AMBER without MS."))
    return "\n".join(out)


def write_reports() -> dict:
    summary = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "NEOANTIGEN_CATALOG.md").write_text(build_markdown(summary), encoding="utf-8")
    cols = list(summary["catalog"][0].keys()) if summary["catalog"] else []
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols) + "</tr>"
                   for r in summary["catalog"])
    (REPORTS / "neoantigen_catalog.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Neoantigen catalog</title>"
        "<style>body{font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:16px}"
        "table{border-collapse:collapse}td,th{border:1px solid #1e3a5f;padding:5px;font-size:12px}"
        ".d{color:#facc15}</style>"
        f"<h2>APA neoantigen catalog</h2><p class=d>{html.escape(summary['disclaimer'])}</p>"
        f"<table><tr>{''.join('<th>'+c+'</th>' for c in cols)}</tr>{body}</table>",
        encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "mutations": summary["total_mutations"],
            "needs_generation": summary["needs_generation"]}


def main() -> int:
    out = write_reports()
    print(f"[neoantigen] catalogo: {out['summary']} ({out['mutations']} mutaciones, "
          f"{out['needs_generation']} por generar)")
    print("[neoantigen] secuencias desde UniProt REAL. AMBER hasta MS. lab_ready=False.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
