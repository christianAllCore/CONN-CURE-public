def test_mc2r_green_is_downgraded_to_amber():
    from candidate_factory.schema import Candidate
    from candidate_factory.safety_falsification_gate import falsify

    c = Candidate(
        candidate_id="SURF-MC2R",
        modality="surface_target",
        gene="MC2R",
        status="GREEN_COMPUTATIONAL",
        surface_status="SURFACE",
        healthy_tissue_risk="LOW",
    )
    result = falsify([c])[0]
    assert result.status == "AMBER_HYPOTHESIS"
    assert "MC2R_FUNCTIONAL_ENDOCRINE_RISK" in result.main_blocker
    assert "MC2R/ACTH functional risk review" in result.next_required_evidence


def test_non_mc2r_green_can_remain_green():
    from candidate_factory.schema import Candidate
    from candidate_factory.safety_falsification_gate import falsify

    c = Candidate(
        candidate_id="SURF-TEST",
        modality="surface_target",
        gene="TEST",
        status="GREEN_COMPUTATIONAL",
        surface_status="SURFACE",
        healthy_tissue_risk="LOW",
    )
    result = falsify([c])[0]
    assert result.status == "GREEN_COMPUTATIONAL"
