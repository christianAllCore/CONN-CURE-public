"""Real-data adapter (PHASE 2): NVIDIA BioNeMo ESMFold structure prediction.

Chains two real sources: UniProt REST (real protein sequence, no auth) -> NVIDIA BioNeMo ESMFold
(real structure prediction; uses NVIDIA_BIONEMO_KEY from multiagente_conn/.env via key_loader).
Produces a real predicted structure (PDB) + mean pLDDT confidence for an APA-relevant target.

Endpoint confirmed: POST https://health.api.nvidia.com/v1/biology/nvidia/esmfold  body {"sequence": ...}.

HONESTY: a PREDICTED structure is not an experimental structure; pLDDT is model confidence, not
biology; ESMFold can be wrong, especially for low-complexity / disordered / multi-domain proteins.
truth_level = STRUCTURAL_PLAUSIBILITY_REAL_ESMFOLD. No binding/safety/efficacy/treatment claim. The key
is never printed and is redacted from provenance.
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request
from pathlib import Path
from typing import Any

try:
    from branches.molecular_concept_constructor.key_loader import has_key, load_keys
except ImportError:
    from key_loader import has_key, load_keys  # type: ignore

ESMFOLD_URL = "https://health.api.nvidia.com/v1/biology/nvidia/esmfold"
UNIPROT_FASTA = "https://rest.uniprot.org/uniprotkb/{acc}.fasta"
TRUTH_REAL = "STRUCTURAL_PLAUSIBILITY_REAL_ESMFOLD"
SRC_REAL = "nvidia_bionemo_esmfold_real"

# APA-relevant default target: KCNJ5 (the most common aldosterone-producing adenoma driver).
DEFAULT_UNIPROT = "P48544"  # KCNJ5 (human)


# --------------------------------------------------------------------------------------
# Pure logic (offline-testable)
# --------------------------------------------------------------------------------------
def mean_plddt(pdb_text: str) -> dict[str, Any]:
    """Mean per-residue pLDDT from CA atoms' B-factor column of an ESMFold PDB. Pure -> testable."""
    vals: list[float] = []
    for line in pdb_text.splitlines():
        if line.startswith("ATOM") and line[12:16].strip() == "CA":
            try:
                vals.append(float(line[60:66]))
            except ValueError:
                continue
    if not vals:
        return {"mean_plddt": None, "n_residues": 0, "confidence_band": "UNKNOWN"}
    m = sum(vals) / len(vals)
    band = ("very_high" if m >= 90 else "confident" if m >= 70 else "low" if m >= 50 else "very_low")
    return {"mean_plddt": round(m, 2), "n_residues": len(vals), "confidence_band": band}


# --------------------------------------------------------------------------------------
# IO layer (network)
# --------------------------------------------------------------------------------------
def fetch_uniprot_sequence(acc: str, timeout: int = 30) -> str:
    req = urllib.request.Request(UNIPROT_FASTA.format(acc=acc), headers={"User-Agent": "conn-cure-adapter"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        fasta = resp.read().decode("utf-8")
    return "".join(l.strip() for l in fasta.splitlines() if l and not l.startswith(">"))


def esmfold(sequence: str, timeout: int = 180) -> str:
    """POST a sequence to NVIDIA BioNeMo ESMFold; returns the first predicted PDB string."""
    key = os.environ.get("NVIDIA_BIONEMO_KEY", "")
    body = json.dumps({"sequence": sequence}).encode("utf-8")
    req = urllib.request.Request(ESMFOLD_URL, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pdbs = data.get("pdbs") or []
    return pdbs[0] if pdbs else ""


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------
def run(out_dir: str | os.PathLike[str], uniprot_acc: str = DEFAULT_UNIPROT,
        sequence: str | None = None, max_len: int = 1024, timeout: int = 180) -> dict[str, Any]:
    load_keys()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "nvidia_esmfold_manifest.json"

    if not has_key("NVIDIA_BIONEMO_KEY"):
        manifest = {"status": "REAL_INPUT_MISSING", "source": "NVIDIA BioNeMo ESMFold",
                    "blocker": "NVIDIA_BIONEMO_KEY missing in multiagente_conn/.env"}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    try:
        seq = sequence or fetch_uniprot_sequence(uniprot_acc, timeout=30)
        seq = seq[:max_len]
        pdb = esmfold(seq, timeout=timeout)
        if not pdb:
            raise RuntimeError("ESMFold returned no PDB")
    except Exception as exc:  # noqa: BLE001 - degrade honestly per PHASE 2
        manifest = {"status": "REAL_INPUT_MISSING", "source": "NVIDIA BioNeMo ESMFold",
                    "nvidia_key": "<set>", "blocker": f"{type(exc).__name__}: {str(exc)[:160]}"}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    pdb_path = out / f"esmfold_{(sequence and 'custom') or uniprot_acc}.pdb"
    pdb_path.write_text(pdb, encoding="utf-8")
    conf = mean_plddt(pdb)

    manifest = {
        "status": "STRUCTURE_PREDICTED",
        "source": "UniProt REST -> NVIDIA BioNeMo ESMFold",
        "nvidia_key": "<set>",
        "target": {"uniprot": (None if sequence else uniprot_acc), "length_folded": len(seq)},
        "truth_level": TRUTH_REAL,
        "inference_source": SRC_REAL,
        "confidence": conf,
        "provenance": (f"UniProt {('custom-seq' if sequence else uniprot_acc)} -> ESMFold {ESMFOLD_URL} "
                       f"(Bearer ***redacted***)"),
        "honesty": ("Predicted structure, NOT experimental; pLDDT is model confidence, not biology. "
                    "ESMFold is unreliable for disordered/low-complexity/multi-domain regions. "
                    "No binding/safety/efficacy/treatment claim."),
        "blockers": "prediction only; needs experimental structure / docking validation for any further claim",
        "outputs": {"pdb": str(pdb_path)},
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description="Real NVIDIA BioNeMo ESMFold structure prediction (PHASE 2).")
    ap.add_argument("--out", default=str(Path("research_workflows/reports/apa_discovery_factory/real_inputs")))
    ap.add_argument("--uniprot", default=DEFAULT_UNIPROT, help="UniProt accession to fold (default KCNJ5 P48544)")
    ap.add_argument("--sequence", default=None, help="explicit sequence (overrides --uniprot)")
    args = ap.parse_args()
    m = run(args.out, uniprot_acc=args.uniprot, sequence=args.sequence)
    print(json.dumps({k: m.get(k) for k in ("status", "target", "confidence", "truth_level", "blocker")
                      if k in m}, indent=2))


if __name__ == "__main__":
    main()
