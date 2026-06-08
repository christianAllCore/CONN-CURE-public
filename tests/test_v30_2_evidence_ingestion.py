from v30_research.evidence_ingestion.templates import create_templates
from v30_research.evidence_ingestion.ingestor import ingest
from v30_research.evidence_ingestion.candidate_expander import expand


def test_v30_2_templates_and_reports_run():
    templates = create_templates()
    assert "evidence_template" in templates
    evidence = ingest()
    assert "report" in evidence
    expansion = expand()
    assert "report" in expansion
