# Peptido-HLA — Guard de gasto (no quemar plata en células T sin presentación)

> Señal in silico. NO cura, NO tratamiento, NO validado, NO lab-ready. Los péptidos
> son HIPÓTESIS computacionales. Este documento existe para EVITAR gastar plata de
> wet-lab en el orden equivocado.

## Candidatos (neoantígenos de mutaciones driver de APA)
FLAMAVDNL (CACNA1D I750M), GVLSGEFLK (CACNA1D S410L), CPEGIILRL (KCNJ5 L168R),
RWIGAILCF (ATP1A1 L104R), SIETETTIEY (KCNJ5 G151E), ... Estado: **AMBER** (presentación
natural NO probada).

## La regla de oro: binding predicho ≠ presentación natural
Un péptido puede tener buen score de unión a HLA *in silico* y **nunca** ser procesado
ni presentado en la superficie de la célula real. **La mayoría de los péptidos
predichos NO se detectan** en ensayos reales. Por eso, gastar en células T antes de
probar presentación es, estadísticamente, **plata probablemente perdida**.

## Orden de gasto OBLIGATORIO (cheapest-first)
1. **Tipado HLA** del tejido/donante (barato; sin esto nada aplica).
2. **Inmunopeptidómica por espectrometría de masas (MS)** del tejido APA: ¿el péptido
   aparece **realmente** presentado en HLA de las células APA? Primero buscar MS
   **pública** de APA; si no hay, MS dirigida.
3. **Solo si la MS DETECTA el péptido** en HLA de APA → recién ahí ensayos de células T
   (ELISpot de IFN-γ; tetrámeros después, son más caros y solo prueban unión).

## STOP / criterios de MUERTE (no gastar más)
- **MUERE** si la MS **no detecta** el péptido en el HLA de tejido APA → no se presenta;
  cualquier gasto en células T sería perdido.
- **NO gastar en ELISpot / tetrámeros / cualquier ensayo de células T** mientras la
  presentación natural NO esté probada por MS.
- **Riesgo de autoinmunidad (reactividad cruzada):** estos neoantígenos derivan de
  mutación **puntual** → difieren del péptido *self* wild-type en **1 residuo (≈8/9
  idéntico)**, justo el escenario de alto riesgo de reactividad cruzada. Regla:
  - Mapear contra **todo el proteoma humano (UniProt)**, no solo adrenal.
  - Exigir suficiente diferencia en **posiciones de contacto TCR** vs el wild-type.
  - El propio ELISpot (cuando se justifique) debe comparar **neoantígeno vs wild-type**
    por separado: respuesta a ambos = reactividad cruzada (descarta).

## Por qué esto contradice (a propósito) "arranca con ELISpot"
Un consejo razonable fue "arranca el wet-lab con ELISpot". Es válido como test
funcional, pero el guard de **gasto** es más estricto: **probar presentación (MS)
antes** de pagar ensayos de células T. Si hay MS pública o tejido disponible, ese es
el primer dólar bien gastado; el ELISpot viene después.

## Lista de gasto BLOQUEADO (explícito) hasta probar presentación por MS
- ❌ **No ELISpot.**
- ❌ **No tetrámeros.**
- ❌ **No ningún ensayo de células T.**
- ❌ **No panel de síntesis de péptidos para trabajo de células T** (peptide synthesis panel).
- ✅ Primero: **tipado HLA + inmunopeptidómica MS** (o búsqueda de inmunopeptidoma APA público).
- ☠️ Si la MS **no detecta** el péptido en el HLA de APA → **el candidato MUERE.**
- ⚠️ **Binding predicho NO es presentación natural.** lab_ready=False.
