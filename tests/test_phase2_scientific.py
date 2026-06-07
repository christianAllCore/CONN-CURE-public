from branches.theranostics.rescue_matrix import build_rows
from branches.theranostics.surfaceome_expansion import seed_expansion_candidates, priority_score


def test_rescue_matrix_has_no_lab_ready_claims():
    rows = build_rows()
    assert rows
    joined = " ".join(r.current_status + " " + r.current_interpretation for r in rows).lower()
    assert "lab-ready" not in joined
    assert any("peptide-hla" in r.candidate.lower() and "amber" in r.current_status.lower() for r in rows)


def test_rescue_matrix_includes_core_blockers():
    rows = build_rows()
    names = {r.candidate for r in rows}
    assert "MC2R" in names
    assert "CYP11B2" in names
    assert "Peptide-HLA" in names

    cyp = next(r for r in rows if r.candidate == "CYP11B2")
    assert "co-blanco" in cyp.what_could_rescue_it.lower() or "co-blanco" in cyp.missing_data.lower()


def test_surfaceome_expansion_prioritizes_new_search_space():
    rows = seed_expansion_candidates()
    assert rows
    genes = {r.gene for r in rows}
    assert "GPCR_ADRENAL_PANEL" in genes
    assert "SLC_TRANSPORTER_PANEL" in genes
    assert "CYP11B2_POSITIVE_COTARGET_PANEL" in genes

    sorted_rows = sorted(rows, key=priority_score, reverse=True)
    assert sorted_rows[0].priority == "P0"
    assert "PANEL" in sorted_rows[0].gene
