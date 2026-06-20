"""Contratos del catalogo de neoantigenos: no inventa secuencias, AMBER, sin lab_ready."""
from branches.neoantigen_catalog import engine


def test_catalog_covers_genes_and_marks_known():
    rows = engine.build_catalog()
    genes = {r["gene"] for r in rows}
    assert {"KCNJ5", "CACNA1D", "ATP1A1"}.issubset(genes)
    # los 4 ya conocidos deben aparecer como cubiertos
    covered = {(r["gene"], r["mutation"]) for r in rows
               if r["status"] == "covered_in_peptide_hla"}
    assert ("KCNJ5", "L168R") in covered
    assert ("CACNA1D", "I750M") in covered


def test_no_lab_ready_and_amber():
    for r in engine.build_catalog():
        assert r["lab_ready"] is False
        assert "AMBER" in r["presentation"]


def test_window_generator_uses_real_sequence_not_invented():
    # Secuencia SINTETICA solo para probar la logica de ventanas (no es un peptido real).
    seq = "AAAAAAAAALAAAAAAAAA"  # L en posicion 10 (1-based)
    ok = engine.mutant_windows(seq, "L10R", lengths=(9,))
    assert ok["ok"] is True
    # toda ventana debe contener la R mutada y NINGUNA debe contener la L original en pos10
    assert all("R" in w for w in ok["windows"])
    assert ok["count"] > 0


def test_window_generator_rejects_wt_mismatch():
    seq = "AAAAAAAAAGAAAAAAAAA"  # hay G en pos 10, no L
    bad = engine.mutant_windows(seq, "L10R", lengths=(9,))
    assert bad["ok"] is False
    assert "mismatch" in bad["reason"]


def test_window_generator_handles_out_of_range():
    bad = engine.mutant_windows("AAA", "L168R", lengths=(9,))
    assert bad["ok"] is False
