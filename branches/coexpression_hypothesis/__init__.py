"""coexpression_hypothesis — Agente de expansión de hipótesis por co-expresión.

Agente de DESCUBRIMIENTO (no autónomo, no LLM). Mide, sobre datos reales
(GSE64957, APA vs ZG/ZF normal), qué genes co-varían con el eje de enfermedad
(la firma de aldosterona-sintasa CYP11B2) a través de las muestras APA, y produce
hipótesis priorizadas de "guilt-by-association".

REGLA DURA: es señal IN SILICO de CORRELACIÓN, no causalidad ni presentación.
NUNCA asigna lab-ready. Estado máximo: EXPERT-REVIEW-READY (hipótesis para experto).
No toca multiagente_conn/ ni el composite_scorer. Aditivo.
"""
