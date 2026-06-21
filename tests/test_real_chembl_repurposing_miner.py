"""Contracts for the real ChEMBL repurposing miner (paginated, auditable, no SMILES)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import real_chembl_repurposing_miner as miner

_LATAM = {"HIGH_LATAM_FEASIBILITY", "MEDIUM_LATAM_FEASIBILITY",
          "LOW_LATAM_FEASIBILITY", "NOT_LATAM_FEASIBLE_NOW"}
_SMILES_FRAGMENTS = ["CN(C)C(=N)N=C(N)N", "C(/C=C/c1ccccc1)", "c1cccnc1)C(=O)"]


# --------------------------------------------------------------------------- offline
def test_offline_fixture_is_honest() -> None:
    s = miner.build_summary(online=False)
    assert s["mining_status"] == "OFFLINE_FIXTURE"
    assert s["green_allowed"] is False
    blob = json.dumps(s)
    for frag in _SMILES_FRAGMENTS:
        assert frag not in blob  # no internal SMILES leaks
    rows = {r["name"]: r for r in s["candidates"]}
    for r in s["candidates"]:
        assert r["lab_ready"] is False
        assert "GREEN" not in str(r["status"]).upper()
        assert r["latam_feasibility"] in _LATAM
    # Gate behavior on the fixture:
    assert rows["cisapride"]["status"] == "RED_BLOCKED_TOXICITY"      # hERG 40nM
    assert rows["metyrapone"]["status"] == "RED_BLOCKED_TOXICITY"     # CYP11B1 1500nM
    assert rows["metformin"]["status"] == "DATA_GAP_BLOCKED"          # mTOR + no CYP11B1
    assert rows["cisapride"]["opportunity_index"] == 0
    # HTR4-only cannot be top-ranked.
    top = s["candidates"][0]
    assert not (set(top["target_buckets"]) == {"HTR4"})


def test_offline_rdkit_runs_without_emitting_structures() -> None:
    rows = {r["name"]: r for r in miner.build_rows(online=False)[0]}
    assert rows["cinnarizine"]["rdkit_status"] == "COMPUTED"
    assert isinstance(rows["cinnarizine"]["tpsa"], (int, float))


# --------------------------------------------------------------------------- mocked online
def _fake_http(monkeypatch, n_unique: int = 55):
    """Mock the single network seam to simulate real paginated ChEMBL."""
    def fake_get(url: str, timeout: int = 15):
        if "/target/search" in url:
            q = url.split("q=", 1)[1].split("&", 1)[0]
            return {"targets": [{"target_chembl_id": f"CHEMBL_T_{q}", "organism": "Homo sapiens",
                                 "target_type": "SINGLE PROTEIN", "confidence_score": 9}]}
        if "/activity" in url:
            params = dict(p.split("=", 1) for p in url.split("?", 1)[1].split("&") if "=" in p)
            tid = params.get("target_chembl_id", "")
            offset = int(params.get("offset", "0"))
            # hERG / CYP11B1 targets: return one toxic molecule each.
            if "KCNH2" in tid or "hERG" in tid:
                return {"page_meta": {"next": None}, "activities": [
                    {"molecule_chembl_id": "CHEMBL_TOX_HERG", "standard_type": "IC50",
                     "standard_value": "30", "standard_units": "nM", "assay_chembl_id": "A1"}]}
            if "CYP11B1" in tid:
                return {"page_meta": {"next": None}, "activities": [
                    {"molecule_chembl_id": "CHEMBL_TOX_CYP", "standard_type": "IC50",
                     "standard_value": "1000", "standard_units": "nM", "assay_chembl_id": "A2"}]}
            # CACNA1D target: paginate to exactly n_unique molecules (with overlap to test dedup).
            if "CACNA1D" in tid:
                def act(i):
                    return {"molecule_chembl_id": f"CHEMBL_M{i}", "standard_type": "IC50",
                            "standard_value": "500", "standard_units": "nM", "assay_chembl_id": "A"}
                if offset == 0:
                    hi = min(n_unique, 50)
                    nxt = (f"/chembl/api/data/activity.json?target_chembl_id={tid}&limit=1000&offset=1000"
                           if n_unique > 50 else None)
                    return {"page_meta": {"next": nxt}, "activities": [act(i) for i in range(0, hi)]}
                # page 2: overlap 40-49 (dedup) then new molecules up to n_unique
                return {"page_meta": {"next": None}, "activities": [act(i) for i in range(40, n_unique)]}
            return {"page_meta": {"next": None}, "activities": []}
        if "/molecule.json" in url and "molecule_chembl_id__in" in url:
            import urllib.parse as _up
            raw = url.split("molecule_chembl_id__in=", 1)[1].split("&", 1)[0]
            ids = _up.unquote(raw).split(",")
            return {"molecules": [
                {"molecule_chembl_id": mid, "pref_name": f"DRUG_{mid}", "max_phase": 4,
                 "molecule_type": "Small molecule",
                 "molecule_structures": {"canonical_smiles": "CCO"}} for mid in ids]}
        if "/molecule/" in url:
            mid = url.split("/molecule/", 1)[1].split(".json", 1)[0]
            return {"molecule_chembl_id": mid, "pref_name": f"DRUG_{mid}", "max_phase": 4,
                    "molecule_type": "Small molecule",
                    "molecule_structures": {"canonical_smiles": "CCO"}}
        return None
    monkeypatch.setattr(miner, "_http_get_json", fake_get)


def test_online_mocked_real_mining_paginates_dedups(monkeypatch) -> None:
    _fake_http(monkeypatch, n_unique=55)
    s = miner.build_summary(online=True)
    a = s["audit_ledger"]
    # >=50 unique molecules => REAL_MINING_OK, and NOT just the curated 7.
    assert a["mining_status"] == "REAL_MINING_OK"
    assert a["unique_molecules"] >= 50
    # Dedup: M40..M49 appeared on both pages but counted once (55 CACNA1D + 2 tox = 57).
    assert a["unique_molecules"] <= 60
    # Toxic molecules forced RED by real activity.
    rows = {r["molecule_chembl_id"]: r for r in s["candidates"]}
    assert rows["CHEMBL_TOX_HERG"]["status"] == "RED_BLOCKED_TOXICITY"
    assert rows["CHEMBL_TOX_CYP"]["status"] == "RED_BLOCKED_TOXICITY"
    # No GREEN status, no SMILES anywhere.
    blob = json.dumps(s)
    assert "CCO" not in blob  # internal smiles never emitted
    assert s["audit_ledger"]["green"] == 0
    for r in s["candidates"]:
        assert "GREEN" not in str(r["status"]).upper()
        assert r["latam_feasibility"] in _LATAM
        if r["status"] == "RED_BLOCKED_TOXICITY":
            assert r["opportunity_index"] == 0


def test_online_mocked_insufficient_mining(monkeypatch) -> None:
    # Only 10 unique molecules => INSUFFICIENT_REAL_MINING (not accepted as success).
    _fake_http(monkeypatch, n_unique=10)
    s = miner.build_summary(online=True)
    assert s["mining_status"] == "INSUFFICIENT_REAL_MINING"
    assert "insufficient_reason" in s["audit_ledger"]


def test_reports_and_csv_have_no_smiles(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(miner, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(miner, "SUMMARY_JSON", tmp_path / "reports" / "real_chembl_repurposing_miner.json")
    monkeypatch.setattr(miner, "HTML_PATH", tmp_path / "reports" / "real_chembl_repurposing_miner.html")
    monkeypatch.setattr(miner, "CSV_PATH", tmp_path / "reports" / "real_chembl_repurposing_miner.csv")
    out = miner.write_reports(online=False)
    csv_text = (tmp_path / "reports" / "real_chembl_repurposing_miner.csv").read_text(encoding="utf-8")
    html_text = (tmp_path / "reports" / "real_chembl_repurposing_miner.html").read_text(encoding="utf-8")
    for frag in _SMILES_FRAGMENTS:
        assert frag not in csv_text and frag not in html_text
    assert out["mining_status"] == "OFFLINE_FIXTURE"
