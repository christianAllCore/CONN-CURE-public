"""Guards de de-risking wet-lab: honestidad, kill criteria, sin lab-ready/cura.

Aseguran que el sistema NO promueva candidatos debiles ni implique seguridad/cura,
que la triple-replicacion no se reclame en falso, y que cada candidato tenga
criterio de muerte + experimento mas barato.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.apa_predictive_model import cross_dataset, derisk  # noqa: E402
from branches.apa_predictive_model.sample_robustness import is_robust  # noqa: E402
from branches.apa_predictive_model.validate import validate_candidates  # noqa: E402


def test_no_empty_active_dataset():
    man = derisk.build_manifest()
    for d in man["datasets"]:
        if d.get("active"):
            # un dataset activo no puede tener 0 genes parseados
            gp = d.get("genes_parsed")
            assert gp not in (0, "0", None, ""), f"{d['dataset_id']} activo pero vacio"


def test_no_triple_replication_if_third_dataset_empty():
    man = derisk.build_manifest()
    third = cross_dataset.load_third_dataset()
    if not third:
        assert man["triple_replication_active"] is False
        for c in validate_candidates()["candidates"]:
            assert c.get("cross_dataset_triple") is not True


def test_no_lab_ready_candidates():
    for c in validate_candidates()["candidates"]:
        assert c["lab_ready"] is False
    for r in derisk.build_rows():
        assert r["lab_ready"] is False


def test_no_safe_or_cure_language():
    md = (derisk.DOCS / "WETLAB_SPEND_DECISION_MATRIX.md")
    text = derisk.build_markdown(derisk.build_rows(), derisk.build_manifest())
    # frases AFIRMATIVAS prohibidas (las negaciones tipo "NO lab-ready" son validas)
    bad = [
        r"lab[_\- ]?ready\s*[:=]\s*true", r"\bes seguro para\b", r"\bcura encontrada\b",
        r"\bcandidato seguro\b", r"safe for (the )?lab", r"\bcure found\b",
        r"\bvalidated (therapy|candidate)\b",
    ]
    low = text.lower()
    for pat in bad:
        assert re.search(pat, low) is None, f"frase no segura: {pat}"


def test_each_candidate_has_kill_criterion():
    for r in derisk.build_rows():
        assert r["kill_criterion"] and len(r["kill_criterion"]) > 10


def test_each_candidate_has_cheapest_next_experiment():
    for r in derisk.build_rows():
        assert r["cheapest_next_experiment"] and len(r["cheapest_next_experiment"]) > 5


def test_peptide_hla_requires_ms_before_tcell():
    note = derisk.PEPTIDE_NOTE.lower()
    assert "ms" in note
    assert "celulas t" in note or "células t" in note or "elispot" in note
    assert "no gastar" in note  # no gastar en T-cell antes de probar presentacion


def test_theranostic_green_requires_confirmed_surface():
    for c in validate_candidates()["candidates"]:
        if c["final_status"] == "GREEN-COMPUTATIONAL":
            assert c["surface_evidence"] == "confirmed"
            assert c["whole_body_offtarget_penalty"] == "low"
            assert c["cross_dataset_consistency"] != "discordant"


def test_dataset_manifest_internally_consistent():
    man = derisk.build_manifest()
    active = [d for d in man["datasets"] if d.get("active")]
    # triple-replicacion solo si los 2 independientes estan activos
    independents = [d for d in active if d["role"] == "independent_replication"]
    assert man["triple_replication_active"] == (len(independents) >= 2)


def test_low_ihc_risk_does_not_unlock_expensive_lab():
    rows = {r["candidate"]: r for r in derisk.build_rows()}
    htr4 = rows["HTR4"]
    assert htr4["risk_for_cheap_IHC"] == "LOW"
    assert htr4["wasted_money_risk"] == "LOW"
    assert htr4["risk_for_PET_or_ligand"].startswith("HIGH")
    assert htr4["risk_for_delivery_or_ablation"].startswith("HIGH")
    assert "IHC" in htr4["allowed_next_spend"]
    assert "PET" in htr4["blocked_spend"]
    assert htr4["lab_ready"] is False


def test_peptide_hla_driver_rows_block_tcell_until_ms():
    rows = {r["candidate"]: r for r in derisk.build_rows()}
    for gene in ("CACNA1D", "KCNJ5", "ATP1A1"):
        row = rows[gene]
        assert row["risk_for_T_cell_assay"].startswith("HIGH")
        assert "MS" in row["risk_for_T_cell_assay"]


def test_low_waste_risk_requires_per_sample_robustness():
    for row in derisk.build_rows():
        if row["wasted_money_risk"] == "LOW":
            assert is_robust(row["candidate"])
            assert row["sample_consistency_score"] != "n/a"
            assert row["outlier_sensitivity"] == "low"
            assert row["probe_mapping_confidence"] != "low"


def test_no_triple_confirmed_without_two_nonempty_replication_csvs():
    independent = cross_dataset.load_independent_datasets()
    if len(independent) >= 2:
        return
    for candidate in validate_candidates()["candidates"]:
        assert candidate["cross_dataset_consistency"] != "triple_confirmed"
