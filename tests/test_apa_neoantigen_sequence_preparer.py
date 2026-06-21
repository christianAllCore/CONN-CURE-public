"""Contracts for apa_neoantigen_sequence_and_prediction_preparer (unblock NEEDS_* honestly)."""
from __future__ import annotations

from branches.molecular_concept_constructor import apa_neoantigen_sequence_and_prediction_preparer as s

# Synthetic sequence — NOT real UniProt — with a G at 1-based position 151 (index 150) for G151R smoke.
SYN_KCNJ5 = "M" + "A" * 149 + "G" + "AKLPQRSTVWY" * 3 + "A" * 20  # len > 151; pos151 = 'G'


def test_missing_fasta_in_manifest() -> None:
    manifest = {m["gene"]: m for m in s.build_manifest()}
    assert manifest["KCNJ5"]["status"] == "MISSING_FASTA"  # no FASTA committed


def test_missing_sequence_needs_sequence() -> None:
    r = s.validate_mutation_against_sequence("KCNJ5", "G151R", None)
    assert r["status"] == "NEEDS_SEQUENCE"


def test_valid_point_mutation_generates_8_to_11mers() -> None:
    assert SYN_KCNJ5[150] == "G"
    v = s.validate_mutation_against_sequence("KCNJ5", "G151R", SYN_KCNJ5)
    assert v["status"] == "MUTATION_POSITION_VALIDATED"
    rows = s.generate_windows("KCNJ5", "G151R", SYN_KCNJ5)
    lengths = {r["length"] for r in rows if r["peptide"]}
    assert {8, 9, 10, 11} <= lengths
    assert all(r["sequence_status"] == "GENERATED_FROM_REAL_SEQUENCE" for r in rows if r["peptide"])


def test_wrong_wt_sequence_mismatch() -> None:
    bad = "M" + "A" * 200  # position 151 is 'A', not 'G'
    r = s.validate_mutation_against_sequence("KCNJ5", "G151R", bad)
    assert r["status"] == "SEQUENCE_MISMATCH"
    assert r["wt_found"] == "A"


def test_indel_support_limited() -> None:
    r = s.validate_mutation_against_sequence("ATP2B3", "L425_V426del", "MABCDEFGHIK")
    assert r["status"] == "INDEL_SUPPORT_LIMITED"


def test_missing_hla_needs_typing() -> None:
    j = s.prepare_netmhcpan_jobs(["CPEGIILRL"], [])
    assert j["status"] == "NEEDS_HLA_TYPING"
    assert j["jobs"] == []


def test_invalid_hla_format() -> None:
    j = s.prepare_netmhcpan_jobs(["CPEGIILRL"], ["banana", "not-an-allele"])
    assert j["status"] == "INVALID_HLA_FORMAT"


def test_binding_never_fabricated() -> None:
    j = s.prepare_netmhcpan_jobs(["CPEGIILRL", "GVLSGEFLK"], ["A*02:01", "B*07:02"])
    assert j["status"] == "PREPARED_NEEDS_NETMHCPAN"
    assert j["jobs"] and all(job["binding_status"] == "NEEDS_NETMHCPAN" for job in j["jobs"])
    assert all(job["binding_score"] == "NA" for job in j["jobs"])
    assert s.GUARD["invents_binding"] is False


def test_blast_never_fabricated() -> None:
    b = s.prepare_blast_jobs(["CPEGIILRL"])
    assert b["blast_status"] == "NEEDS_BLAST"
    assert b["db_status"] == "NEEDS_HUMAN_PROTEOME_DB"
    assert s.GUARD["invents_blast"] is False


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(s, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(s, "EXEC_MD", tmp_path / "docs" / "APA_SEQUENCE_AND_PREDICTION_PREPARER_EXECUTIVE.md")
    res = s.write_reports(s.run(), tmp_path / "reports")
    for f in ("sequence_manifest_status.csv", "mutation_validation_status.csv",
              "mutation_spanning_peptides.csv", "netmhcpan_jobs.json", "blast_jobs.json",
              "APA_SEQUENCE_AND_PREDICTION_PREPARER_EXECUTIVE.md"):
        assert (tmp_path / "reports" / f).exists()
    assert (tmp_path / "docs" / "APA_SEQUENCE_AND_PREDICTION_PREPARER_EXECUTIVE.md").exists()
    assert "KCNJ5" in res["missing_fasta"]


def test_no_therapy_vector_dose_humanuse_cure() -> None:
    g = s.GUARD
    assert not any((g["proposes_therapy"], g["proposes_vector"], g["proposes_dose"],
                   g["proposes_human_use"], g["declares_cure"]))
    assert g["allows_green_status"] is False and g["lab_ready_allowed"] is False
