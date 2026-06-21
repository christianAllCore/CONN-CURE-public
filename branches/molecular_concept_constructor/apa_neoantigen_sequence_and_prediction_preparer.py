"""apa_neoantigen_sequence_and_prediction_preparer.py — unblock the bridge's NEEDS_* honestly.

Prepares REAL UniProt sequence infrastructure, validates recurrent mutations against local FASTAs,
generates mutation-spanning peptide windows, and writes clean NetMHCpan/MHCflurry + BLAST job inputs —
WITHOUT inventing sequences, binding, or BLAST hits.

Reuses branches.neoantigen_catalog.engine (UNIPROT, RECURRENT_DRIVERS) and
apa_blood_signature_to_neoantigen_bridge.generate_mutation_spanning_peptides / _load_local_sequence /
_HLA_RE. Status vocabulary: MISSING_FASTA / NEEDS_SEQUENCE / SEQUENCE_MISMATCH /
MUTATION_POSITION_VALIDATED / INDEL_SUPPORT_LIMITED / NEEDS_HLA_TYPING / INVALID_HLA_FORMAT /
NEEDS_NETMHCPAN / NEEDS_BLAST / NEEDS_HUMAN_PROTEOME_DB. No therapy/vector/dose/human-use/cure.
Prediction != presentation; presentation != therapy. lab_ready=False, no GREEN.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as br
from branches.neoantigen_catalog import engine as neo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
SEQ_DIR = br.SEQ_DIR  # branches/neoantigen_catalog/sequences/
REPORTS = ROOT / "research_workflows" / "reports" / "apa_neoantigen_sequence_preparer"
EXEC_MD = DOCS / "APA_SEQUENCE_AND_PREDICTION_PREPARER_EXECUTIVE.md"

GUARD = {"invents_sequence": False, "invents_binding": False, "invents_blast": False,
         "proposes_therapy": False, "proposes_vector": False, "proposes_dose": False,
         "proposes_human_use": False, "declares_cure": False, "allows_green_status": False,
         "lab_ready_allowed": False}

PRIORITY_GENES = ["KCNJ5", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1", "CACNA1H"]
PROTEIN_NAMES = {
    "KCNJ5": "G protein-activated inward rectifier potassium channel 4 (GIRK4)",
    "CACNA1D": "Voltage-dependent L-type calcium channel subunit alpha-1D (Cav1.3)",
    "ATP1A1": "Sodium/potassium-transporting ATPase subunit alpha-1",
    "ATP2B3": "Plasma membrane calcium-transporting ATPase 3 (PMCA3)",
    "CTNNB1": "Catenin beta-1",
    "CACNA1H": "Voltage-dependent T-type calcium channel subunit alpha-1H (Cav3.2)",
}
_MISSENSE = re.compile(r"^([A-Z])(\d+)([A-Z])$")


# ----------------------------------------------------------------------- Module 1 — sequence manager
def build_manifest() -> list[dict[str, Any]]:
    rows = []
    for gene in PRIORITY_GENES:
        uid = neo.UNIPROT.get(gene, "?")
        seq = br._load_local_sequence(gene)
        rows.append({
            "gene": gene, "uniprot_id": uid, "expected_protein_name": PROTEIN_NAMES.get(gene, "?"),
            "fasta_filename": f"{uid}.fasta",
            "status": "FASTA_PRESENT" if seq else "MISSING_FASTA",
            "sequence_length": len(seq) if seq else 0,
            "notes": "loaded from local FASTA" if seq else "place real UniProt FASTA in sequences/ (see README)",
        })
    return rows


# ----------------------------------------------------------------------- Module 2 — mutation validator
def validate_mutation_against_sequence(gene: str, mutation: str, sequence: str | None) -> dict[str, Any]:
    mut = (mutation or "").strip()
    m = _MISSENSE.match(mut)
    if not m:
        return {"gene": gene, "mutation": mut, "status": "INDEL_SUPPORT_LIMITED", "wt_expected": "",
                "wt_found": "", "position": None, "alt": "", "message": "non-missense/indel not implemented"}
    wt, pos1, alt = m.group(1), int(m.group(2)), m.group(3)
    if not sequence:
        return {"gene": gene, "mutation": mut, "status": "NEEDS_SEQUENCE", "wt_expected": wt,
                "wt_found": "", "position": pos1, "alt": alt, "message": "no sequence available"}
    i = pos1 - 1
    if i < 0 or i >= len(sequence):
        return {"gene": gene, "mutation": mut, "status": "SEQUENCE_MISMATCH", "wt_expected": wt,
                "wt_found": "", "position": pos1, "alt": alt, "message": "position out of range"}
    found = sequence[i]
    if found != wt:
        return {"gene": gene, "mutation": mut, "status": "SEQUENCE_MISMATCH", "wt_expected": wt,
                "wt_found": found, "position": pos1, "alt": alt,
                "message": f"expected {wt} at {pos1}, found {found} (isoform mismatch?)"}
    return {"gene": gene, "mutation": mut, "status": "MUTATION_POSITION_VALIDATED", "wt_expected": wt,
            "wt_found": found, "position": pos1, "alt": alt, "message": "wild-type residue confirmed"}


# ----------------------------------------------------------------- Module 3 — peptide window generator
def generate_windows(gene: str, mutation: str, sequence: str | None = None) -> list[dict[str, Any]]:
    """Wrap the bridge generator; flatten to peptide rows with sequence_status."""
    pep = br.generate_mutation_spanning_peptides(gene, mutation, protein_sequence=sequence)
    status = pep["status"]
    rows = []
    for p in pep.get("peptides", []):
        rows.append({"gene": gene, "mutation": mutation, "peptide": p["peptide"], "length": p["length"],
                     "mutation_position_in_peptide": p["mutation_position_in_peptide"],
                     "sequence_status": status})
    if not rows:  # record the blocking status as a single row (no fabricated peptide)
        rows.append({"gene": gene, "mutation": mutation, "peptide": "", "length": "",
                     "mutation_position_in_peptide": "", "sequence_status": status})
    return rows


# ----------------------------------------------------------------- Module 4 — NetMHCpan input preparer
def prepare_netmhcpan_jobs(peptides: list[str], hla_alleles: list[str] | None) -> dict[str, Any]:
    peptides = [p for p in dict.fromkeys(peptides) if p]
    alleles = [a for a in (hla_alleles or []) if str(a).strip()]
    if not alleles:
        return {"status": "NEEDS_HLA_TYPING", "jobs": [], "alleles": [], "invalid": [], "peptides": peptides}
    norm = [str(a).replace("HLA-", "").strip() for a in alleles]
    good = [a for a in norm if br._HLA_RE.match(a)]
    invalid = [a for a in norm if a not in good]
    if not good:
        return {"status": "INVALID_HLA_FORMAT", "jobs": [], "alleles": [], "invalid": invalid,
                "peptides": peptides}
    jobs = [{"peptide": p, "length": len(p), "allele": a, "binding_status": "NEEDS_NETMHCPAN",
             "binding_score": "NA"} for p in peptides for a in good]
    return {"status": "PREPARED_NEEDS_NETMHCPAN", "jobs": jobs, "alleles": good, "invalid": invalid,
            "peptides": peptides}


# ----------------------------------------------------------------- Module 5 — BLAST safety input preparer
def prepare_blast_jobs(peptides: list[str], proteome_db: str | None = None) -> dict[str, Any]:
    peptides = [p for p in dict.fromkeys(peptides) if p]
    db_present = bool(proteome_db and Path(proteome_db).exists())
    fasta = "\n".join(f">pep_{i}_{p}\n{p}" for i, p in enumerate(peptides))
    jobs = [{"peptide": p, "blast_status": "NEEDS_BLAST"} for p in peptides]
    return {"db_status": "DB_PRESENT" if db_present else "NEEDS_HUMAN_PROTEOME_DB",
            "blast_status": "NEEDS_BLAST", "fasta": fasta, "jobs": jobs, "peptides": peptides}


# ----------------------------------------------------------------------- Module 6 — orchestrate + reports
def run(hla_alleles: list[str] | None = None, proteome_db: str | None = None) -> dict[str, Any]:
    manifest = build_manifest()
    seq_by_gene = {g["gene"]: br._load_local_sequence(g["gene"]) for g in manifest}
    validations, peptide_rows, peptides_all = [], [], []
    for gene, muts in neo.RECURRENT_DRIVERS.items():
        seq = seq_by_gene.get(gene)
        for mut, _kind in muts:
            validations.append(validate_mutation_against_sequence(gene, mut, seq))
            rows = generate_windows(gene, mut, seq)
            peptide_rows.extend(rows)
            peptides_all.extend(r["peptide"] for r in rows if r["peptide"])
    peptides_all = list(dict.fromkeys(peptides_all))
    netmhc = prepare_netmhcpan_jobs(peptides_all, hla_alleles)
    blast = prepare_blast_jobs(peptides_all, proteome_db)
    return {"manifest": manifest, "validations": validations, "peptide_rows": peptide_rows,
            "peptides_all": peptides_all, "netmhcpan": netmhc, "blast": blast,
            "missing_fasta": [m["gene"] for m in manifest if m["status"] == "MISSING_FASTA"],
            "validated": [v for v in validations if v["status"] == "MUTATION_POSITION_VALIDATED"]}


def _csv(path: Path, header: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _txt(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_reports(out: dict[str, Any] | None = None, out_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    r = out or run()
    _csv(out_dir / "sequence_manifest_status.csv",
         ["gene", "uniprot_id", "expected_protein_name", "fasta_filename", "status", "sequence_length", "notes"],
         r["manifest"])
    _csv(out_dir / "mutation_validation_status.csv",
         ["gene", "mutation", "status", "wt_expected", "wt_found", "position", "alt", "message"],
         r["validations"])
    _csv(out_dir / "mutation_spanning_peptides.csv",
         ["gene", "mutation", "peptide", "length", "mutation_position_in_peptide", "sequence_status"],
         r["peptide_rows"])
    _txt(out_dir / "netmhcpan_input_peptides.txt", "\n".join(r["netmhcpan"]["peptides"]))
    _txt(out_dir / "netmhcpan_input_hla_alleles.txt", "\n".join(r["netmhcpan"]["alleles"]))
    _txt(out_dir / "netmhcpan_jobs.json", json.dumps(
        {"status": r["netmhcpan"]["status"], "jobs": r["netmhcpan"]["jobs"],
         "alleles": r["netmhcpan"]["alleles"], "invalid_hla": r["netmhcpan"]["invalid"],
         "note": "binding NEVER fabricated; run NetMHCpan/MHCflurry externally then ingest with provenance"},
        indent=2, ensure_ascii=False))
    _txt(out_dir / "blastp_query_peptides.fasta", r["blast"]["fasta"])
    _txt(out_dir / "blast_jobs.json", json.dumps(
        {"db_status": r["blast"]["db_status"], "blast_status": r["blast"]["blast_status"],
         "jobs": r["blast"]["jobs"], "note": "BLAST NEVER fabricated; needs local human proteome DB"},
        indent=2, ensure_ascii=False))
    n_pep = len(r["peptides_all"])
    n_val = len(r["validated"])
    execm = (
        f"# APA neoantigen sequence & prediction preparer — executive\n\n"
        f"> Desbloquea NEEDS_* del bridge de forma reproducible: secuencias reales, validacion de "
        f"mutaciones, ventanas peptidicas e inputs NetMHCpan/BLAST. NO valida neoantigenos. Prediccion "
        f"!= presentacion; presentacion != terapia. Sin terapia/vector/dosis/uso humano/cura.\n\n"
        f"Generado: {datetime.now().isoformat(timespec='seconds')}\n\n"
        f"- **Secuencias que faltan (MISSING_FASTA):** {r['missing_fasta'] or 'ninguna'}\n"
        f"- **Mutaciones validadas contra FASTA (MUTATION_POSITION_VALIDATED):** {n_val} "
        f"({[v['gene'] + ' ' + v['mutation'] for v in r['validated']] or 'ninguna sin FASTA'})\n"
        f"- **Peptidos generados (8-11mer + known-project):** {n_pep}\n"
        f"- **NetMHCpan:** estado={r['netmhcpan']['status']} (binding queda NEEDS_NETMHCPAN; nunca inventado)\n"
        f"- **BLAST:** db={r['blast']['db_status']}, estado={r['blast']['blast_status']} (nunca inventado)\n\n"
        f"**Que NO se puede concluir:** nada aqui demuestra presentacion ni reconocimiento; sin FASTA real "
        f"la mayoria de mutaciones quedan NEEDS_SEQUENCE; sin NetMHCpan no hay binding; sin DB de proteoma "
        f"humano no hay BLAST. Coloca los FASTA (ver sequences/README.md) y vuelve a correr.\n\n"
        f"**Veredicto:** este modulo solo desbloquea la generacion reproducible de peptidos reales y prepara "
        f"jobs HLA/BLAST. Prediccion != presentacion; presentacion != terapia.\n")
    _txt(out_dir / "APA_SEQUENCE_AND_PREDICTION_PREPARER_EXECUTIVE.md", execm)
    _txt(EXEC_MD, execm)
    return {"reports_dir": str(out_dir), "peptides": n_pep, "validated": n_val,
            "missing_fasta": r["missing_fasta"], "netmhcpan_status": r["netmhcpan"]["status"],
            "blast_db_status": r["blast"]["db_status"]}


# --------------------------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="APA neoantigen sequence & prediction preparer")
    ap.add_argument("--out", default=str(REPORTS))
    ap.add_argument("--hla", help="comma-separated HLA alleles, e.g. A*02:01,B*07:02")
    ap.add_argument("--proteome-db", help="path to local human proteome BLAST DB (optional)")
    args = ap.parse_args(argv)
    hla = [a.strip() for a in args.hla.split(",")] if args.hla else None
    out = run(hla_alleles=hla, proteome_db=args.proteome_db)
    res = write_reports(out, Path(args.out))
    print(f"[seq-preparer] peptides={res['peptides']} validated={res['validated']} "
          f"missing_fasta={res['missing_fasta']} netmhcpan={res['netmhcpan_status']} "
          f"blast_db={res['blast_db_status']} reports={res['reports_dir']}")
    print("[seq-preparer] honest: no FASTA -> MISSING_FASTA/NEEDS_SEQUENCE; binding=NEEDS_NETMHCPAN; "
          "blast=NEEDS_BLAST; prediction!=presentation; no therapy/vector/dose/human-use/cure; no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
