"""adversarial_falsifier — Agente "abogado del diablo" (red-team).

Agente de DE-RIESGO (no autónomo, no LLM). Su trabajo NO es confirmar candidatos
sino INTENTAR FALSARLOS: para cada hipótesis aplica pruebas de refutación
computacionales (ubicuidad en adrenal normal, expresión en órganos vitales, falta
de superficie, no especificidad APA, fragilidad de un solo dataset) y declara cuál
SOBREVIVE al escrutinio y cuál es probablemente falsa.

Encarna la filosofía del proyecto: "no se puede garantizar no fallar en wet-lab,
pero sí fallar menos tontamente". Reusa las señales por-gen ya calculadas por
apa_predictive_model (no duplica ciencia). NUNCA asigna lab-ready. Aditivo.
"""
