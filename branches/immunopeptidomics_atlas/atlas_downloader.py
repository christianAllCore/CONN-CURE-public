"""Public atlas source manifest.

No network download is performed by default. This keeps the branch safe for
PUBLIC_ATLAS_ONLY / LOCAL_ONLY workflows and avoids heavy raw-data pulls.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class PublicAtlasSource:
    source_id: str
    name: str
    intended_use: str
    query_terms: list[str]
    mode: str = "metadata_or_user_import"
    status: str = "NOT_DOWNLOADED"
    notes: str = ""


SOURCES = [
    PublicAtlasSource(
        "hla_ligand_atlas",
        "HLA Ligand Atlas",
        "Normal tissue HLA ligand reference and adrenal-normal risk checks.",
        ["adrenal gland", "adrenal cortex", "HLA ligand"],
    ),
    PublicAtlasSource(
        "iedb",
        "IEDB",
        "Experimental MHC evidence and known epitope cross-check.",
        ["MHC ligand", "MHC binding", "adrenal"],
    ),
    PublicAtlasSource(
        "systemhc",
        "SysteMHC Atlas",
        "Mass-spectrometry immunopeptidomics dataset references.",
        ["adrenal", "MHC-I", "MHC-II"],
    ),
    PublicAtlasSource(
        "pride_massive_proteomexchange",
        "PRIDE / MassIVE / ProteomeXchange",
        "Dataset metadata hunting for APA/APCC/adrenal cortex resources.",
        ["aldosterone-producing adenoma", "APCC", "CYP11B2", "adrenal cortex"],
    ),
    PublicAtlasSource(
        "geo_arrayexpress",
        "GEO / ArrayExpress",
        "Transcriptomic context for source protein evidence.",
        ["primary aldosteronism", "APA", "KCNJ5", "CACNA1D"],
    ),
    PublicAtlasSource(
        "hpa_gtex_uniprot",
        "Human Protein Atlas / GTEx / UniProt",
        "Tissue expression and essential-tissue risk context.",
        ["adrenal normal", "tissue expression", "source protein"],
    ),
]


def build_public_source_manifest() -> list[dict[str, Any]]:
    return [asdict(source) for source in SOURCES]


def write_public_source_manifest(path: str | Path) -> Path:
    import json

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(build_public_source_manifest(), indent=2),
                 encoding="utf-8")
    return p


def require_explicit_network_confirmation() -> None:
    raise RuntimeError(
        "Network download is disabled by default. Import public atlas files "
        "manually or enable an explicit reviewed downloader path. Do not pull "
        "large raw datasets without confirmation."
    )
