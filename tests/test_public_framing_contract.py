from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


PUBLIC_FRAMING_FILES = [
    "multiagente_conn/README.md",
    "multiagente_conn/SCIENCE.md",
    "multiagente_conn/config.py",
    "multiagente_conn/reporter.py",
    "multiagente_conn/agents/agent8_director.py",
    "docs/STOP_GO_VALIDATION_LADDERS.md",
]


FORBIDDEN_PUBLIC_WORDS = re.compile(
    r"\b(cure|curative|therapy|therapeutic|treatment|validated|proven|vaccine|"
    r"cura|curar|curativo|curativa|vacuna|tratamiento|terapia|terapeutico|"
    r"terapeutica|validado|validada|probado|probada)\b",
    re.IGNORECASE,
)


HIGH_RISK_PHRASES = [
    "la cura del síndrome de conn existe",
    "la cura del sindrome de conn existe",
    "la cura está al alcance",
    "la cura esta al alcance",
    "la cura está en camino",
    "la cura esta en camino",
    "búsqueda de cura",
    "busqueda de cura",
    "therapeutic mRNA vaccine",
    "mRNA vaccine for APA",
    "vacuna/terapia",
    "es curable",
]


def _public_text(rel: str) -> str:
    text = (ROOT / rel).read_text(encoding="utf-8")
    # CONN-CURE is the project name, not a standalone claim.
    return text.replace("CONN-CURE", "CONN_CURE_PROJECT").replace("ConnCure", "CONN_CURE_PROJECT")


def test_public_framing_files_avoid_overclaim_words() -> None:
    for rel in PUBLIC_FRAMING_FILES:
        for lineno, line in enumerate(_public_text(rel).splitlines(), start=1):
            match = FORBIDDEN_PUBLIC_WORDS.search(line)
            assert match is None, f"{rel}:{lineno}: {match.group()} in {line.strip()}"


def test_high_risk_legacy_phrases_are_removed_from_public_framing() -> None:
    blob = "\n".join(_public_text(rel) for rel in PUBLIC_FRAMING_FILES).casefold()
    for phrase in HIGH_RISK_PHRASES:
        assert phrase.casefold() not in blob


def test_legacy_objective_is_external_evidence_framed() -> None:
    import multiagente_conn.config as config

    objective = config.OBJETIVO.casefold()
    assert "hipotesis" in objective
    assert "evidencia externa" in objective
    assert "stop" in objective
    assert "revision experta" in objective


def test_agent8_preserves_legacy_result_key_for_compatibility() -> None:
    src = (ROOT / "multiagente_conn" / "agents" / "agent8_director.py").read_text(encoding="utf-8")
    assert 'self.guardar_resultado("director_blueprint_definitivo", resultado)' in src
    assert "ROADMAP CONSERVADOR CONN-CURE" in src
