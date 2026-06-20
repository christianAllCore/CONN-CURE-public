"""combinatorial_specificity — Especificidad combinatoria (lógica AND, tipo CAR-T).

Cuando ningún marcador SOLO separa bien la célula enferma, una COMBINACIÓN (marcador A
AND marcador B) puede ser específica aunque cada uno por separado no lo sea. Este
módulo PROPONE combinaciones como HIPÓTESIS y dice qué dato (co-expresión/single-cell)
y qué experimento (co-tinción de doble marcador) las probaría.

NO afirma que el par co-ocurra en la misma célula (eso requiere datos de co-expresión).
NO valida, NO lab-ready. Estado máximo: hipótesis para revisión por experto.
"""
from .engine import build_pairs, build_summary, write_reports

__all__ = ["build_pairs", "build_summary", "write_reports"]
