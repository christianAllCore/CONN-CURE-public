from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.theranostics.scorer import modality_statuses  # noqa: E402
from branches.theranostics.target_discovery import load_targets  # noqa: E402
from branches.theranostics.dimension5_adrenal import (  # noqa: E402
    apply_dimension5, load_dimension5, write_template, DIM5_COLUMNS,
)
from branches.peptide_hla.presentation_gate import classify_presentation  # noqa: E402

GREEN_GATES = {"cyp11b1_cortisol": "green", "vital_off_target": "green",
               "normal_adrenal_window": "green"}
LIG = {"evidence_class": "clinical_tracer", "modality": "peptide",
       "known_affinity": "high", "radio_access": "high"}


# ---- A: validador de modalidad ----
def test_silencing_requires_surface_cotarget():
    intra = {"surface_accessible": False, "apa_level": 3,
             "normal_adrenal_level": 1, "normal_adrenal_level_effective": 1}
    assert modality_statuses(intra, LIG, GREEN_GATES)["silencing_status"] == "RED"
    intra2 = dict(intra, surface_cotarget="SURF-ANCHOR")
    assert modality_statuses(intra2, LIG, GREEN_GATES)["silencing_status"] == "AMBER"


def test_low_density_blocks_radioligand_modalities():
    surf = {"surface_accessible": True, "apa_level": 3, "normal_adrenal_level": 1,
            "normal_adrenal_level_effective": 1, "target_density": "low",
            "apa_vs_normal_log2": 2.0}
    m = modality_statuses(surf, LIG, GREEN_GATES)
    assert m["imaging_status"] == "AMBER"     # densidad insuficiente -> no GREEN
    assert m["delivery_status"] == "RED"


def test_high_background_blocks_imaging_green():
    surf = {"surface_accessible": True, "apa_level": 3, "normal_adrenal_level": 3,
            "normal_adrenal_level_effective": 3, "apa_vs_normal_log2": 2.0}
    assert modality_statuses(surf, LIG, GREEN_GATES)["imaging_status"] == "AMBER"


def test_agonist_blocks_therapy_and_caps_imaging():
    surf = {"surface_accessible": True, "apa_level": 3, "normal_adrenal_level": 1,
            "normal_adrenal_level_effective": 1, "apa_vs_normal_log2": 2.0}
    ago = {"evidence_class": "clinical_tracer", "modality": "peptide",
           "known_affinity": "high", "radio_access": "high",
           "functional_class": "agonist", "radio_label_feasible": "Ga68"}
    m = modality_statuses(surf, ago, GREEN_GATES)
    assert m["imaging_status"] == "AMBER"      # agonista perturba la via -> no GREEN
    assert m["delivery_status"] == "RED"
    assert m["silencing_status"] == "RED"
    assert m["ablation_status"] == "RED"


def test_crossfire_long_range_beta_blocks_ablation():
    base = {"surface_accessible": True, "apa_level": 3, "normal_adrenal_level": 1,
            "normal_adrenal_level_effective": 1, "apa_vs_normal_log2": 2.0}
    alpha = {"evidence_class": "clinical_tracer", "modality": "peptide",
             "known_affinity": "high", "radio_access": "high",
             "functional_class": "antagonist", "radio_label_feasible": "Ac225"}
    beta = dict(alpha, radio_label_feasible="Lu177")   # largo rango -> crossfire
    assert modality_statuses(base, alpha, GREEN_GATES)["ablation_status"] == "AMBER"
    assert modality_statuses(base, beta, GREEN_GATES)["ablation_status"] == "RED"


def test_peptide_density_constraint_present():
    r = classify_presentation({"predictor_supported": True})
    assert "low_density" in r["target_density_class"]
    assert "high_avidity_only" in r["modality_constraint"]


# ---- B: Dimension 5 (proteina in-situ rompe la dilucion bulk) ----
def test_in_situ_protein_overrides_bulk_background(tmp_path):
    csv = tmp_path / "t.csv"
    csv.write_text(
        "target_id,gene,subcellular_location,apa_expression,normal_adrenal_expression,"
        "in_situ_available,glomerulosa_protein\n"
        "T1,GENEX,Plasma membrane,high,low,yes,high\n", encoding="utf-8")
    row = load_targets(csv)[0]
    # bulk decia low, pero proteina in-situ glomerulosa high -> fondo efectivo high
    assert row["normal_adrenal_level"] == 1            # bulk
    assert row["normal_adrenal_level_effective"] == 3  # in-situ
    assert row["normal_adrenal_source"] == "in_situ_protein"


def test_dimension5_template_and_apply(tmp_path):
    tpl = write_template(tmp_path / "dim5_template.csv")
    assert tpl.exists()
    d = load_dimension5(tpl)
    assert "CYP11B2" in d
    # aplicar sobre la semilla -> marca in_situ_available
    out = tmp_path / "real.csv"
    rep = apply_dimension5(tpl, base_csv=ROOT / "branches/theranostics/examples/literature_seed_targets.csv",
                           out_csv=out)
    assert rep["rows_updated"] >= 1
    rows = {r["gene"]: r for r in load_targets(out)}
    assert rows["CYP11B2"]["in_situ_available"] is True
