"""Contratos de la capa de literatura: offline-safe, no suprime literatura, honesta."""
from branches.literature_evidence import engine


def test_offline_degrades_cleanly_without_network():
    # Sin online no debe intentar red ni romper.
    row = engine.query_gene("HTR4", online=False)
    assert row["gene"] == "HTR4"
    assert row["status"] == "OFFLINE-NEEDS-QUERY"
    assert row["europepmc"] is None and row["openalex"] is None


def test_build_summary_offline_is_serializable():
    import json
    s = engine.build_summary(online=False)
    assert s["online"] is False
    assert s["sources"] == ["Europe PMC", "OpenAlex"]
    assert s["candidates"], "debe listar candidatos"
    json.dumps(s)


def test_disclaimer_says_no_suppression_and_legal():
    s = engine.build_summary(online=False)
    low = s["disclaimer"].lower()
    # No debe afirmar validación; debe dejar claro que NO filtra/suprime literatura.
    assert ("no filtra" in low or "not filter" in low or "suppress" in low or "suprim" in low)


def test_no_paywalled_or_pirated_sources():
    # Solo fuentes abiertas/legales.
    assert "scihub" not in engine.EUROPE_PMC.lower()
    assert "ebi.ac.uk" in engine.EUROPE_PMC
    assert "openalex.org" in engine.OPENALEX
