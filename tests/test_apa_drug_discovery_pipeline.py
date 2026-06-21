"""Contracts for apa_drug_discovery_pipeline (organ-protection gates, honest A-F + verdict)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import apa_drug_discovery_pipeline as p
from branches.molecular_concept_constructor import apa_drug_hunter_v2 as v2


def _by_id():
    return {c["id"]: c for c in p.build_candidates()}


def test_offline_not_clean_and_no_green() -> None:
    s = p.build_summary(online=False)
    assert s["run_status"] != "CLEAN_SUCCESS"          # offline can never be clean
    assert s["run_status"] == "DEGRADED_SAFETY_GATES"
    assert s["green_allowed"] is False
    for c in s["candidates"]:
        assert c["lab_ready"] is False
        assert c["clinical_recommendation"] is False
        assert "GREEN" not in c["classification"].upper()


def test_baxdrostat_is_suppression_not_cure() -> None:
    rows = _by_id()
    assert rows["baxdrostat"]["classification"] == "B_ALDOSTERONE_SUPPRESSION_STRONG"
    # never A / never labelled disease-modifying without adenoma-modification evidence
    assert rows["baxdrostat"]["classification"] != "A_DISEASE_MODIFYING_PLAUSIBLE"


def test_mr_antagonist_is_patch() -> None:
    rows = _by_id()
    assert rows["spironolactone"]["classification"] == "C_PATCH_SYMPTOMATIC_ONLY"
    assert rows["eplerenone"]["classification"] == "C_PATCH_SYMPTOMATIC_ONLY"


def test_toxic_and_essential_targets() -> None:
    rows = _by_id()
    # cortisol suppressor -> toxic
    assert rows["metyrapone"]["classification"] == "D_TOXIC_UNSAFE"
    assert rows["osilodrostat"]["classification"] == "D_TOXIC_UNSAFE"  # CYP11B1 RED
    # hERG-toxic mock -> D
    assert rows["MOCK_herg_toxic"]["classification"] == "D_TOXIC_UNSAFE"
    # ATP1A1 essential without selectivity -> high-risk -> D
    assert rows["MOCK_atp1a1_essential"]["organ_matrix"]["essential_target"] == "HIGH_RISK_NO_SELECTIVITY"
    assert rows["MOCK_atp1a1_essential"]["classification"] == "D_TOXIC_UNSAFE"


def test_cacna1d_cav12_liability_penalized() -> None:
    rows = _by_id()
    m = rows["MOCK_cacna1d_cav12_liability"]
    assert m["organ_matrix"]["cardiac_calcium_Cav1_2"] == "RED"
    assert m["classification"] not in ("A_DISEASE_MODIFYING_PLAUSIBLE", "B_ALDOSTERONE_SUPPRESSION_STRONG")
    # Cav1.2 liability must cost organ-protection score.
    assert m["scores"]["ORGAN_PROTECTION"] < rows["macrolide_kcnj5"]["scores"]["ORGAN_PROTECTION"]


def test_no_evidence_cannot_be_top_disease_modifying() -> None:
    rows = _by_id()
    assert rows["MOCK_no_evidence"]["classification"] == "E_INTERESTING_INSUFFICIENT_EVIDENCE"


def test_cyp11b2_selective_scores_higher_than_patch() -> None:
    rows = _by_id()
    assert rows["baxdrostat"]["cure_plausibility_score"] > rows["spironolactone"]["cure_plausibility_score"]
    # toxic / RED candidates score 0
    assert rows["metyrapone"]["cure_plausibility_score"] == 0
    assert rows["MOCK_herg_toxic"]["cure_plausibility_score"] == 0


def test_scientific_verdict_no_disease_modifying() -> None:
    s = p.build_summary(online=False)
    # No candidate has adenoma-modification evidence -> 0 class A -> honest verdict.
    assert s["counts_by_class"].get("A_DISEASE_MODIFYING_PLAUSIBLE", 0) == 0
    assert s["scientific_verdict"] == "NO_DISEASE_MODIFYING_CANDIDATE_FOUND"


def test_clean_success_requires_all_critical(monkeypatch) -> None:
    monkeypatch.setattr(v2, "resolve_targets",
                        lambda online=False, only_bucket=None: {
                            b: {"state": "OK", "target_chembl_ids": ["X"]} for b in v2.TARGET_QUERY_MAP})
    s = p.build_summary(online=True)
    assert s["run_status"] == "CLEAN_SUCCESS"


def test_no_clean_success_when_herg_missing(monkeypatch) -> None:
    def partial(online=False, only_bucket=None):
        out = {b: {"state": "OK", "target_chembl_ids": ["X"]} for b in v2.TARGET_QUERY_MAP}
        out["KCNH2_hERG"] = {"state": "RATE_LIMITED", "target_chembl_ids": []}
        return out
    monkeypatch.setattr(v2, "resolve_targets", partial)
    s = p.build_summary(online=True)
    assert s["run_status"] != "CLEAN_SUCCESS"
    assert s["clean_success_criteria"]["KCNH2_hERG"] is False


def test_gpu_jobs_prepared_not_run() -> None:
    s = p.build_summary(online=False)
    for job in s["gpu_jobs_prepared"]:
        assert job["status"] == "PREPARED_NOT_RUN"
    # toxic/patch candidates excluded from GPU jobs
    ids = {j["candidate_id"] for j in s["gpu_jobs_prepared"]}
    assert "metyrapone" not in ids and "spironolactone" not in ids


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(p, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(p, "GPU_MANIFEST", tmp_path / "reports" / "APA_GPU_JOB_MANIFEST.json")
    monkeypatch.setattr(p, "EXEC_MD", tmp_path / "docs" / "APA_DRUG_DISCOVERY_EXECUTIVE_REPORT.md")
    out = p.write_reports(online=False, prepare_gpu=True)
    assert (tmp_path / "reports" / "apa_drug_discovery_candidates.json").exists()
    assert (tmp_path / "reports" / "apa_drug_discovery_candidates.csv").exists()
    assert (tmp_path / "reports" / "APA_GPU_JOB_MANIFEST.json").exists()
    assert out["scientific_verdict"] == "NO_DISEASE_MODIFYING_CANDIDATE_FOUND"
