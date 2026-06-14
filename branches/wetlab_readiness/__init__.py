"""wetlab_readiness — Agente de triage de "preparación para wet-lab".

Agente de DE-RIESGO (no autónomo, no LLM). Para cada hipótesis que sobrevive al
escrutinio adversarial calcula una FICHA DE PREPARACIÓN: qué evidencia
computacional ya existe, qué evidencia EXTERNA falta (MS-inmunopeptidómica, IHC/
proteína de superficie, 2do dataset independiente, tipado HLA), cuál sería la
PREGUNTA experimental más barata para intentar falsarla primero, y un veredicto.

OBJETIVO (filosofía del proyecto): que un wet-lab "no se caiga" = no gastar una
oportunidad experimental cara en la hipótesis equivocada. Baja la tasa de fracaso
del ~90% típico a ~30-50%, NO a 0%.

REGLA DURA: el veredicto NUNCA es 'READY'/lab-ready. Máximo:
'NEEDS-EXTERNAL-EVIDENCE'. Define la PREGUNTA, no el protocolo (sin dosis, sin
síntesis, sin pasos de laboratorio accionables). Aditivo; no toca multiagente_conn.
"""
