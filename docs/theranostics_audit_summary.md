# Auditoría adversarial CONN-CURE — resumen honesto (2026-06-07)

> Computational signal only — NOT biological validation. Hypothesis-generating,
> in silico, para revisión experta. No afirma cura ni produce protocolos wet-lab.

## Qué candidatos sobreviven y cuáles caen (datos reales: GTEx + UniProt + GSE64957)

Ventana = APA vs **max(ZG,ZF)** del MISMO estudio (GSE64957). Off-target = GTEx.
Localización = UniProt. Ligando = clase de evidencia real.

| Gen | log2FC APA/max(ZG,ZF) | ventana | superficie | off-target | ligando | Veredicto |
|---|---|---|---|---|---|---|
| **MC2R** | **+1.31** | STRONG | sí | limpio | literatura | **Mejor hipótesis de IMAGEN** (no PRIMARY: falta ligando clínico + internalización) |
| CYP11B2 | +2.14 | STRONG | NO (mito) | RED cortisol | clinical (metomidato) | Ruta silencing/intracelular; RED superficie/terapia |
| CXCR4 | +0.13 | débil | sí | RED adrenal | clinical (Pentixafor) | Comparador diagnóstico; RED terapéutico |
| KCNJ5 | +0.33 | débil | sí | varía | scaffold | Driver, no blanco selectivo |
| ATP1A1 | +0.41 | débil | sí | RED ubicuo | scaffold | Driver ubicuo |
| CACNA1D | −0.15 | NO | sí | — | scaffold | **Cae**: sin ventana vs ZG/ZF (era falso GREEN de GTEx bulk) |
| AGTR1 / NCAM1 | −0.67 / −0.61 | NO | sí | — | scaffold/conc. | Mayor en adrenal normal → RED targeting |
| GIPR / HTR4 / LHCGR | ~0 (low) | débil | sí | — | lit/scaffold | **subtype/patient-specific**, no universal |

**Resultado: 0 candidatos PRIMARY universales.** Honesto: ningún blanco tiene a
la vez ventana fuerte + ligando clínico + seguridad + internalización demostrada.

## Barrera crítica por ruta
| Ruta | Barrera |
|---|---|
| Peptide-HLA | Presentación natural NO demostrada; la mayoría de predichos no se detectan (Arie) → AMBER hasta MS |
| Teranóstica/Imaging | Ventana APA vs ZG/ZF: casi todo lo alto en APA también alto en cortex normal |
| Delivery/misil | Falta dominio extracelular + internalización + ligando real → nunca GREEN |
| Silencing | Bajar aldosterona sin dañar adrenal normal/cortisol |

## Qué evidencia rescataría cada candidato
- **MC2R**: ligando con `measured_binding`/`clinical_tracer` + evidencia de
  internalización + confirmar contraste en cohorte independiente.
- **CYP11B2**: queda como silencing/intracelular; rescate solo vía delivery
  selectivo que no afecte CYP11B1/cortisol (muy exigente).
- **GIPR/HTR4/LHCGR**: dataset APA estratificado por subtipo/paciente que muestre
  sobreexpresión en un subgrupo.
- **Peptide-HLA**: inmunopeptidómica MS directa en APA (untargeted → targeted).

## Qué se puede hacer aún COMPUTACIONALMENTE
- Importar más datasets APA vs ZG/ZF (`geo_apa --gse ...`, `import_apa`).
- Cross-check de presentación PREVIAMENTE observada (IEDB / HLA Ligand Atlas).
- Significancia estadística del diferencial (t-test/FDR) — pendiente.
- Gates explícitos de internalización / dominio extracelular (pendiente, con datos).

## Qué YA requiere laboratorio / colaborador
- Presentación natural péptido-HLA → **inmunopeptidómica MS + LC-MS de calidad +
  tejido APA + HLA tipado** (Arie Admon).
- Accesibilidad de epítopo extracelular / internalización de un blanco → ensayos.
- Cualquier afirmación terapéutica → wet-lab + endocrinología adrenal.

## 3–5 preguntas concretas para experto (LC-MS / endocrinología adrenal)
1. Para inmunopeptidoma APA untargeted inicial, ¿cantidad mínima de tejido?
2. ¿Sensibilidad esperable untargeted antes de pasar a targeted MS?
3. ¿HLA-tipado del mismo tejido imprescindible?
4. ¿Controles ZG/ZF normales recomendados como comparador?
5. (Teranóstica) ¿MC2R/ACTH-R tiene epítopo extracelular accesible e internaliza
   lo suficiente para imagen/entrega, o sirve solo como marcador?

## Estado de las PRUEBAS (1–12) del prompt adversarial
1 Peptide-HLA presentation gate ✓ · 2 ventana APA vs ZG/ZF (max) ✓ ·
3 estados por modalidad ✓ · 4 superficie real (excluye mito/ER) ✓ ·
5 ligand_evidence_class ✓ · 6 delivery sin internalización ≠ GREEN ✓ (regla;
campos explícitos pendientes) · 7 subtype-specific ✓ · 8 tabla ZG/ZF + decisión ✓ ·
9 doc feedback Arie ✓ · 10 reporte honesto + disclaimer ✓ · 11 tests/compileall/
smoke ✓ (37 tests) · 12 este resumen ✓.
