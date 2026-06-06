"""Source protein support summaries."""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from .hla_ligand_normalizer import normalize_gene
from .peptide_matcher import AtlasLigand
from .tissue_mapper import tissue_group


def source_protein_support(atlas: list[AtlasLigand]) -> dict[str, Any]:
    by_gene: Counter[str] = Counter()
    by_gene_tissue: dict[str, Counter[str]] = defaultdict(Counter)
    for ligand in atlas:
        gene = normalize_gene(ligand.source_gene)
        if not gene:
            continue
        by_gene[gene] += 1
        by_gene_tissue[gene][tissue_group(ligand.tissue_type)] += 1
    return {
        "source_gene_counts": dict(by_gene),
        "source_gene_tissue_groups": {
            gene: dict(counter) for gene, counter in by_gene_tissue.items()
        },
    }


def gene_support_score(gene: str, support: dict[str, Any]) -> float:
    counts = support.get("source_gene_counts", {})
    total = int(counts.get(normalize_gene(gene), 0))
    if total <= 0:
        return 0.0
    if total >= 5:
        return 1.0
    return round(total / 5, 3)
