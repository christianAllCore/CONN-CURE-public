# CONSTRUCTOR CONCEPTUAL DE SUSTANCIAS

> Constructor conceptual in silico. No disena moleculas fabricables, no emite SMILES, secuencias, dosis ni sintesis. Solo ordena arquetipos, deudas de evidencia y criterios STOP/GO para revision experta.

Generado: 2026-06-20T17:00:14

## Guardrail de salida

- `emits_structures`: false
- `emits_smiles`: false
- `emits_sequences`: false
- `emits_synthesis`: false
- `emits_dose`: false
- `changes_core_pipeline`: false
- `relaxes_gates`: false

## Top 3 para revision

### HTR4 + activacion local por luz (htr4_photo_local_activation)
- **Strategy:** C
- **Status:** AMBER_REVIEW
- **Target vector:** HTR4
- **Clase:** Ligando HTR4 periferico unido de forma no accionable a una clase fotoactiva inerte hasta activacion local.
- **STOP/GO:** AMBER: la mejor arquitectura abstracta si se exige control externo, pero muere si no hay acceso local seguro o contraste APA vs adrenal normal.
- **Pregunta barata:** IHC/autoradiografia o ensayo de union no accionable para confirmar que HTR4 en APA supera al fondo adrenal y tejidos criticos.

### HTR4 periferico hidrofiliado (htr4_polar_peripheral_binder)
- **Strategy:** B
- **Status:** AMBER_LOW
- **Target vector:** HTR4
- **Clase:** Clase de ligando HTR4 con alta polaridad/carga/bulto para excluir SNC; sin estructura, afinidad ni receta.
- **STOP/GO:** AMBER-LOW: util como eje de descarte, no como salida lista. Muere si corazon/rinon no quedan protegidos por evidencia externa.
- **Pregunta barata:** Comparar HTR4 por IHC/proteina en APA vs atrio, rinon y adrenal normal.

### Entrada esteroidogenica SR-B1 como compuerta (srb1_steroidogenic_uptake_gate)
- **Strategy:** D
- **Status:** AMBER_LOW
- **Target vector:** SR-B1 + APA steroidogenic context
- **Clase:** Arquetipo lipido/esterol-mimetico abstracto para preguntar si la entrada esteroidogenica puede enriquecer una sustancia en APA.
- **STOP/GO:** RED/AMBER: solo avanza si un dato externo muestra enriquecimiento APA sobre tejidos esteroidogenicos normales.
- **Pregunta barata:** Revisar SR-B1/proteina y captacion lipidica en APA vs adrenal normal e higado.


## Matriz completa

| id | strategy | status | constructible_now | lab_ready |
|---|---|---|---:|---:|
| htr4_photo_local_activation | C | AMBER_REVIEW | False | False |
| htr4_polar_peripheral_binder | B | AMBER_LOW | False | False |
| srb1_steroidogenic_uptake_gate | D | AMBER_LOW | False | False |
| cyp11b2_dual_key_prodrug | A | RED_BLOCKED | False | False |

## Siguiente accion

Revisar los 3 arquetipos AMBER contra evidencia externa: IHC/proteina HTR4, contraste APA vs adrenal normal y bloqueo corazon/SNC/rinon.