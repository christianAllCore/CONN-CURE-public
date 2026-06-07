# Reporte honesto — NO HAY CANDIDATO LAB-READY (2026-06-07)

> Computational signal only — NOT biological validation. Hypothesis-generating,
> in silico. GREEN = pasó filtros computacionales actuales; NO es lab-ready ni
> validado. Este documento protege al proyecto: dice la verdad antes que el score.

## Conclusión
- **0 candidatos terapéuticos seguros.**
- **0 candidatos lab-ready / primarios.**
- Hay **hipótesis diagnósticas** (AMBER) y **comparadores**.
- El sistema **descartó falsos positivos relevantes** con datos reales.
- La siguiente barrera es **validación tisular/proteica y experimental**, no más cómputo.

## Lectura por candidato (datos reales GTEx + UniProt + GSE64957 + validador A)
| Gen | imaging | delivery | silencing | ablation | Por qué |
|---|---|---|---|---|---|
| MC2R | AMBER | RED | RED | RED | Receptor ACTH: fondo adrenal alto (toda la glándula) + ligando AGONISTA (activa esteroidogénesis). Solo hipótesis diagnóstica. |
| CACNA1D | RED | RED | RED | RED | Sin ventana vs ZG/ZF (fold −0.15). Canal iónico; ligando scaffold. |
| CYP11B2 | RED | RED | RED | RED | Firma APA fuerte pero MITOCONDRIAL (no superficie) + riesgo CYP11B1/cortisol; silencing necesita co-blanco de superficie (ausente). |
| CXCR4 | RED | RED | RED | RED | Comparador diagnóstico (Pentixafor); alto en adrenal normal. No lead terapéutico. |
| GIPR/HTR4/LHCGR | RED/AMBER | RED | RED | RED | Subtype/patient-specific; agonistas (GIP/LH). No universales. |
| ATP1A1/KCNJ5/DLK1/NCAM1 | RED | RED | RED | RED | Ubicuos / sin ventana / scaffold. |

## Gates aplicados (validador de modalidad A — endurecido)
- Ventana DIFERENCIAL APA vs max(ZG,ZF); contraste <0.5 log2 no es PRIMARY.
- **Fondo absoluto alto → imagen no GREEN** (MC2R).
- **Activación funcional**: ligando agonista → terapia (delivery/silencing/ablation) RED.
- **Crossfire físico**: ablación con emisor beta de largo rango (Lu-177/Y-90) en
  órgano milimétrico → RED (riesgo Addison iatrogénico). Solo alfa de corto rango.
- **Densidad**: baja densidad de copias/célula → radioligando inviable.
- **Co-blanco de superficie** para silenciar un intracelular (si no, LNP→hígado).
- **Peptido-HLA**: densidad pMHC baja → solo alta avidez (TCR/biespecífico/CAR),
  NO molécula pequeña; AMBER hasta inmunopeptidómica MS (Arie Admon).

## Barreras REGISTRADAS pero NO bloqueadas (faltan datos; honestidad)
- **Shedding de membrana** (MMPs liberan dominio extracelular → señuelo soluble /
  hook effect). Falta métrica de estabilidad de anclaje. Campo pendiente.
- **Compatibilidad de quelante** (DOTA/NOTA voluminoso degrada la afinidad de un
  ligando pequeño). "Existe ligando" ≠ "teranóstico-ready". Pendiente.
- **Dimensión 5** (proteína in-situ Gomez-Sanchez): rompe la dilución bulk;
  esqueleto listo (`dimension5_adrenal.py`), espera datos reales.
- **Dataset único** (GSE64957, microarray, 1 cohorte): falta replicar en ≥1
  dataset APA/ZG/ZF independiente para intentar TUMBAR las hipótesis.

## Correcciones a las revisiones externas
- Gemini interpretó "APA" como *Alternative Polyadenylation*. En ESTE proyecto
  **APA = Aldosterone-Producing Adenoma**. El punto válido (bulk RNA ≠ proteína/
  isoforma) se atiende con la Dimensión 5, sin reorientar el proyecto a 3'UTR.

## Qué se puede hacer aún (sin laboratorio)
Importar más datasets APA (`geo_apa --gse`, `import_apa`); integrar Dimensión 5 si
llegan los datos; documentar todo como hipótesis. Lo demás requiere LC-MS / tejido
APA / endocrinología adrenal / radioquímica.
