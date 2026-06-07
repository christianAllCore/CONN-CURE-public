def test_candidate_schema_forbids_lab_ready():
    from candidate_factory.schema import Candidate
    c = Candidate(candidate_id="X", modality="test", status="LAB_READY").normalize()
    assert c.status == "AMBER_HYPOTHESIS"
    assert "forbidden" in c.main_blocker.lower()

def test_surface_status_intracellular_not_surface():
    from candidate_factory.common import surface_status
    assert surface_status("Mitochondrial membrane") == "NO_SURFACE"
    assert surface_status("Cell membrane") == "SURFACE"

def test_dataset_registry_loads():
    from candidate_factory.data_registry import load_registry
    r = load_registry()
    assert "datasets" in r
