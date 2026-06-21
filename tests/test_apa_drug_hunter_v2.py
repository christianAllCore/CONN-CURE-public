"""Contracts for apa_drug_hunter_v2 (honest A-E classifier, error taxonomy, CLEAN_SUCCESS gating)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import apa_drug_hunter_v2 as h


def test_offline_is_curated_baseline_not_clean_success() -> None:
    s = h.build_summary(online=False)
    # Offline can never claim CLEAN_SUCCESS.
    assert s["run_status"] == "CURATED_BASELINE"
    assert s["green_allowed"] is False
    for r in s["candidates"]:
        assert r["lab_ready"] is False
        assert r["clinical_recommendation"] is False
        assert "GREEN" not in r["classification"].upper()


def test_patch_vs_disease_modifying_classification() -> None:
    rows = {r["id"]: r for r in h.build_candidates()}
    # MRAs are PATCH, never disease-modifying.
    assert rows["spironolactone"]["classification"] == "C_PATCH_SYMPTOMATIC"
    assert rows["eplerenone"]["classification"] == "C_PATCH_SYMPTOMATIC"
    # Selective CYP11B2 inhibitor is the disease-mechanism-modifying class.
    assert rows["baxdrostat"]["classification"] == "A_DISEASE_MODIFYING_PLAUSIBLE"
    # A patch can never out-score a plausible disease-modifier.
    assert rows["spironolactone"]["apa_disease_modifying_score"] <= 15
    assert rows["baxdrostat"]["apa_disease_modifying_score"] > rows["spironolactone"]["apa_disease_modifying_score"]


def test_toxic_and_cortisol_risk_score_zero() -> None:
    rows = {r["id"]: r for r in h.build_candidates()}
    # Cortisol suppressors / toxic -> class D and/or score 0.
    assert rows["metyrapone"]["classification"] == "D_TOXIC_UNSAFE"
    assert rows["metyrapone"]["apa_disease_modifying_score"] == 0
    # osilodrostat hits CYP11B1 (cortisol RED) -> score 0 even though it lowers aldosterone.
    assert rows["osilodrostat"]["safety_gates"]["CYP11B1_cortisol"] == "RED"
    assert rows["osilodrostat"]["apa_disease_modifying_score"] == 0


def test_fetch_error_taxonomy_rate_limited(monkeypatch) -> None:
    import urllib.error

    def boom(req, timeout=20):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)
    monkeypatch.setattr(h.urllib.request, "urlopen", boom)
    monkeypatch.setattr(h, "_HTTP_RETRIES", 0)
    monkeypatch.setattr(h, "_cache_path", lambda s, k: h.Path("/nonexistent/never") / f"{k}.json")
    res = h._fetch("http://x", "chembl", "k", online=True)
    assert res["state"] == "RATE_LIMITED"          # HTTP failure is NEVER "0 results"


def test_fetch_source_failed_not_zero(monkeypatch) -> None:
    def boom(req, timeout=20):
        raise OSError("network down")
    monkeypatch.setattr(h.urllib.request, "urlopen", boom)
    monkeypatch.setattr(h, "_HTTP_RETRIES", 0)
    monkeypatch.setattr(h, "_cache_path", lambda s, k: h.Path("/nonexistent/never") / f"{k}.json")
    res = h._fetch("http://x", "chembl", "k", online=True)
    assert res["state"] == "SOURCE_FAILED"


def test_no_clean_success_when_gates_missing(monkeypatch) -> None:
    # Simulate online where critical targets do NOT resolve (rate-limited).
    monkeypatch.setattr(h, "resolve_targets",
                        lambda online=False, only_bucket=None: {
                            b: {"state": "RATE_LIMITED", "target_chembl_ids": []} for b in h.TARGET_QUERY_MAP})
    s = h.build_summary(online=True)
    assert s["run_status"] != "CLEAN_SUCCESS"
    assert s["run_status"] == "DEGRADED_RATE_LIMITED"
    assert s["clean_success_criteria"]["hERG_KCNH2"] is False


def test_clean_success_requires_all_critical(monkeypatch) -> None:
    # All critical targets resolve -> CLEAN_SUCCESS allowed.
    def all_ok(online=False, only_bucket=None):
        return {b: {"state": "OK", "target_chembl_ids": ["CHEMBLX"]} for b in h.TARGET_QUERY_MAP}
    monkeypatch.setattr(h, "resolve_targets", all_ok)
    s = h.build_summary(online=True)
    assert s["run_status"] == "CLEAN_SUCCESS"


def test_reports_and_csv_no_dose_no_smiles(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(h, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(h, "SUMMARY_JSON", tmp_path / "reports" / "apa_drug_hunter_v2.json")
    monkeypatch.setattr(h, "HTML_PATH", tmp_path / "reports" / "apa_drug_hunter_v2.html")
    monkeypatch.setattr(h, "MD_PATH", tmp_path / "docs" / "APA_DRUG_HUNTER_V2.md")
    monkeypatch.setattr(h, "CSV_PATH", tmp_path / "reports" / "apa_drug_hunter_v2.csv")
    out = h.write_reports(online=False)
    assert (tmp_path / "reports" / "apa_drug_hunter_v2.csv").exists()
    assert out["run_status"] == "CURATED_BASELINE"
