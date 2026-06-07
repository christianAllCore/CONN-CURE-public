# Discovery expansion — candidatos a falsar, NO lab-ready

> Modo: **DISCOVERY_EXPANSION_ONLY**. Esta salida amplia la busqueda exploratoria, pero mantiene el filtro final duro.

## Estado duro que NO se cambia

- **Candidatos seguros / lab-ready: 0**.
- **NO cambia el scoring**.
- **NO convierte AMBER/RED en GREEN**.
- **NO toca `multiagente_conn/`**.
- **NO usa unknown como yes** y tampoco unknown como no.

## Objetivo

Encontrar nuevas hipotesis a falsar sin bajar la seguridad del proyecto. La salida sirve para decidir que revisar, no para declarar ganadores.

## Regla de oro

**Filtro final = duro. Busqueda exploratoria = amplia. Aprobacion = ninguna sin evidencia externa.**

---

## 1. MS-testable peptide-HLA hypotheses

**Pregunta:** que hipotesis peptido-HLA merecen revision MS sin exponer secuencias en documentos publicos?

| Item | Decision conservadora | Siguiente evidencia | Falsador principal |
|---|---|---|---|
| Panel corto no confidencial | Mantener como AMBER/testable, no lab-ready | LC-MS/MS inmunopeptidomica en APA + HLA tipado | No deteccion reproducible de pMHC compatible |
| Secuencias/scores/ranking | Mantener fuera del documento publico | Compartir solo bajo NDA o colaboracion formal | Riesgo IP/confidencialidad o mala interpretacion |

---

## 2. Diagnostic / localization hypotheses

**Pregunta:** que blancos podrian ayudar a localizar APA sin asumir accion dirigida?

| Item | Decision conservadora | Siguiente evidencia | Falsador principal |
|---|---|---|---|
| MC2R y comparadores de fondo adrenal | Solo diagnostico/localizacion AMBER; no intervencion | Contraste tumor/fondo real + ligando no agonista | Fondo adrenal normal alto |
| GIPR / HTR4 / LHCGR | Explorar por subtipo, no universalizar | Proteina in situ por subtipo + segundo dataset | Dependencia estrecha de subtipo o fondo normal |
| CXCR4 / comparadores publicados | Usar como referencia, no como prueba del pipeline | Revision literatura + contraste real | Senal normal dominante |

---

## 3. Surfaceome / protein-in-situ hypotheses pending evidence

**Pregunta:** que genes merecen revision manual de superficie/proteina antes de descartarlos o elevarlos?

| HPA flag | Genes | Lectura correcta |
|---|---|---|
| yes | ATP1A1, LHCGR, NCAM1 | superficie HPA explicita; requiere ventana APA/adrenal normal + proteina in situ |
| unknown | CXCR4, HTR4, KCNJ5, MC2R | unknown HPA: NO es no-superficie; requiere UniProt/HPA manual/IHC |
| no | AGTR1, CACNA1D, CYP11B2, DLK1, GIPR | otra localizacion HPA; no tratar como superficie sin evidencia nueva |

**Accion:** revisar manualmente UniProt/HPA/literatura para unknowns. No elevar a candidato sin proteina in situ y ventana APA/adrenal normal.

---

## 4. Second-dataset APA replication hypotheses

**Pregunta:** que senales sobreviven fuera del dataset actual?

| Accion | Decision conservadora | Falsador principal |
|---|---|---|
| Importar otro dataset APA/ZG/ZF | Mantener como P1 antes de surfaceome ampliado | Senal no replica o cambia de direccion |
| Comparar APA vs adrenal normal/zonal | No usar bulk como proteina final | Dilucion zonal o fondo normal alto |

---

## 5. Manual unknown-resolution hypotheses

**Pregunta:** que unknowns valen una revision humana antes de cerrar la puerta?

| Entrada | Salida esperada | Regla |
|---|---|---|
| HPA unknown | yes/no/unknown refinado por fuente manual | unknown no aprueba ni descarta |
| UniProt subcellular | localizacion revisada | citar fuente en notas internas |
| IHC/proteina in situ | evidencia zonal | solo con dato real, no inferido |

---

## Comando para regenerar

```bat
python -m branches.theranostics.discovery_expansion
```

## Frase oficial

> No hay candidatos lab-ready. Si hay hipotesis priorizadas a falsar, separadas por MS, localizacion, surfaceome/proteina in situ, segundo dataset y revision manual de unknowns.

## Que NO hacer

- No suavizar el filtro final para fabricar resultados.
- No mezclar diagnostico/localizacion con accion dirigida.
- No exponer secuencias/scores/ranking en documentos publicos.
- No usar RNA como proteina definitiva.
- No tratar HPA unknown como superficie confirmada.
