"""selectivity_engine — Motor de selectividad / especificidad (problema B2-vs-B1).

Capa ADITIVA y conservadora. Para cada candidato clasifica CÓMO podría lograr
especificidad (marcador de superficie separado / neoantígeno de mutación / enzima
con paralog vital / combinación), puntúa la evidencia computacional de separación
APA-vs-normal, nombra el experimento MÁS BARATO que confirmaría la especificidad y
marca el riesgo de colateral por paralog vital (p.ej. CYP11B2 vs el 93%-idéntico y
VITAL CYP11B1).

NO diseña moléculas. NO garantiza selectividad. NO valida. Solo PRIORIZA hipótesis.
Estado máximo: revisión por experto. lab_ready nunca True.
"""
from .engine import build_rows, build_summary, write_reports, SPECIFICITY_STRATEGIES

__all__ = ["build_rows", "build_summary", "write_reports", "SPECIFICITY_STRATEGIES"]
