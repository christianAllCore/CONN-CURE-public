"""literature_evidence — Capa de evidencia de literatura (gratis y legal).

Consulta fuentes ABIERTAS sin clave ni paywall (Europe PMC, OpenAlex) para registrar,
por candidato, CUÁNTA literatura pública existe y sus referencias principales. Es una
capa de DISPONIBILIDAD: NO interpreta biología, NO valida, NO descarta ni suprime
literatura válida — solo registra lo que existe para que un experto lo revise.

NO usa Sci-Hub ni fuentes pirateadas. Opt-in online; offline degrada limpio.
Estado máximo: revisión por experto.
"""
from .engine import build_rows, build_summary, write_reports, query_gene

__all__ = ["build_rows", "build_summary", "write_reports", "query_gene"]
