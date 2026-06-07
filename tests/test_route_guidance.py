from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gui.route_guidance import ROUTE_GUIDANCE, get_guidance  # noqa: E402

REQUIRED = {"titulo", "etapa_actual", "tipo_ruta", "estado_visual", "que_significa",
            "que_falta", "por_que_importa", "como_cumplirlo", "accion_segura",
            "botones", "has_computational_steps"}

KNOWN_ROUTES = {"universal_targets", "apa_normal_safety_gate", "peptide_hla",
                "apa_immunopeptidome_signature", "imaging_tracers", "theranostics",
                "targeted_delivery", "functional_silencing", "experimental_feasibility"}


def test_all_known_routes_have_full_guidance():
    assert KNOWN_ROUTES <= set(ROUTE_GUIDANCE.keys())
    for rid, g in ROUTE_GUIDANCE.items():
        assert REQUIRED <= set(g.keys()), f"{rid} faltan campos"
        assert isinstance(g["como_cumplirlo"], list) and g["como_cumplirlo"]
        assert isinstance(g["botones"], list) and g["botones"]
        for b in g["botones"]:
            assert "label" in b and "action" in b


def test_get_guidance_fallback_is_safe():
    g = get_guidance("ruta_inexistente_xyz")
    assert REQUIRED <= set(g.keys())
    assert g["botones"]  # siempre hay al menos 'volver al mapa'


def test_every_route_is_actionable_has_buttons_or_steps():
    # Ninguna ruta debe quedar sin acciones (no callejon sin salida).
    for rid, g in ROUTE_GUIDANCE.items():
        assert g["botones"], f"{rid} sin botones"


def test_conservative_language_no_claims():
    # No afirmar cura/vacuna/tratamiento/terapia/validado/probado.
    forbidden = re.compile(
        r"\b(cura|curar|vacuna|tratamiento|terapia|terapeutico|validado|"
        r"validada|probado|probada)\b", re.IGNORECASE)
    for rid, g in ROUTE_GUIDANCE.items():
        blob = " ".join([
            g["que_significa"], g["que_falta"], g["por_que_importa"],
            g["accion_segura"], " ".join(g["como_cumplirlo"]),
        ])
        m = forbidden.search(blob)
        assert m is None, f"{rid}: palabra no conservadora '{m.group()}'"
