"""scaffold_neighborhood.py — Honest scaffold/fragment characterization of KNOWN leads.

Answers "what chemical neighborhood do our known leads live in?" WITHOUT inventing
molecules and WITHOUT emitting buildable structures:

- RDKit Bemis-Murcko + BRICS describe each KNOWN/approved lead's scaffold (ring counts,
  fragment counts, a non-reversible scaffold HASH, a curated family label). No SMILES of
  the scaffold/fragments is emitted (the hash is an identifier, not a structure).
- Neighbors are KNOWN/approved compounds in the same family (curated public facts +
  optional live ChEMBL similarity), never generated NCEs.

This is the honest version of "explore chemical space": characterize and point to known
approved drugs for repurposing review. No de-novo generation, no fabricated affinity,
no GREEN, lab_ready=False.
"""
from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L
from branches.molecular_concept_constructor.chemical_space_explorer import _INPUT_SMILES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "scaffold_neighborhood.json"
HTML_PATH = REPORTS / "scaffold_neighborhood.html"

GUARD = {
    "emits_smiles": False, "emits_scaffold_structure": False, "invents_molecules": False,
    "fabricates_affinity": False, "allows_green_status": False, "lab_ready_allowed": False,
}

DISCLAIMER = dict(
    es=("Caracterizacion de scaffolds (RDKit) de leads CONOCIDOS y sus vecinos APROBADOS. "
        "No genera moleculas nuevas, no emite estructuras/SMILES, no inventa afinidad. "
        "Apunta a farmacos conocidos para revision de repurposing. lab_ready=False."),
    en=("Scaffold characterization (RDKit) of KNOWN leads and their APPROVED neighbors. "
        "Generates no new molecules, emits no structures/SMILES, fabricates no affinity. "
        "Points to known drugs for repurposing review. lab_ready=False."),
)

# Curated scaffold families + KNOWN/approved neighbors (public facts), per lead.
LEADS: list[dict[str, Any]] = [
    {
        "lead": "cinnarizine", "route": "21", "disease_axis": "CACNA1D",
        "family_es": "Difenilmetil-piperazina (clase cinarizina/flunarizina)",
        "family_en": "Diphenylmethyl-piperazine (cinnarizine/flunarizine class)",
        "known_neighbors": [
            {"name": "flunarizine", "note_es": "analogo cercano, calcioantagonista generico",
             "note_en": "close analog, generic calcium blocker", "status": "approved_generic"},
        ],
    },
    {
        "lead": "metformin", "route": "19", "disease_axis": "mTOR_AMPK",
        "family_es": "Biguanida", "family_en": "Biguanide",
        "known_neighbors": [
            {"name": "phenformin", "note_es": "biguanida retirada (acidosis lactica) - precaucion",
             "note_en": "withdrawn biguanide (lactic acidosis) - caution", "status": "withdrawn"},
            {"name": "buformin", "note_es": "biguanida, uso restringido",
             "note_en": "biguanide, restricted use", "status": "restricted"},
        ],
    },
    {
        "lead": "niclosamide", "route": "22", "disease_axis": "CTNNB1_WNT",
        "family_es": "Salicilanilida", "family_en": "Salicylanilide",
        "known_neighbors": [
            {"name": "oxyclozanide", "note_es": "salicilanilida veterinaria, estudiada en repurposing Wnt",
             "note_en": "veterinary salicylanilide, studied in Wnt repurposing", "status": "approved_vet"},
        ],
    },
]


def _scaffold_descriptors(smiles: str | None) -> dict[str, Any]:
    if not smiles:
        return {"status": "DATA_GAP_NO_PUBLIC_STRUCTURE"}
    try:
        from rdkit import Chem
        from rdkit.Chem import BRICS, rdMolDescriptors
        from rdkit.Chem.Scaffolds import MurckoScaffold
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return {"status": "PARSE_FAILED"}
        core = MurckoScaffold.GetScaffoldForMol(mol)
        generic = MurckoScaffold.MakeScaffoldGeneric(core)
        # Non-reversible identifier of the scaffold (NOT a structure/SMILES).
        scaffold_hash = hashlib.sha1(Chem.MolToSmiles(generic).encode("utf-8")).hexdigest()[:12]
        try:
            n_brics = len(set(BRICS.BRICSDecompose(mol)))
        except Exception:
            n_brics = None
        return {
            "status": "COMPUTED",
            "scaffold_hash": scaffold_hash,
            "scaffold_rings": rdMolDescriptors.CalcNumRings(core),
            "scaffold_aromatic_rings": rdMolDescriptors.CalcNumAromaticRings(core),
            "scaffold_heavy_atoms": core.GetNumHeavyAtoms(),
            "brics_fragment_count": n_brics,
        }
    except Exception as exc:  # pragma: no cover - defensive
        return {"status": "RDKIT_ERROR", "detail": str(exc)[:120]}


def _chembl_neighbors_online(smiles: str | None, threshold: int = 70) -> dict[str, Any]:
    """Opt-in live ChEMBL similarity -> KNOWN compound names/IDs (no structures stored)."""
    if not smiles:
        return {"status": "NO_STRUCTURE"}
    try:
        import urllib.parse
        import urllib.request
        url = (f"https://www.ebi.ac.uk/chembl/api/data/similarity/"
               f"{urllib.parse.quote(smiles)}/{threshold}.json?limit=5")
        req = urllib.request.Request(url, headers={"User-Agent": "CONN-CURE/scaffold (open-science)"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        hits = []
        for m in data.get("molecules", [])[:5]:
            hits.append({"chembl_id": m.get("molecule_chembl_id"),
                         "name": m.get("pref_name"),
                         "similarity": m.get("similarity")})
        return {"status": "QUERIED", "hits": hits}
    except Exception:
        return {"status": "QUERY_FAILED_OR_OFFLINE"}


def build_catalog(online: bool = False) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in LEADS:
        smi = _INPUT_SMILES.get(item["lead"])
        desc = _scaffold_descriptors(smi)
        neighbors = [
            {"name": n["name"], "note": L(n["note_es"], n["note_en"]), "status": n["status"]}
            for n in item["known_neighbors"]
        ]
        chembl = _chembl_neighbors_online(smi) if online else {"status": "OFFLINE_OPT_IN"}
        rows.append({
            "lead": item["lead"],
            "route": item["route"],
            "disease_axis": item["disease_axis"],
            "scaffold_family": L(item["family_es"], item["family_en"]),
            "scaffold_descriptors": desc,
            "known_neighbors": neighbors,
            "chembl_similarity": chembl,
            "candidate_type": "scaffold_characterization",
            "status": "AMBER_LOW",  # informational; never GREEN, never a candidate by itself
            "lab_ready": False, "constructible_now": False,
            "clinical_recommendation": False, "requires_expert_review": True,
            "note": L("Apunta a farmacos CONOCIDOS del vecindario; no es un candidato nuevo.",
                      "Points to KNOWN drugs in the neighborhood; not a new candidate."),
        })
    return rows


def build_summary(online: bool = False) -> dict[str, Any]:
    catalog = build_catalog(online=online)
    return {
        "module": "scaffold_neighborhood",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD),
        "leads": catalog,
        "counts": {
            "leads": len(catalog),
            "scaffolds_computed": sum(1 for r in catalog
                                      if r["scaffold_descriptors"].get("status") == "COMPUTED"),
            "known_neighbors": sum(len(r["known_neighbors"]) for r in catalog),
            "green": 0,
        },
        "online": bool(online), "green_allowed": False, "lab_ready_allowed": False,
        "next_action": L(
            "Revisar con experto los vecinos APROBADOS (p.ej. flunarizina junto a cinarizina) "
            "como opciones de repurposing; el vecindario NO es un descubrimiento nuevo.",
            "Review APPROVED neighbors with an expert (e.g. flunarizine alongside cinnarizine) "
            "as repurposing options; the neighborhood is NOT a new discovery."),
    }


def build_html(summary: dict[str, Any]) -> str:
    sec = []
    for r in summary["leads"]:
        d = r["scaffold_descriptors"]
        d_txt = ", ".join(f"{k}={v}" for k, v in d.items()) if isinstance(d, dict) else str(d)
        nb = "".join(
            f"<li>{html.escape(n['name'])} ({html.escape(n['status'])}) — {html.escape(n['note'])}</li>"
            for n in r["known_neighbors"]) or "<li>—</li>"
        sec.append(
            "<section>"
            f"<h2>{html.escape(r['lead'])} — {html.escape(r['scaffold_family'])}</h2>"
            f"<p><b>Route:</b> {html.escape(r['route'])} · <b>Axis:</b> {html.escape(r['disease_axis'])} · "
            f"<b>Status:</b> {html.escape(r['status'])}</p>"
            f"<p><b>Scaffold (RDKit, no structure emitted):</b> {html.escape(d_txt)}</p>"
            f"<p><b>Known approved neighbors:</b></p><ul>{nb}</ul>"
            f"<p><b>ChEMBL similarity:</b> {html.escape(json.dumps(r['chembl_similarity']))}</p>"
            "</section>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Scaffold Neighborhood</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:16px}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "section{border:1px solid #1e3a5f;background:#0b1220;margin:10px 0;padding:12px;border-radius:6px}</style>"
        "</head><body><h1>Scaffold Neighborhood (known leads, no de-novo)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>" + "".join(sec) + "</body></html>")


def write_reports(online: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    (DOCS / "SCAFFOLD_NEIGHBORHOOD.md").write_text(
        L("# Vecindario de scaffolds\n\n", "# Scaffold neighborhood\n\n") +
        f"> {summary['disclaimer']}\n\n" +
        "\n".join(f"- {r['lead']}: {r['scaffold_family']} | neighbors: "
                  f"{', '.join(n['name'] for n in r['known_neighbors'])}" for r in summary["leads"]),
        encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "leads": len(summary["leads"]), "counts": summary["counts"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    print(f"[scaffold] summary: {out['summary']} | leads: {out['leads']} | counts: {out['counts']}")
    print("[scaffold] honest: known-lead scaffolds + approved neighbors; no de-novo, no SMILES, no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
