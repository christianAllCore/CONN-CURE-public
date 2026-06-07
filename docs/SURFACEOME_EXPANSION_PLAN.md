# Plan de expansión surfaceome / GPCR / transportadores — CONN-CURE

> Este documento no declara leads. Define dónde buscar y cómo intentar destruir cada hipótesis.

## Por qué hace falta

Los 12 genes semilla fueron útiles para falsación inicial, pero el candidato seguro puede estar fuera de esa lista.
La expansión debe priorizar categorías que tengan posibilidad real de imagen, delivery o co-blanco para silenciamiento.

## Reglas duras

- No hay PRIMARY sin ventana APA vs ZG/ZF.
- No hay delivery GREEN sin internalización.
- No hay silencing de CYP11B2 sin co-blanco de superficie.
- No hay terapia con ligando agonista.
- No hay ablación con crossfire peligroso.
- mRNA no basta: Dimensión 5 debe validar proteína/in situ.

## Prioridades

| Gen/panel | Categoría | Racional | Perfil deseado | Riesgo principal | Filtros requeridos | Prioridad |
|---|---|---|---|---|---|---|
| GPCR_ADRENAL_PANEL | category_panel | Los GPCRs pueden tener ligandos y trazadores; algunos subtipos APA pueden expresar receptores aberrantes. | alto en APA/subtipo, bajo en ZG/ZF y órganos críticos, ligando antagonista/neutro | agonismo funcional, esteroidogénesis, expresión en adrenal normal | functional_class != agonist; normal_adrenal low; protein/IHC; second dataset | P0 |
| SLC_TRANSPORTER_PANEL | category_panel | Transportadores pueden permitir entrada selectiva o imaging; buscar SLCs enriquecidos en APA. | surface/plasma membrane, APA alto, ZG/ZF bajo, órgano crítico bajo | expresión en riñón/hígado/intestino; baja especificidad | GTEx vital low; HPA/UniProt surface; APA-vs-ZGZF log2FC >= 1.0 | P0 |
| INTERNALIZING_RECEPTOR_PANEL | category_panel | Delivery/silencing requiere internalización, no solo superficie. | receptor surface + internalization evidence + ligand neutral/antagonist | sin internalización no hay delivery; off-target sistémico | internalization evidence; ligand measured_binding/clinical_tracer; no agonist | P0 |
| CYP11B2_POSITIVE_COTARGET_PANEL | AND_logic_panel | CYP11B2 es firma funcional pero no puerta de entrada; buscar co-blanco de superficie de células CYP11B2+. | surface marker alto en CYP11B2+ APA y bajo en ZG/ZF | si el co-blanco no existe, silenciamiento selectivo no es viable | Dimensión 5: cyp11b2_pos_fraction + surface protein + normal background | P0 |
| MC2R | known_seed_to_falsify | Hipótesis diagnóstica AMBER; debe ser atacada con segundo dataset e IHC. | APA protein high, ZG/ZF low, ligand antagonist/neutral | ACTH-R con fondo adrenal alto y agonismo | no agonist; background absolute not high; protein/IHC; second dataset | P1 |
| GIPR | subtype_specific | Receptor aberrante en subgrupos; no universal. | subtipo APA con proteína alta y ligando no agonista | agonismo y baja cobertura de cohorte | subtype stratification; functional_class not agonist; protein validation | P2 |
| HTR4 | subtype_specific | Ruta serotonérgica posible en subtipos; explorar solo con estratificación. | subtipo APA alto, bajo normal adrenal, ligando antagonista/neutro | expresión fuera de adrenal y ligandos funcionales | GTEx/HPA; subtype; ligand functional neutrality | P2 |
| LHCGR | subtype_specific | Posible receptor aberrante hormonal; no universal. | subtipo alto y bajo órganos críticos con ligando seguro | agonismo hormonal y expresión gonadal | functional_class not agonist; organ safety; subtype evidence | P2 |
| CXCR4 | diagnostic_comparator | Comparador por ligando clínico; no lead terapéutico por background. | solo benchmark diagnóstico si contraste tumor/fondo es medible | adrenal normal y expresión inmune/hematopoyética | contrast real; no therapeutic claim | P3 |

## Siguiente paso computacional

1. Buscar dataset APA/ZG/ZF adicional.
2. Extraer genes de superficie/GPCR/SLC/internalizing receptors.
3. Cruzar contra GTEx/HPA/UniProt.
4. Aplicar gates actuales.
5. Enviar solo sobrevivientes AMBER a Dimensión 5.
