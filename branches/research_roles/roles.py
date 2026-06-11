"""roles.py — Definicion de los ROLES de investigacion (orquestacion visible).

Cada rol agrupa pasos computacionales REALES que ya existen en el proyecto.
NO son agentes LLM autonomos: cada paso se ejecuta a mano desde la interfaz y su
salida es visible. Cada rol declara que HACE y que NO prueba.
"""
from __future__ import annotations
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable


def _m(module: str, *args: str) -> list[str]:
    return [PY, "-u", "-m", module, *args]


def _script(rel: str, *args: str) -> list[str]:
    return [PY, "-u", str(PROJECT_ROOT / rel), *args]


ROLES = [
    {
        "id": "scout",
        "name": "Scout — Recolector de evidencia",
        "icon": "🔭",
        "does": ("Recolecta y cruza evidencia COMPUTACIONAL desde datasets/atlas "
                 "existentes (HPA proteina/subcelular, GEO APA en vivo)."),
        "not_proves": ("NO prueba presencia biologica real ni presentacion en tejido; "
                       "solo reune señales para revisar."),
        "steps": [
            {"label": "HPA cross-check (proteina/subcelular)",
             "cmd": _m("branches.theranostics.fetch_hpa"), "network": True},
            {"label": "Descubrir 2º dataset APA (GEO en vivo)",
             "cmd": _m("branches.apa_predictive_model.fetch_second_dataset"),
             "network": True},
        ],
    },
    {
        "id": "gatekeeper",
        "name": "Gatekeeper — Gates de seguridad + estado",
        "icon": "🛡️",
        "does": ("Entrena el modelo APA vs adrenal normal, aplica los gates "
                 "(off-target, fondo adrenal, superficie, cross-dataset) y asigna "
                 "el estado computacional por candidato."),
        "not_proves": ("NO valida laboratorio. NUNCA asigna lab-ready. El maximo "
                       "estado es EXPERT-REVIEW-READY."),
        "steps": [
            {"label": "Modelo APA + gates + re-ranking",
             "cmd": _m("branches.apa_predictive_model"), "network": False},
        ],
    },
    {
        "id": "reviewer",
        "name": "Reviewer — Lenguaje conservador / anti-overclaim",
        "icon": "🔍",
        "does": ("Audita que el proyecto no afirme cura/seguro/validado/lab-ready "
                 "y que los estados sean conservadores (guard del proyecto)."),
        "not_proves": ("NO valida la ciencia; solo evita sobre-afirmaciones en "
                       "codigo, reportes y UI."),
        "steps": [
            {"label": "Guard de claims (auditoria del proyecto)",
             "cmd": _script("v35_project_guard.py"), "network": False},
        ],
    },
    {
        "id": "reporter",
        "name": "Reporter — Reportes + mapa visibles",
        "icon": "📊",
        "does": ("Reconstruye el mapa dinamico y deja los reportes/fichas visibles "
                 "en la interfaz (sin archivos solo-ocultos)."),
        "not_proves": "NO cambia gates ni resultados; solo da visibilidad.",
        "steps": [
            {"label": "Reconstruir mapa dinamico (dynamic_status)",
             "cmd": _m("dynamic_map.status_builder"), "network": False},
        ],
    },
    {
        "id": "qa",
        "name": "QA — Tests + guard",
        "icon": "✅",
        "does": ("Corre la bateria de tests del proyecto (incluye los guards "
                 "conservadores y la sanidad biologica del modelo)."),
        "not_proves": ("NO prueba eficacia biologica; verifica que el software se "
                       "comporta como se espera y no sobre-afirma."),
        "steps": [
            {"label": "Tests (pytest -q)",
             "cmd": _m("pytest", "tests", "-q"), "network": False},
        ],
    },
]


def get_role(role_id: str) -> dict | None:
    for r in ROLES:
        if r["id"] == role_id:
            return r
    return None
