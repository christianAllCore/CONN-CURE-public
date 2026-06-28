"""Tests for the real GEO/NCBI adapter + the safe key loader (PHASE 2).

Pure-logic tests run offline. The key-loader test uses a TEMP .env (never the real protected one).
One optional network smoke test hits NCBI eutils and is skipped when offline.
"""
from __future__ import annotations

import os

import pytest

from branches.molecular_concept_constructor import geo_real_adapter as ad
from branches.molecular_concept_constructor import key_loader as kl


def test_key_loader_parses_spacing_quotes_and_masks(tmp_path):
    env = tmp_path / ".env"
    env.write_text('# c\nFOO=bar\nBAZ = spaced_value\nexport QUX="quoted"\nNOEQ_LINE\n', encoding="utf-8")
    try:
        names = kl.load_keys(env, override=True)
        assert {"FOO", "BAZ", "QUX"}.issubset(set(names))
        assert os.environ["FOO"] == "bar"
        assert os.environ["BAZ"] == "spaced_value"   # tolerates the ` = ` spacing that leaked before
        assert os.environ["QUX"] == "quoted"          # strips quotes
        assert kl.masked("FOO") == "<set>"
        assert kl.masked("DEFINITELY_MISSING_KEY") == "<missing>"
    finally:
        for k in ("FOO", "BAZ", "QUX"):
            os.environ.pop(k, None)


def test_score_record_prioritises_on_topic_human_apa():
    hi = ad.score_record("KCNJ5 mutated aldosterone-producing adenoma, RNA-seq",
                         "adrenal cortex somatic mutation", 42, "Homo sapiens")
    lo = ad.score_record("Mouse liver fibrosis study", "hepatic stellate cells", 6, "Mus musculus")
    assert hi["relevance_score"] > lo["relevance_score"]
    assert hi["has_mutation_keyword"] is True
    assert "KCNJ5" in hi["mutation_genes_found"]
    assert hi["has_steroid_keyword"] is True
    assert hi["is_human"] is True
    assert "rna_seq" in hi["data_modality"]


def test_normalize_records_filters_sorts_and_redacts_key():
    result = {
        "uids": ["1", "2", "3"],
        "1": {"entrytype": "GSE", "accession": "GSE1", "title": "KCNJ5 aldosterone adenoma",
              "summary": "adrenal cortex", "n_samples": "10", "taxon": "Homo sapiens",
              "gpl": "GPL1", "gdstype": "Expression profiling", "pubmedids": [111]},
        "2": {"entrytype": "GPL", "accession": "GPL9", "title": "a platform record"},  # must be filtered
        "3": {"entrytype": "GSE", "accession": "GSE2", "title": "adrenal study",
              "summary": "aldosterone steroid", "n_samples": "5", "taxon": "Homo sapiens"},
    }
    rows = ad.normalize_records(result)
    accs = [r["gse_accession"] for r in rows]
    assert "GPL9" not in accs and len(rows) == 2
    assert rows[0]["relevance_score"] >= rows[1]["relevance_score"]
    assert "***redacted***" in rows[0]["provenance"], "NCBI api_key must never appear in provenance"
    assert rows[0]["pubmed_ids"] == "111"
    assert rows[0]["truth_level"] == ad.TRUTH_REAL


def test_geo_network_smoke_optional():
    try:
        ids = ad.esearch_ids(ad.build_query(), retmax=3, timeout=20)
    except Exception:  # noqa: BLE001 - offline / NCBI down: skip, never fail the suite
        pytest.skip("no network access to NCBI eutils")
    assert isinstance(ids, list)
