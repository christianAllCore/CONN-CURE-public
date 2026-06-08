from v30_research.external_brief.generator import generate


def test_external_brief_generates():
    outputs = generate()
    assert "brief_en" in outputs
    assert "email_en" in outputs
