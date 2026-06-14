"""conservative_language.py — Sanitiza texto/fases del pipeline para la GUI.

El pipeline core (`multiagente_conn/`, PROTEGIDO) genera frases narrativas como
"La cura existe — en proceso de aprobacion" o "Probando en pacientes". Todo el
pipeline es IN SILICO; mostrar esas frases viola las reglas del proyecto
(no cura / tratamiento / validado / aprobacion). Aqui se traducen a lenguaje
conservador SIN tocar el core.

Regla: la GUI deriva la fase mostrada SOLO del score de madurez computacional,
ignorando la narrativa sobre-optimista del pipeline.
"""
from __future__ import annotations
import re

try:
    import gui.i18n as i18n
except Exception:  # pragma: no cover
    i18n = None


def _is_en() -> bool:
    try:
        return bool(i18n.is_english())
    except Exception:
        return False

# Patrones a evitar en UI visible -> reemplazo conservador (para sanitize_text).
_REPLACEMENTS = [
    (r"la cura existe[^.]*", "hipotesis in silico — pendiente de evidencia experimental"),
    (r"cerca de la cura", "pendiente de evidencia experimental"),
    (r"probando en pacientes[^.]*", "in silico — sin ensayo en pacientes"),
    (r"probando en modelos animales", "in silico — sin ensayo en animales"),
    (r"probando en celulas reales[^.]*", "in silico — sin validacion en celulas"),
    (r"validado fisicamente", "no validado fisicamente (in silico)"),
    (r"listo para negociar con pharma", "pendiente de revision experta"),
    (r"\bla cura\b", "la hipotesis"),
    (r"\bcuras?\b", "hipotesis"),
    (r"\btratamientos?\b", "hipotesis"),
    (r"\bterapias?\b", "ruta conceptual"),
    (r"\bterapeutic[oa]s?\b", "conceptual"),
    (r"\bvalidad[oa]s?\b", "evaluado in silico"),
    (r"\bprobad[oa]s?\b", "evaluado in silico"),
    (r"\baprobaci[oó]n\b", "revision pendiente"),
    (r"candidato seguro", "hipotesis pendiente de evidencia"),
]

# Para tests: palabras que NUNCA deben aparecer en UI visible (afirmaciones).
FORBIDDEN = re.compile(
    r"\b(cura|curar|vacuna|tratamiento|terapia|terapeutico|terapeutica|"
    r"validado|validada|probado|probada|aprobacion|aprobación)\b", re.IGNORECASE)


def sanitize_text(text: str) -> str:
    """Reemplaza expresiones sobre-optimistas por lenguaje conservador."""
    if not text:
        return text
    out = str(text)
    for pat, repl in _REPLACEMENTS:
        out = re.sub(pat, repl, out, flags=re.IGNORECASE)
    return out


def phase_from_score(score) -> str:
    """Fase conservadora derivada SOLO del score de madurez in silico.

    Nunca implica laboratorio, pacientes, validacion ni cura.
    """
    en = _is_en()
    try:
        s = float(score)
    except (TypeError, ValueError):
        return ("in-silico status — pending experimental evidence" if en
                else "estado in silico — pendiente de evidencia experimental")
    if s < 35:
        return "in-silico exploration" if en else "exploracion in silico"
    if s < 75:
        return ("in-silico hypotheses being prioritized" if en
                else "hipotesis in silico en priorizacion")
    if s < 95:
        return ("mature in-silico hypotheses — pending experimental evidence" if en
                else "hipotesis in silico maduras — pendiente de evidencia experimental")
    return (("mature in-silico pipeline — no lab-ready candidate, pending "
             "experimental evidence") if en else
            ("pipeline in silico maduro — sin candidato lab-ready, "
             "pendiente de evidencia experimental"))
