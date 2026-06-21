"""Contracts for apa_holy_grail_target_engine (organ-protection target discovery, honest verdict)."""
from __future__ import annotations

from branches.molecular_concept_constructor import apa_holy_grail_target_engine as g


def _by_id():
    return {t["id"]: t for t in g.build_targets()}


def test_no_green_no_lab_ready() -> None:
    s = g.build_summary(online=False)
    assert s["green_allowed"] is False
    for t in s["targets"]:
        assert t["lab_ready"] is False
        assert "GREEN" not in t["classification"].upper()


def test_cyp11b2_is_suppression_not_holy_grail() -> None:
    rows = _by_id()
    assert rows["cyp11b2_synthase"]["classification"] == "C_ALDOSTERONE_SUPPRESSION_TARGET"


def test_essential_pumps_high_risk() -> None:
    rows = _by_id()
    assert rows["atp1a1_pump"]["classification"] == "E_HIGH_RISK_ESSENTIAL_TARGET"
    assert rows["atp2b3_pump"]["classification"] == "E_HIGH_RISK_ESSENTIAL_TARGET"
    # essential targets penalized hard
    assert rows["atp1a1_pump"]["holy_grail_score"] < rows["cyp11b2_synthase"]["holy_grail_score"]


def test_htr4_is_delivery_required_not_adenoma_only() -> None:
    rows = _by_id()
    assert rows["htr4_axis"]["classification"] == "B_DELIVERY_REQUIRED_TARGET"
    # HTR4 shared with heart/brain/gut
    o = rows["htr4_axis"]["organ_matrix"]
    assert o["heart"] == "HIGH" and o["brain"] == "HIGH"


def test_neoantigen_is_immune_route_and_only_mutation_specific() -> None:
    rows = _by_id()
    neo = rows["neoantigen_mutation_peptides"]
    assert neo["classification"] == "F_IMMUNE_NEOANTIGEN_ROUTE"
    # the only target with NO vital-organ expression (specificity from the mutation)
    assert all(neo["organ_matrix"][k] == "NONE" for k in g.VITAL_ORGANS)


def test_no_holy_grail_verdict_and_best_route_immune() -> None:
    s = g.build_summary(online=False)
    assert s["counts_by_class"].get("A_HOLY_GRAIL_TARGET_CANDIDATE", 0) == 0
    assert s["scientific_verdict"] == "NO_HOLY_GRAIL_TARGET_FOUND"
    assert s["best_route"] == "immune_neoantigen"


def test_gpu_jobs_prepared_not_run() -> None:
    s = g.build_summary(online=False)
    for j in s["gpu_jobs_prepared"]:
        assert j["status"] == "PREPARED_NOT_RUN"


def test_offline_query_not_run_and_http_taxonomy_reused() -> None:
    # offline: no network, literature probe NOT_QUERIED
    s = g.build_summary(online=False, query="KCNJ5 aldosterone-producing adenoma")
    assert s["literature_probe"]["state"] == "NOT_QUERIED"


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(g, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(g, "DOCS", tmp_path / "docs")
    out = g.write_reports(online=False, prepare_gpu=True)
    assert (tmp_path / "reports" / "APA_HOLY_GRAIL_TARGETS.csv").exists()
    assert (tmp_path / "reports" / "APA_HOLY_GRAIL_ORGAN_PROTECTION_MATRIX.csv").exists()
    assert (tmp_path / "reports" / "APA_HOLY_GRAIL_GPU_JOBS.json").exists()
    assert (tmp_path / "docs" / "APA_HOLY_GRAIL_EXECUTIVE.md").exists()
    assert out["scientific_verdict"] == "NO_HOLY_GRAIL_TARGET_FOUND"
