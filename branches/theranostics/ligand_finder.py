"""Búsqueda/asociación de ligandos para cada blanco.

Lee una tabla de ligandos (CSV local/sintético; en real provendría de
BindingDB/ChEMBL/PDB/Guide-to-Pharmacology o de un diseño computacional) y
la asocia a los blancos por `target_id`. Clasifica modalidad y factibilidad
de radio-marcaje accesible en LATAM (Tc-99m / F-18 por encima de Ga-68).

NO genera dosis, síntesis ni protocolos accionables: solo metadata para
priorización in silico.
"""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Any

# Isótopos por accesibilidad regional (LATAM): Tc-99m y F-18 son los más
# disponibles/baratos; Ga-68 es más limitado.
RADIOISOTOPE_ACCESS = {
    "tc99m": "high", "tc-99m": "high",
    "f18": "high", "f-18": "high",
    "ga68": "medium", "ga-68": "medium",
    "lu177": "low", "lu-177": "low",
    "none": "none", "": "none",
}

LIGAND_MODALITIES = {"small_molecule", "peptide", "nanobody", "antibody"}

# Calidad de evidencia del ligando (de mayor a menor). Solo clinical_tracer y
# measured_binding deben empujar fuerte; conceptual/scaffold no.
LIGAND_EVIDENCE_CLASSES = {
    "clinical_tracer", "measured_binding", "literature_ligand",
    "scaffold_only", "conceptual",
}
STRONG_LIGAND_EVIDENCE = {"clinical_tracer", "measured_binding"}

# Clase funcional: un AGONISTA activa la via (peligroso en receptores de
# senalizacion como MC2R/ACTH-R: estimula esteroidogenesis/cAMP) -> bloquea terapia.
LIGAND_FUNCTIONAL_CLASSES = {
    "agonist", "antagonist", "inhibitor", "neutral_tracer", "unknown",
}


def radioisotope_access(label: str) -> str:
    return RADIOISOTOPE_ACCESS.get(str(label or "").strip().lower(), "unknown")


def load_ligands(path: str | Path) -> dict[str, list[dict[str, Any]]]:
    """Devuelve {target_id: [ligando, ...]} con campos normalizados."""
    by_target: dict[str, list[dict[str, Any]]] = {}
    p = Path(path)
    with p.open("r", encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            row = {k: (v or "").strip() for k, v in raw.items()}
            tid = row.get("target_id", "")
            modality = str(row.get("modality", "")).strip().lower()
            row["modality"] = modality if modality in LIGAND_MODALITIES else "unknown"
            row["radio_access"] = radioisotope_access(row.get("radio_label_feasible"))
            ev = str(row.get("evidence_class", "") or "").strip().lower()
            row["evidence_class"] = ev if ev in LIGAND_EVIDENCE_CLASSES else "conceptual"
            fc = str(row.get("functional_class", "") or "").strip().lower()
            row["functional_class"] = fc if fc in LIGAND_FUNCTIONAL_CLASSES else "unknown"
            by_target.setdefault(tid, []).append(row)
    return by_target


def best_ligand(ligands: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Elige el ligando con mejor afinidad + mejor accesibilidad de marcaje."""
    if not ligands:
        return None
    aff_rank = {"high": 3, "medium": 2, "low": 1, "unknown": 0, "": 0}
    access_rank = {"high": 2, "medium": 1, "low": 0, "none": -1, "unknown": 0}
    return max(
        ligands,
        key=lambda L: (
            aff_rank.get(str(L.get("known_affinity", "")).lower(), 0),
            access_rank.get(str(L.get("radio_access", "")).lower(), 0),
        ),
    )
