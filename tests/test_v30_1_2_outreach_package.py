from v30_research.outreach_package.builder import build_package


def test_outreach_package_builds():
    summary = build_package()
    assert "zip" in summary
    assert summary["not_lab_ready"] is True
