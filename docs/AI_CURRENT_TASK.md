# AI_CURRENT_TASK.md - Donde te quedaste exactamente

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): auditoria fina HPA/paquetes + ZIP (P0)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

Auditoria fina (GPT) + empaquetado (Gemini). No se toco core ni scoring.
- `fetch_hpa.py`: corregido el lenguaje (es localizacion subcelular + RNA, NO IHC
  completa). NUEVO `plasma_membrane_flag()` honesto: yes/no/UNKNOWN (unknown NO
  implica 'no superficie'). Constante `HPA_API_DISCLAIMER`. main_api reporta
  yes + unknown por separado.
- `packages.py` + PRESENTABLE_PACKAGES.md: Paquete 1 agrega NDA/colaboracion para
  lista a nivel de candidato; Paquete 2 suaviza "3/12" -> "plasma-membrana
  EXPLICITA en 3/12; varios UNKNOWN, requieren UniProt/HPA manual/IHC"; Paquete 3
  refuerza "solo localizacion/contraste, NO entrega/ablacion/silenciamiento/
  intervencion". Texto limpio de palabras prohibidas (test lo valida).
- 4 tests nuevos: hpa_unknown_is_not_no, hpa_crosscheck_does_not_claim_ihc,
  packages_mentions_confidential_annex_for_ms, packages_no_therapeutic_claims.
- `empaquetar.py` (ya existia, lo ajuste): EXCLUYE multiagente_conn (core con
  narrativa de cura) y data/ caches. Genera dist/CONN_CURE_PA_GUI_AUDIT_2026-06-07.zip
  (190 archivos, sin .env/secretos, con hpa_crosscheck + PRESENTABLE_PACKAGES).

Verificacion: py_compile OK; `pytest tests -q` 60 OK; smoke OK 8; ZIP verificado
(multiagente_conn=False, .env=False, hpa_crosscheck=True, PRESENTABLE=True).

Reglas #11,#12,#13 vigentes. multiagente_conn intacto.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): 3 paquetes presentables + HPA por API

**Modo:** `AI_MODE = CLAUDE_SOLO`.

Reencuadre (directiva GPT): dejar de forzar "candidato seguro" -> 3 paquetes
presentables a laboratorio.
- NUEVO `branches/theranostics/packages.py` (re-ejecutable): genera
  `docs/PRESENTABLE_PACKAGES.md` con 3 paquetes (1 MS-inmunopeptidomica peptide-HLA;
  2 surfaceome/proteina in-situ; 3 diagnostico-primero), cada uno con pregunta/
  salida/estado/siguiente-evidencia + conteos en vivo. Paso en el Centro de
  Procesos de 'experimental_feasibility'.
- `fetch_hpa.py`: el bulk de HPA da 404; AGREGUE el camino por API por-gen
  (funciona) -> `examples/hpa_crosscheck.csv` (subcelular proteico + adrenal RNA),
  SIN tocar real_targets/scoring. Hallazgo: solo 3/12 plasma-membrana a nivel
  proteina (ATP1A1/LHCGR/NCAM1); CACNA1D = nuclear membrane (no superficie);
  CYP11B2 = mitocondria. Paso 5 en teranostica.
- StatusStrip (GPT): "Candidatos seguros: 0 · Hipotesis presentables: si ·
  Falta: MS / IHC / 2o dataset / Dim 5". i18n ES+EN.
- Confirmado: config YA estricto (vital/adrenal medium=true). Gemini leyo un
  estado viejo del repo (GitHub desync). Gemini repitio el error APA=alternative
  polyadenylation -> NO se actuo (APA=Aldosterone-Producing Adenoma).

Verificacion: py_compile OK; `pytest tests -q` 56 OK; smoke OK 8; StatusStrip y
paso de paquetes verificados; fetch_hpa corrio en vivo (12 genes).

No se toco `multiagente_conn/` ni scoring. Reglas #11,#12,#13 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): AUDITORIA conservadora UX (anti-cura / anti-placebo)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

GRAVE corregido: el StatusStrip mostraba "Fase: La cura existe — en proceso de
aprobacion" (viene de `multiagente_conn/main.py:702`, PROTEGIDO). Solucion en capa
GUI (sin tocar el core):
- NUEVO `gui/conservative_language.py`: `phase_from_score()` (deriva la fase SOLO
  del score de madurez, lenguaje conservador, nunca cura/lab/pacientes) +
  `sanitize_text()` + `FORBIDDEN`.
- `status_strip.py`: score relabel a "Madurez (in silico): X/100"; agrega
  "Lab-ready: 0 · Evidencia experimental: pendiente"; la fase narrativa del
  pipeline se IGNORA y se reemplaza por la conservadora. i18n ES+EN nuevos keys
  (status_maturity/labready/evidence; status_phase -> "Estado:").
- ROUTE_EXEC_ALIASES = {imaging_tracers, targeted_delivery -> theranostics}:
  evita botones placebo; el Centro de Procesos usa los pasos del alias + aviso
  "Esta modalidad se RECALCULA dentro de 'Ruta teranostica'".
- `_route_state_label()`: rutas NO computacionales se ven como "compuerta ·
  evidencia externa" / "compuerta · revision experta" (no "no iniciada 0.0/100");
  computacional con datos pero 0 lab-ready -> "datos · sin lab-ready". Aplicado en
  los nodos del mapa (lista + carriles).

Tests (4 nuevos en test_ui_conservative_audit.py): exec_buttons_have_real_steps_or_alias,
no_cure_language_in_visible_ui, non_computational_routes_show_gate_not_zero_score,
status_strip_does_not_imply_experimental_success.

DEUDA TECNICA (task #7): los textos de `route_guidance.py` (ES) deberian migrar a
`i18n.py` (ES+EN) en el futuro; hoy viven inline por volumen. Documentado, no migrado.

Verificacion: py_compile OK; `pytest tests -q` 56 OK; smoke OK 8; check funcional
(StatusStrip conservador, alias imaging, nodo compuerta).

No se toco `multiagente_conn/` ni scoring. Reglas #11,#12,#13 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): FIX botones de ruta (layout robusto)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El usuario reporto que "se desaparecieron los botones" en la pantalla de ruta.
No reproducible en repro aislada NI en MainWindow real (12 route_btn items, dentro
del canvas). Causa probable: posicionamiento fragil (action bar fijo en `h-72`,
panel usando `ch-72`) que en ciertas alturas de ventana caia al borde/colision.
FIX en `_draw_route_screen` + `_draw_route_decision_panel`: barra de botones
ANCLADA al fondo (`action_y = max(icon_y+100, h-52)`), panel con `max_bottom`
para no colisionar nunca. Verificado: botones visibles dentro del canvas en
alturas 520/600/675/760. Existe rebind `<Configure>` -> `_draw()` (un render viejo
se corrige al redimensionar). pytest 52 OK, smoke OK.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): Mapa ACCIONABLE (route_guidance) + silenciamiento

**Modo:** `AI_MODE = CLAUDE_SOLO`.

UX patch: cada ruta es ahora ACCIONABLE (no callejon sin salida). NUEVO
`gui/route_guidance.py` con `ROUTE_GUIDANCE` (9 rutas) + `get_guidance()`. Campos:
titulo, etapa_actual, tipo_ruta, estado_visual, que_significa, que_falta,
por_que_importa, como_cumplirlo (lista), accion_segura, botones, has_computational_steps.

`gui/discovery_map_panel._open_process_center` integra la guia:
- Cabecera = titulo + etapa + tipo; briefing en consola con QUE SIGNIFICA / QUE
  FALTA / POR QUE IMPORTA / COMO CUMPLIRLO (numerado) / ACCION SEGURA.
- Botones de paso (si hay) + botones de GUIA (open_molecular_atlas/open_risk/
  open_outreach/open_checklist/mark_hypothesis_pending/back_to_map) con dispatcher.
- Rutas SIN pasos (universal_targets, apa_normal_safety_gate, experimental_
  feasibility) ya NO abren vacio: muestran compuerta + checklist + accion segura.
- Iconos PNG en botones.

Silenciamiento: ahora tiene pasos (recalcula motor teranostico) + nota (requiere
co-blanco de superficie). imaging_tracers/targeted_delivery con guia.

Lenguaje conservador (test lo verifica): sin cura/vacuna/tratamiento/terapia/
validado/probado.

Verificacion: `pytest tests -q` 52 OK (nuevo test_route_guidance, 4); py_compile OK;
smoke OK 8; check funcional: Filtro safety abre con guia+botones (no vacio),
teranostica con pasos+guia.

No se toco `multiagente_conn/` ni scoring. Reglas #11,#12,#13 vigentes.

PENDIENTE (operativo/datos, no codigo): empaquetar .gitignore+ZIP (P0 comite);
Dimension 5 datos reales; 2do dataset APA; consolidar menu nativo vs toolbar de
iconos (decision del usuario); responder a Arie.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): A ENDURECIDO (agonista/crossfire/densidad) + reporte honesto

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El comite (GPT+Gemini) aprobo A y pidio endurecerlo con fisica/farmacologia.
Implementados los gates concretos (additivo, sin tocar core):
- ACTIVACION FUNCIONAL: ligando AGONISTA (ACTH-analog/GIP/LH) -> delivery/
  silencing/ablation RED; imaging AMBER. (`functional_class` en ligand_finder + CSVs).
- CROSSFIRE fisico: ablation con beta de largo rango (Lu-177/Y-90) en organo
  milimetrico -> RED (Addison iatrogenico); solo alfa de corto rango (Ac-225).
- DENSIDAD: ya estaba (baja -> radioligando inviable).
- CO-BLANCO superficie para silencing intracelular: ya estaba.
- Peptido-HLA densidad pMHC baja -> high_avidity_only (presentation_gate).

Resultado: MC2R delivery/silencing/ablation = RED (agonista) + imaging AMBER
(fondo). 0 terapeuticos, 0 primarios, 8 excluidos. El motor purga falsos ganadores.

B (Dimension 5): esquema expandido (apa_subtype, peptide_ms_observed, hla_typing).
Plantilla via Centro de Procesos / CLI. Espera datos reales Gomez-Sanchez.

NUEVO `docs/NO_LAB_READY_CANDIDATES_REPORT.md` (reporte honesto: 0 lab-ready,
hipotesis diagnosticas, barreras registradas, correccion del error de Gemini
"APA=alternative polyadenylation" -> aqui APA=Aldosterone-Producing Adenoma).

REGISTRADAS pero NO bloqueadas (faltan datos): shedding de membrana, compatibilidad
de quelante, Dimension 5 real, multi-dataset. Documentadas en el reporte honesto.

Verificacion: `pytest tests -q` 45 OK (4 nuevos: agonista, crossfire, densidad,
co-blanco/dim5); compileall OK; smoke OK 8; status regenera.

No se toco `multiagente_conn/` ni composite_scorer. Reglas #11,#12,#13 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): A (validador modalidad duro) + B (Dimension 5)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

Implementadas ambas opciones del comité (A y B). Additivo, sin tocar core.

A) Validador de modalidad (`scorer.modality_statuses` + columnas):
- Fondo absoluto alto -> imagen NO GREEN (usa normal_adrenal_level_effective).
- `target_density` baja -> imagen AMBER, delivery/ablacion RED (radioligando
  necesita alta densidad).
- Silenciamiento intracelular requiere `surface_cotarget` (LNP) -> sin el = RED.
- Peptido-HLA: `presentation_gate` marca densidad baja (pMHC) -> high_avidity_only
  (TCR/biespecifico/CAR), NO molecula pequena.

B) Dimension 5 (`dimension5_adrenal.py` + plantilla + importador): proteina
in-situ por zona (Gomez-Sanchez) rompe la dilucion bulk. Si in_situ_available,
el motor usa glomerulosa_protein como fondo real. Paso en el Centro de Procesos
(theranostics #5: crear plantilla). Espera datos reales.

Nuevas columnas opcionales en TARGET_COLUMNS: surface_cotarget, target_density,
glomerulosa_protein, cyp11b2_pos_fraction, in_situ_available. target_discovery
calcula normal_adrenal_level_effective (in-situ > bulk).

Verificacion: `pytest tests -q` 43 OK (6 nuevos A+B); compileall OK; smoke OK 8.
Regla #13 en AI_DECISIONS.

PENDIENTE: datos reales Gomez-Sanchez (Dim 5); multi-dataset APA; sync Drive/ZIP;
responder a Arie. No se toco `multiagente_conn/`. Reglas #11,#12,#13 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): iconos Material PNG + fix falso-ganador MC2R (fondo absoluto)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

(1) Iconos: el usuario insistio 3 veces que se veian horribles. Reescrito
`generate_icons.py` a estilo MATERIAL (tile redondeado de color + glifo blanco)
con supersampling 4x + LANCZOS -> 11 PNG limpios. El toolbar y el Centro de
Procesos los cargan por nombre (sin cambio de codigo).

(2) Punto cientifico del comite (Gemini/GPT) - MC2R falso-ganador: era el
receptor de ACTH, ALTO en toda la corteza sana (ZF) -> toda la glandula se
"enciende", sin contraste para un tumor pequeno. El motor lo coronaba por el
DIFERENCIAL ignorando el FONDO ABSOLUTO. FIX en `scorer.modality_statuses`:
imaging NO puede ser GREEN si `normal_adrenal_level` absoluto es high
(high_background). Ahora MC2R imaging=AMBER (readiness MEDIUM), 0 GREEN imaging,
0 primary. Honesto.

(3) Boton peptide_hla renombrado: "Re-agregar metricas locales (composite) - NO
re-corre el pipeline core" (critica del 'boton placebo').

Verificacion: `pytest tests -q` 37 OK; smoke OK 8; status regenera; MC2R imaging
AMBER confirmado.

PENDIENTE (comite, NO hecho - decision del usuario A/B):
- (A) Validador de modalidad mas duro: penalizar CYP11B2 silencing por falta de
  co-blanco de superficie (LNP->higado); penalizar peptide-HLA por densidad baja
  (<100-1000 copias/cel -> solo modalidades de alta avidez TCR/biespecifico/CAR,
  no teranostica de molecula pequena).
- (B) Estructura de Dimension 5 (Gomez-Sanchez: proteina in-situ / CYP11B2+
  fraction) para romper la dilucion bulk (causa raiz que infla falsos ganadores).
- Operativo (usuario): sincronizar Drive / ZIP fechado; excluir __pycache__/.pytest_cache.
- Multi-dataset APA (GSE64957 es 1 cohorte microarray) via geo_apa --gse/import_apa.

No se toco `multiagente_conn/` ni composite_scorer. Reglas #11, #12 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): peptide-HLA con pasos reales + iconos PNG en Centro de Procesos + estricto

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El usuario corrigio (con razon): peptide-HLA SI tiene pasos computacionales = el
PIPELINE BASE del inicio (MHCflurry, NetMHCpan, NetCHOP/TAP, BLAST, IEDB, AlphaFold
pMHC) + Risk Calibration; yo lo habia marcado "sin pasos". Tambien: faltaban iconos
en el Centro de Procesos. Y el comite (GPT+Gemini) pidio defaults estrictos +
MANIFEST + histologia glomerulosa.

Cambios:
- `ROUTE_EXEC_STEPS` ahora dicts (kind module|script). peptide_hla tiene un paso
  REAL: re-agregar Risk Calibration composite (script IP_REGISTROS/_TOOLS/
  risk_calibration/composite_scorer.py, stdlib, NO toca core). `ROUTE_EXEC_NOTE`
  por ruta explica que el binding/proc/estructura es el pipeline base (ya corrio,
  por eso hay candidatos) y que solo falta inmunopeptidomica MS = lab.
- Centro de Procesos: soporta scripts con cwd; botones con ICONOS PNG a color
  (run/download/lab/report/refresh, generados por Pillow); fallback emoji.
- `generate_icons.py` ahora produce 11 PNG (6 nav + 5 proceso).
- Defaults ESTRICTOS (config.json + config.py): vital/adrenal medium -> RED
  (consenso comite; reversible con tune). El gate diferencial sigue siendo el
  camino principal para datos reales.
- NUEVO `docs/MANIFEST_THERANOSTICS.md` (auditable: comando/IO/red/fuente por modulo).

Verificacion: `pytest tests -q` 37 OK; py_compile OK; smoke OK 8; peptide_hla
Process Center con paso real + nota + 2 iconos PNG; composite_scorer resuelve.

No se toco `multiagente_conn/` ni secretos/composite logic. Reglas #11 y #12 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): toolbar con iconos PNG a color (Pillow)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El usuario pidio reemplazar los iconos emoji del toolbar por PNG a color reales.

Cambios:
- NUEVO `gui/assets/icons/generate_icons.py` (Pillow, re-ejecutable): genera 6
  PNG 30x30 (map/discovery/analysis/outreach/ip/help) con formas a color.
- `main_window._build_icon_toolbar`: ahora carga esos PNG via PIL.ImageTk como
  imagen de cada boton (compound="left"), con refs en `self._toolbar_icons` para
  que no se borren; fallback a emoji si falta Pillow o los PNG.
- Los PNG son reemplazables por arte propio manteniendo los nombres.

Nota: el MENU NATIVO sigue (tiene submenus que el toolbar no cubre); el toolbar
PNG es la navegacion visual principal. Para eliminar del todo el menu nativo
habria que portar todos los submenus a botones (pendiente opcional).

Verificacion: `pytest tests -q` 37 OK; py_compile OK; smoke OK 8, toolbar_icons=6.

No se toco `multiagente_conn/`. Reglas #11 y #12 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): "Que falta" dinamico + ES + exec en todas + toolbar color

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El usuario corrio los pasos (Centro de Procesos OK) pero: (1) "Que falta" seguia
igual e ilogico, (2) seguia en ingles, (3) queria exec en todas las ventanas +
boton de reporte HTML, (4) menus siguen ASCII.

Cambios:
- "Que falta"/"Accion" DINAMICO y en ESPANOL (`report.analyze`): tras correr los
  pasos dice "Pasos computacionales COMPLETOS... 0 primarios porque ventana/
  ligando/internalizacion... lo que falta ya NO es computacional, es validacion
  experimental". Antes era texto fijo en ingles.
- Traducidos al espanol: peptide_hla (status_builder), Firma APA
  (immunopeptidomics differential_signature + report). El codigo crudo
  DATA_GAP_... ya no se muestra (texto humano).
- `_augment_immunopeptidome_signature` ahora re-ejecuta el report (textos al dia).
- Boton "▶ Ejecutar pasos" en TODAS las rutas (rutas sin pasos -> mensaje
  "requiere laboratorio/experto"). Nuevo boton "📄 Abrir reporte (HTML)" en el
  Centro de Procesos (ROUTE_REPORT_HTML; os.startfile/webbrowser).
- NUEVO toolbar de ICONOS A COLOR bajo la barra de control
  (`main_window._build_icon_toolbar`): Mapa/Descubrimiento/Analisis/Outreach/IP/
  Ayuda como tk.Button con emoji a color (los menus NATIVOS de Tk en Windows
  salen monocromos; es limitacion de Tk, no de Python).

Verificacion: `pytest tests -q` 37 OK; py_compile OK; smoke OK 8; status regenera;
3 rutas (theranostics/peptide_hla/firma APA) muestran "Que falta" en espanol.

No se toco `multiagente_conn/`. Reglas #11 y #12 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): rutas EJECUTABLES en GUI (Centro de Procesos)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El usuario reporto que las sub-ventanas de ruta eran SOLO informativas (decian
"que falta" pero sin boton para ejecutarlo). La idea: que el USUARIO corra la
ruta computacional desde la interfaz, no que Claude procese todo por CLI.

NUEVO en `gui/discovery_map_panel.py`:
- `ROUTE_EXEC_STEPS`: pasos computacionales por ruta (theranostics: fetch_gtex,
  fetch_uniprot, geo_apa, report; apa_immunopeptidome_signature: report).
- Boton "▶ Ejecutar pasos" en la pantalla de ruta (cuando hay pasos).
- `_open_process_center(route_id)`: Toplevel con botones de paso (iconos EMOJI a
  COLOR), corre `python -m <modulo>` como subprocess en HILO, salida en vivo en un
  Text, sin congelar la GUI (queue + after-poll). Boton "Actualizar mapa" incluido.
- `_draw_route_action_bar` ahora es dinamico (3-4 botones); `_draw_route_button`
  soporta modo "exec".

Asi el usuario: abre ruta -> "Ejecutar pasos" -> corre cada paso -> ve salida ->
"Actualizar mapa" -> re-valida. No depende de que Claude corra por CLI.

Verificacion: `pytest tests -q` 37 OK; compileall/smoke OK; prueba funcional con
Tk real: abre Process Center, ejecuta paso 'report', transmite y termina exit 0
-> PROCESS_CENTER_OK.

Sobre iconos del MENUBAR: es limitacion de Tk en Windows (la BARRA de menu
renderiza monocromo; no es que Python "no de mas"). Los iconos a COLOR si
funcionan en botones (tk.Button con Segoe UI Emoji) -> por eso el Centro de
Procesos ya los tiene. Pendiente opcional: barra de iconos a color bajo el menubar.

No se toco `multiagente_conn/`. Reglas #11 y #12 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): auditoria adversarial + feedback Arie (Peptide-HLA gate)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El usuario recibio correo del experto Arie Admon (inmunopeptidomica): tumoral es
factible (untargeted->targeted MS), pero la MAYORIA de peptidos HLA predichos NO
se detectan; blocker = acceso a buen LC-MS. Implementada la auditoria adversarial
(PRUEBA 1-12 del prompt GPT). Todo additivo, NO se toco multiagente_conn ni
composite_scorer ni IP_REGISTROS.

NUEVO:
- `branches/peptide_hla/presentation_gate.py` (PRUEBA 1): peptide-HLA NO GREEN sin
  presentacion natural por MS; predictores=AMBER; self/wildtype/adrenal=RED.
  Campos: natural_presentation_status, immunopeptidomics_required,
  targeted_ms_possible, untargeted_ms_first_recommended, hla_typed_apa_required,
  tissue_feasibility, expert_feedback_arie_registered.
- `tests/test_peptide_hla_presentation.py` (5 tests).
- `docs/expert_feedback_arie_immunopeptidomics.md` (PRUEBA 9).
- `docs/theranostics_audit_summary.md` (PRUEBA 12: sobrevivientes/caidos/barreras/
  preguntas a experto/computacional vs lab).
MOD:
- `dynamic_map/status_builder.py`: ruta peptide_hla anotada con campos de
  presentacion (route_presentation_fields) -> 'unproven', Arie registrado.
- `branches/theranostics/geo_apa.py`: CSV curado con zg_log2, zf_log2,
  window_decision, reason (PRUEBA 8). Ventana sigue max(ZG,ZF).
- `docs/AI_DECISIONS.md`: regla #12 (Peptide-HLA AMBER hasta presentacion natural).

Resultado real (datos GTEx+UniProt+GSE64957): 0 PRIMARY universales.
- STRONG_WINDOW solo MC2R (+1.31) y CYP11B2 (+2.14).
- MC2R = mejor hipotesis de IMAGEN (superficie, off-target limpio) pero NO primary
  (ligando literatura, internalizacion sin verificar).
- CYP11B2 strong window pero mito + cortisol -> silencing/RED.
- CXCR4 ligando clinico pero ventana debil + adrenal -> comparador dx.
- CACNA1D log2FC -0.15 -> NO_WINDOW (cae; era falso GREEN de GTEx bulk).
- GIPR/HTR4/LHCGR subtype/patient-specific.
- Peptide-HLA: AMBER hasta MS (presentacion no demostrada).

Verificacion: `pytest tests -q` 37 OK; compileall OK; status regenera; smoke OK 8.

Pendiente humano: responder a Arie (borrador en respuesta de Claude). Pendiente
tecnico no bloqueante: campos explicitos internalizacion/dominio extracelular;
significancia estadistica del diferencial; mas datasets APA.

No se toco `multiagente_conn/`. Reglas #11 y #12 vigentes.

---

## ULTIMO UPDATE: 2026-06-07 - Claude (CLAUDE_SOLO): Teranostica - auditoria (modalidad + max(ZG,ZF) + ligand evidence)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

Implementado el consenso de 3 auditorias (GPT x2 + Gemini). Todo re-ejecutable.

Cambios:
- Ventana diferencial ahora vs **max(ZG,ZF)** (no promedio) en `geo_apa.py`
  (mas estricto: el blanco debe superar la zona normal mas expresada).
- `scorer.py` reescrito: NO hay un solo GREEN. Separa safety_color (off-target),
  window_status (contraste), imaging/delivery/silencing/ablation_status,
  theranostic_readiness (LOW/MED/HIGH), coverage (subtype vs cohort), ligand_evidence.
  Reglas: delivery/ablation NUNCA GREEN (falta internalizacion); solo
  clinical_tracer/measured_binding empujan a PRIMARY.
- `ligand_finder.py`: clase de evidencia de ligando (clinical_tracer >
  measured_binding > literature_ligand > scaffold_only > conceptual). Pentixafor
  y metomidato = clinical_tracer; resto literatura/scaffold/conceptual.
- `report.py`: columnas nuevas por modalidad; PRIMARY estricto (imaging GREEN +
  off-target no RED + ligando fuerte + fold>=0.5); orden por readiness.
- DISCLAIMER: GREEN = passed filters, NOT lab-ready/validated.
- TARGET_COLUMNS + apa_vs_normal_log2; config diff_window_high/red.

Resultado real (max(ZG,ZF)): 0 primarios / 5 reserva / 7 excluidos.
- MC2R: readiness MEDIUM, fold +1.31, imaging GREEN, off-target GREEN, pero
  ligando literatura (no clinico) e internalizacion sin verificar -> NO primary.
  Es el mejor HIPOTESIS, no candidato listo.
- CACNA1D: fold -0.15 -> imaging RED, LOW (ya NO el falso GREEN de GTEx bulk;
  data-driven, como exigian las auditorias).
- CYP11B2 (+2.14) y CXCR4 clinical_tracer pero RED por cortisol / adrenal normal.
- GIPR/HTR4/LHCGR -> coverage subtype/patient-specific.
Titular honesto: NO hay candidato primario universal; MC2R es el mejor hipotesis
de imagen; la barrera (ventana APA vs ZG/ZF) quedo cuantificada.

Verificacion: `pytest tests -q` 32 OK; smoke `SMOKE_OK tabs=8`; status regenera.

Pendiente (mejora futura, NO bloqueante): gates explicitos de internalizacion /
dominio extracelular con datos reales; significancia estadistica del diferencial;
mas datasets APA (import_apa/geo_apa con otro GSE).

No se toco `multiagente_conn/`. Regla #11 vigente.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): Teranostica - ventana DIFERENCIAL (ZG/ZF) + interfaz geo_apa

**Modo:** `AI_MODE = CLAUDE_SOLO`.

Respondiendo critica de GPT-Sonnet (acertada) + pedido del usuario de usar ZG/ZF
como adrenal normal y dejar todo en interfaz re-ejecutable.

NUEVO `branches/theranostics/geo_apa.py` (re-ejecutable, con cache en data/):
`python -m branches.theranostics.geo_apa [--no-download] [--gse .. --gpl ..]`.
Reemplaza el script temporal. Mapea genes->sondas GPL10739 (cache JSON), baja
GSE64957 (cache gz), clasifica 14 APA vs 41 ZG/ZF, calcula apa_expression,
normal_adrenal_expression (de ZG/ZF, MISMO tejido) y el diferencial
apa_vs_normal_log2; actualiza real_targets.csv + examples/apa_geo_GSE64957.csv.

CAMBIO CIENTIFICO CLAVE (la "muralla" de GPT): la ventana adrenal ya NO es
ausencia absoluta sino CONTRASTE diferencial. Nuevo gate en safety.py: si hay
`apa_vs_normal_log2`, GREEN si fold>=1, AMBER si 0<fold<1, RED si fold<=0; si no,
cae al absoluto. Nueva columna en TARGET_COLUMNS, parseo en target_discovery,
config diff_window_high/red.

Resultado real (creible/honesto): 1 primario, 5 reserva, 6 excluidos.
- MC2R 74.8 GREEN (fold +2.12, superficie, sin off-target) = top diagnostico.
- CACNA1D -> AMBER (fold +0.22) = exactamente lo que pedia GPT, pero POR DATOS.
- CYP11B2 RED (fold +2.71 gran contraste PERO gate CYP11B1/cortisol + mito->silencing).
- AGTR1/GIPR RED (fold<=0, sin contraste). CXCR4/ATP1A1/NCAM1 RED por vital/contraste.

GREEN labeling reforzado (DISCLAIMER): "GREEN = passed computational filters,
NOT lab-ready, NOT validated; window = differential contrast".

Verificacion: `pytest tests -q` 31 OK (nuevo test gate diferencial); compileall OK;
smoke `SMOKE_OK tabs=8`; status regenera (geo_apa corrido con red real).

GPT - que se implemento YA: ventana=diferencial (#1), CACNA1D->AMBER data-driven
(#3), GREEN!=lab-ready (#8), todo re-ejecutable. Pendiente recomendado:
ranking dx vs tx separado (#4), gate internalizacion p/ delivery (#5), epitope
accessibility (#6), APA subtype coverage (#7), strict-mode default opcional (#2,
ya disponible via `tune --strict-vital on --strict-adrenal on`).

No se toco `multiagente_conn/`. Regla #11 vigente.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): Teranostica - DATOS 100% REALES (GTEx + UniProt + GSE64957)

**Modo:** `AI_MODE = CLAUDE_SOLO`.

Se cerro el ultimo hueco: lado APA con dataset REAL de GEO. Ahora los 3 lados del
motor teranostico usan datos reales:
- Tejido/seguridad: GTEx (fetch_gtex).
- Subcelular/surfaceome: UniProt (fetch_uniprot).
- Enriquecimiento APA: GSE64957 (microarray APA vs zona glomerulosa/fasciculata).

GSE64957 curado a mano (script temporal, ya borrado): se mapearon los 12 genes a
sondas GPL10739 (via gene_assignment, ambos espacios de ID por robustez), se
clasificaron 14 muestras APA vs 41 normal (ZG/ZF), se calculo expresion APA y
percentil -> nivel. Artefacto guardado:
`branches/theranostics/examples/apa_geo_gse64957.csv` (con apa_log2, normal_log2,
fold y provenance). Cargado con `import_apa` a real_targets.csv.

Validacion biologica (confianza en el pipeline): CYP11B2 +2.71 log2 en APA
(firma textbook de aldosterona sintasa), MC2R +2.12, KCNJ5 +0.86. GPCR aberrantes
(GIPR/HTR4/LHCGR) bajos en promedio (expresion aberrante es paciente-especifica).

Cartera final (real): CACNA1D 89.6 GREEN (top diagnostico, CAVEAT: GTEx bulk
puede subestimar adrenal normal glomerulosa); MC2R/AGTR1 AMBER (alto en adrenal
normal medium); CXCR4 RED (alto en APA Y en adrenal normal = limitacion real
Pentixafor, confirmada por GTEx+GSE64957); CYP11B2 RED->silencing (mito + CYP11B1);
ATP1A1/KCNJ5 RED (ubicuos). Mapa: theranostics readiness 89.6, 2 prim / 6 excl.

Verificacion: `pytest tests -q` 30 OK; smoke `SMOKE_OK tabs=8`; status regenera.
GTEx+UniProt+GEO corridos con red real en la maquina del usuario.

Caveat principal restante: GTEx es bulk (no glomerulosa) -> verdes como CACNA1D a
verificar en zona glomerulosa especifica. Para refinar: usar ZG/ZF de GSE64957
como comparador "adrenal normal" en vez de GTEx whole-gland (pendiente opcional).

No se toco `multiagente_conn/`. Regla #11 vigente.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): Teranostica - subcelular real via UniProt (HPA bulk caido) + fix surfaceome

**Modo:** `AI_MODE = CLAUDE_SOLO`.

Al intentar correr fetch_hpa de verdad: los .tsv.zip de HPA dan 404 (HPA
reorganizo descargas) y su API por gen trae subcelular vacio para receptores.
PIVOTE a UniProt (fuente autoritativa de localizacion, REST estable sin key).

NUEVO `branches/theranostics/fetch_uniprot.py`: consulta UniProt por gen y
actualiza `subcellular_location` (mejora surfaceome). CORRIDO DE VERDAD: 12/12
genes. CYP11B2 -> "Mitochondrion inner membrane"; resto Cell membrane/Membrane.

BUG encontrado y arreglado: `is_surface_accessible` trataba cualquier "membrane"
como superficie -> CYP11B2 (mito) salia superficie por error. Ahora excluye
membranas intracelulares (mitochond/ER/golgi/nucle/lysosom/...). CYP11B2 queda
correctamente NO-superficie -> ruta silencing. Test agregado.

`fetch_hpa.py`: ahora avisa que HPA bulk esta caido y recomienda fetch_uniprot +
fetch_gtex (no queda como comando muerto silencioso).

Estado de datos REALES en real_targets.csv:
- Tejido/seguridad: GTEx (real, corrido). Subcelular: UniProt (real, corrido).
- Lado APA (enriquecimiento): aun literatura hasta correr import_apa con dataset.
- Mapa: theranostics readiness 89.6 (CACNA1D/GIPR GREEN con caveat bulk;
  CXCR4 RED por adrenal normal alto; CYP11B2 silencing).

Verificacion: `pytest tests -q` 30 OK; compileall OK; smoke `SMOKE_OK tabs=8`;
status regenera; UniProt+GTEx corridos con red real.

Comandos vigentes:
- `python -m branches.theranostics.fetch_gtex`      (tejido/seguridad - HECHO)
- `python -m branches.theranostics.fetch_uniprot`   (subcelular - HECHO)
- `python -m branches.theranostics.tune ...`        (umbrales/estrictez)
- `python -m branches.theranostics.import_apa <csv>`(lado APA real - PENDIENTE dataset)
- `fetch_hpa` queda como fallback (HPA bulk 404).

No se toco `multiagente_conn/`. Regla #11 vigente.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): Teranostica - 3 interfaces (HPA / tune / APA) + GTEx real corrido

**Modo:** `AI_MODE = CLAUDE_SOLO`.

NUEVO: GTEx se descargo y corrio DE VERDAD en la maquina del usuario (7MB,
12/12 genes). real_targets.csv ahora tiene safety real de GTEx. Resultado: CXCR4
paso a RED (alto en adrenal normal = limitacion real conocida de Pentixafor);
CACNA1D/GIPR GREEN (con caveat: GTEx es bulk, no glomerulosa; lado APA aun
literatura). Mapa: theranostics readiness 89.6, 2 primarios / 6 excluidos.

3 interfaces ejecutables agregadas (branches/theranostics/):
1) `python -m branches.theranostics.fetch_hpa` -> HPA: localizacion subcelular
   real + niveles proteina (IHC) en tejido normal. Escribe real_targets.csv.
2) `python -m branches.theranostics.tune [--tpm a,b,c] [--strict-vital on]
   [--strict-adrenal on] [--reset]` -> edita config.json (umbrales + estrictez).
   Nuevos `config.py`/`config.json`; importador y safety leen de ahi.
3) `python -m branches.theranostics.import_apa <apa.csv>` -> carga expresion
   APA-vs-normal real al lado de enriquecimiento (cierra el hueco "APA=literatura").
   `--geo GSE...` baja series_matrix (opt-in). Plantilla:
   examples/apa_expression_template.csv. Manifiesto GEO en GEO_GUIDANCE.

Robustez importador: multi-columna por organo + nivel MAX (peor) p/ safety;
unknown->AMBER. Precedencia del mapa: real_targets.csv > semilla > sintetico.

Verificacion:
- GTEx real corrido OK; `pytest tests -q` 29 OK (4 nuevos: tune/strict, fetch_hpa
  parse, import_apa). compileall OK; smoke `SMOKE_OK tabs=8`.
- HPA/APA NO se corrieron con red aqui (pesados / dataset propio); probados
  offline con zips/CSV falsos. URLs validadas en ENDPOINTS.

Caveats abiertos (comunicados al usuario):
- GTEx bulk != glomerulosa -> posibles verdes optimistas (CACNA1D).
- Lado APA aun literatura hasta correr import_apa con dataset real.
- Umbrales TPM provisionales (tunables con `tune`).

No se toco `multiagente_conn/`. Regla #11 vigente.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): Teranostica - fetch_gtex (1 comando) + importador robusto

**Modo:** `AI_MODE = CLAUDE_SOLO`.

El usuario pidio LAS DOS opciones de descarga (opt-in + script automatico).

Cambios:
- NUEVO `branches/theranostics/fetch_gtex.py`: UN comando que baja GTEx v8
  (TPM medianos .gct.gz, opt-in enable=True), parsea el .gct quedandose SOLO con
  los genes de la semilla, importa (rellena safety) y regenera la cartera real.
  `python -m branches.theranostics.fetch_gtex` (o `--no-download` si ya esta el
  archivo). Si la red esta bloqueada, imprime el URL para bajar manual.
- `atlas_importer.py` robustecido para GTEx real: detecta MULTIPLES columnas por
  organo (varias 'Heart - ...'/'Brain - ...') y toma el nivel MAXIMO (peor) =
  honesto para safety. cns ya no usa 'cortex' (evita colision 'Kidney - Cortex').
- `report.run_default_analysis()` precedencia: `examples/real_targets.csv`
  (post-GTEx) > semilla literatura > sintetico. Asi tras fetch_gtex el mapa usa
  datos reales solo (sin tocar nada mas).

Verificacion:
- `pytest tests -q` 25 OK (3 nuevos: parse_gct, gzip, end-to-end import sin red).
- compileall OK; smoke `SMOKE_OK tabs=8`; status_builder regenera.
- fetch_gtex probado SIN red con .gct falso (parser + gzip + import + max-level).

Flujo real ahora (1 paso): `python -m branches.theranostics.fetch_gtex` ->
luego "Actualizar mapa". El archivo GTEx real NO se descargo aqui (offline);
el URL canonico GTEx v8 esta en `atlas_importer.ENDPOINTS`.

No se toco `multiagente_conn/`.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): Teranostica - importador HPA/GTEx + semilla literatura

**Modo:** `AI_MODE = CLAUDE_SOLO`. Continuacion del motor teranostico.

El usuario pidio LAS DOS cosas: (1) importador de datos reales y (2) semilla de
literatura; y pregunto si hay API para descargar/cargar.

Cambios (todos en `branches/theranostics/` + 1 edit en `dynamic_map/`):
- HONESTIDAD: `target_discovery.py` + `safety.py` ahora distinguen "unknown" de
  "none/low". Si la expresion en adrenal normal u organos vitales NO esta
  declarada -> gate AMBER ("falta verificar"), NUNCA verde. Asi la semilla de
  literatura no produce GREEN falsos.
- NUEVO `atlas_importer.py`: convierte un export real HPA/GTEx (matriz gen x
  tejido) a las columnas del motor (numeric->level por umbrales TPM/nTPM,
  auto-deteccion de columnas adrenal/heart/kidney/liver/brain). Incluye
  `ENDPOINTS` (HPA/GTEx/UniProt/ChEMBL/BindingDB) y `fetch(enable=False)`:
  descarga OPT-IN, offline por defecto, sin secretos.
- NUEVO `examples/literature_seed_targets.csv` + `literature_seed_ligands.csv`:
  12 blancos reales APA/CYP11B2 marcados LITERATURE/UNVERIFIED (CXCR4/Pentixafor,
  CYP11B2/metomidate, MC2R, AGTR1, HTR4, GIPR, LHCGR, DLK1, ATP1A1, CACNA1D,
  KCNJ5, NCAM1). Lado APA de literatura; lado safety en "unknown" -> AMBER.
- `report.py`: `run_literature_seed_analysis()`, `run_default_analysis()`
  (prefiere semilla), CLI `python -m branches.theranostics.report [synthetic|seed|default]`.
- `dynamic_map/status_builder.py`: el mapa ahora corre la SEMILLA por defecto
  (mas realista). "Actualizar mapa" re-ejecuta el motor.

Resultado del run sobre la semilla (realista/honesto):
- 12 blancos, 0 primarios, 8 amber, 4 red. Mejor = CXCR4 (79.8 AMBER, bloqueado
  por "adrenal normal no verificada"). ATP1A1/CACNA1D/KCNJ5/CYP11B2 = RED.
  CYP11B2 -> silencing (intracelular). En el mapa: theranostics DATA_AVAILABLE,
  readiness 79.8.

Verificacion:
- run seed OK; `python -m dynamic_map.status_builder` OK.
- `pytest tests -q` 22 OK (5 nuevos: importer + seed + unknown->amber).
- compileall OK; smoke app `SMOKE_OK tabs=8`.

Backup: `backups/light_patch_backup_20260606_theranostics_engine/` (status_builder previo).

Flujo para datos reales (siguiente paso del usuario):
1. Descargar matriz GTEx/HPA (ver `atlas_importer.ENDPOINTS`).
2. `from branches.theranostics.atlas_importer import import_targets` ->
   `import_targets(seed_csv, gtex_csv, out_csv)`.
3. Apuntar `analyze(out_csv, ligands_csv)` o reemplazar los CSV de examples.
4. "Actualizar mapa" / `python -m branches.theranostics.report`.

No se toco `multiagente_conn/`. Regla #11 en AI_DECISIONS sigue vigente.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): MOTOR TERANOSTICO construido (branches/theranostics)

**Modo aplicado:** `docs/AI_CONTROL.md` indica `AI_MODE = CLAUDE_SOLO`.

El usuario pidio ampliar la rama teranostica (descubrir blanco de superficie ->
ligando -> imagen/entrega/silenciamiento). Verifique el estado real: la carpeta
`branches/theranostics/` SOLO tenia `__init__.py` (cascaron). La infra `_common`
y `dynamic_map` ya estaban listas. Construi el motor completo (additivo, NO toque
`multiagente_conn/`), espejo de `branches/immunopeptidomics_atlas/`.

NUEVOS archivos en `branches/theranostics/`:
- `data_sources.py` - manifiesto metadata-only (HPA, GTEx, UniProt, BindingDB,
  ChEMBL, PDB, AlphaFold3/Boltz, AutoDock/DiffDock, NCBI/OpenAI/Anthropic). Sin
  descargas, sin secretos.
- `target_discovery.py` - carga blancos + filtro surfaceome + enriquecimiento APA.
- `ligand_finder.py` - ligandos por blanco + modalidad + radio-marcaje (Tc99m/F18
  > Ga68 para LATAM).
- `safety.py` - gates teranosticos (ventana adrenal normal, CYP11B1/cortisol,
  organos vitales, accesibilidad superficie) usando `_common.safety_gate_base`.
- `scorer.py` - sub-scores + composite 0-100 DIAGNOSTICO-PRIMERO + modalidad.
- `report.py` - orquesta, escribe JSON/CSV/HTML, `build_branch_status()`, __main__.
- `examples/synthetic_targets.csv`, `examples/synthetic_ligands.csv` (sinteticos).
- `__init__.py` con docstring.

CABLEADO al mapa (1 archivo existente tocado, zona permitida):
- `dynamic_map/status_builder.py`: nuevo `_augment_theranostics()` + llamada en
  `_build_route_block` para route_id "theranostics" (read-only del summary).

Resultado del run sintetico (`python -m branches.theranostics.report`):
- 6 blancos -> ranking: TGT001 92.8 GREEN (imaging+targeted_delivery),
  TGT006 84.6 GREEN (nanobody), TGT005 RED (cortisol/CYP11B1), TGT004 RED
  (corazon), TGT003 RED (sin ventana adrenal normal), TGT002 AMBER (CYP11B2
  mitocondrial -> silencing).
- En el mapa la ruta "theranostics" pasa a DATA_AVAILABLE, readiness 92.8,
  2 primarios / 1 reserva / 3 excluidos.

Verificacion:
- `python -m branches.theranostics.report` OK.
- `python -m dynamic_map.status_builder` OK; ruta theranostics DATA_AVAILABLE.
- `python -m pytest tests -q` OK, 17 tests (5 nuevos en test_theranostics_branch.py).
- `compileall` OK. Smoke app `SMOKE_OK tabs=8`.

Backup: `backups/light_patch_backup_20260606_theranostics_engine/` (status_builder.py).

Decision tecnica permanente registrada en AI_DECISIONS.md regla #11
(diagnostico-primero, offline, sin payloads accionables, tunable por
`scorer.COMPOSITE_WEIGHTS`).

No se toco `multiagente_conn/`.

PENDIENTE / proximos pasos seguros:
- Importar tablas reales (HPA/GTEx surface + BindingDB/ChEMBL) en lugar de los
  CSV sinteticos -> mismo motor, datos reales.
- Si el usuario prefiere nanobody-first o terapia-primero: ajustar pesos en
  `scorer.COMPOSITE_WEIGHTS` / `REVERSIBILITY_BY_MODALITY`.
- Opcional: cablear tambien imaging_tracers / targeted_delivery / functional_
  silencing a sub-vistas del mismo motor (hoy solo "theranostics" consume datos).
- Pendientes UX previos (menus emoji a color, iconos de colores en toda la app)
  siguen sin decidir (limitacion Tk en barra de menu).

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): legibilidad (tooltips/ruta) + fix "Actualizar mapa"

**Modo aplicado:** `docs/AI_CONTROL.md` indica `AI_MODE = CLAUDE_SOLO`.

El usuario mando 12 puntos de feedback con capturas. Esta tanda cubre los
arreglos concretos/seguros (todo en `gui/discovery_map_panel.py`):

1. Tooltips (hover-card) ahora se ADAPTAN al texto: se mide el body con
   `bbox` y la caja crece en alto; ya no recorta. Fuente 8->9, titulo 11 con
   divisor, mas ancho (wrap 360).
2. Formato de tooltips: secciones con doble salto de linea; el bloqueo
   `DATA_GAP_..._` se humaniza (guiones bajos -> espacios) para que lea/envuelva.
3. 2a fila de iconos del mapa: `row_gap` ahora se calcula con el espacio
   disponible (`bottom_limit - 104 - icon_top`, entre 150 y 232) -> baja mas
   cuando hay altura, sin pisar leyenda. Test de no-solape sigue OK.
4. Pantalla PROCESO DE RUTA: burbuja del score mas ancha (r72->r80) para que
   entre "47.6/100"; numeros/letras mas grandes (score 18->20, pasos: circulo
   22->24, num 10->12, label 10->11, detalle 8->9).
5. Panel DECISION DE LA RUTA: altura adaptable (120-176 segun ventana), fuente
   8->9, limite de texto 120->200 (menos "..."), bloqueo humanizado.
6. Boton "Actualizar mapa": SI funcionaba (reconstruye dynamic_status.json) pero
   redibujaba lo mismo => parecia inerte. Ahora `refresh_from_builder()` retorna
   bool y se muestra un toast "Mapa actualizado" (nuevo metodo `_toast`).

Verificacion (Tk funciona aqui, 8.6.10):
- Script Tk real: hover adapta (largo 293px vs corto 98px) sin recorte;
  ruta humaniza "DATA GAP APA" y ya muestra "anonymized" (antes cortado);
  toast aparece y se auto-borra -> ALL_READABILITY_CHECKS_OK.
- Smoke app: `SMOKE_OK tabs=8`. `pytest tests -q` 12 OK. `py_compile` OK.

Backup: `backups/light_patch_backup_20260606_route_readability_pass/`

PENDIENTE (consultado al usuario, NO implementado aun):
- Menus superiores tipo emoji a color: limitacion Tk en Windows (la BARRA de
  menu suele renderizar monocromo; los desplegables e iconos de botones si
  toman color). Decision de enfoque pendiente.
- "Faltan iconos de colores en toda la app": falta alcance.
- Enriquecer pantallas de ruta con "como avanzar / como ponerla en verde":
  falta decision de alcance.

NOTA de diseno (para responder dudas del usuario):
- El mapa es un ESPEJO del estado del pipeline, no un wizard. Una ruta esta
  "verde/con datos" cuando su modulo produjo candidatos+evidencia con safety
  aceptable (lo arma `dynamic_map/status_builder.py`). Rutas conceptuales
  (Silenciamiento, Theranostic/Ruta, Entrega) apuntan a "experts" a proposito:
  dependen de revision experta y aun no tienen datos -> quedan grises.

No se toco `multiagente_conn/`.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): fix freeze por bucle de hover en el mapa

**Modo aplicado:** `docs/AI_CONTROL.md` indica `AI_MODE = CLAUDE_SOLO`.

El usuario reporto que en la pantalla el puntero titilaba (mano <-> flecha) en
cualquier lugar y la aplicacion se congelaba al mover el mouse.

Causa raiz (bug latente, agravado por iconos mas grandes):
el hover-card del Canvas se dibujaba ENCIMA del puntero; eso disparaba el
`<Leave>` de la ruta, que ocultaba la tarjeta SINCRONICAMENTE; al desaparecer,
el puntero volvia a estar sobre la ruta -> `<Enter>` -> mostraba la tarjeta ->
bucle infinito de eventos -> cuelgue. El tag `hover_card` no tenia binding
propio para "absorber" el hover.

Arreglo (central, en `gui/discovery_map_panel.py`, sin tocar los 9 bindings):
- `_hide_hover_card()` ahora DIFIERE el borrado con `canvas.after(60, ...)`
  (`_do_hide_hover_card`) en vez de borrar al instante.
- Nuevos helpers `_do_hide_hover_card()` y `_cancel_hide_hover()`; estado
  `_hover_after`, `_hover_target` en `__init__`.
- `_show_hover_card()`: cancela cualquier hide pendiente, tiene guard de
  re-entrada (no recrea si ya esta la misma tarjeta) y, al final, BINDEA el tag
  `hover_card`: `<Enter>` cancela el hide (la tarjeta se mantiene mientras el
  puntero esta sobre ella), `<Leave>` programa el hide.
- Resultado: cuando la tarjeta tapa el puntero, el `<Enter>` de la tarjeta
  cancela el hide diferido -> punto fijo estable, sin bucle.

Verificacion (Tk SI funciona en este entorno ahora: 8.6.10):
- Script con Tk real simulando la secuencia que congelaba:
  STATIONARY card_present=True do_hide_count=0; REENTRY no recrea;
  LEAVE oculta tras el delay; STRESS 40 rafagas sin runaway -> ALL_HOVER_CHECKS_OK.
- Smoke oficial: `MainWindow` levanta y dibuja, `SMOKE_OK tabs=8`.
- `python -m pytest tests -q` OK, 12 tests. `py_compile` OK.

Backup:
`backups/light_patch_backup_20260606_fix_hover_freeze/`

No se toco `multiagente_conn/`.

Siguiente paso seguro:
abrir `INICIAR_GUI.bat` y confirmar que el puntero ya no titila ni se congela al
pasar por los iconos del mapa; el tooltip debe aparecer y mantenerse, y
desaparecer al salir.

NOTA para futuras IAs: el bloqueo Tcl/Tk (`init.tcl`) que tenian las sesiones
previas ya NO aplica en este entorno; el smoke Tk completo corre bien.
NO volver a ocultar el hover-card de forma sincronica en `<Leave>`.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): ampliar iconos/letras del flujo y separarlos

**Modo aplicado:** `docs/AI_CONTROL.md` indica `AI_MODE = CLAUDE_SOLO`.

Tras dejar el mapa limpio (entrada siguiente), el usuario pidio ampliar un poco
los iconos/imagenes/letras y separarlos mas para que no se traslapen.

Cambios aplicados por Claude (solo `gui/discovery_map_panel.py` + test):
- Etapas superiores: circulo r19->r23, numero font 9->11, etiqueta font 8->10
  (en y_flow+36), sublabel font 7->8 (en y_flow+56).
- Iconos de ruta: circulo r34->r40, `icon_size` 46-62 -> 54-74, punto de estado
  reubicado al borde del circulo mas grande, titulo font 8->9 (cy+54),
  subtitulo font 7->8 (cy+73), linea estado/score font 7->8 (cy+91).
- Separacion: `lane_width` 112-190 -> 126-210 (`step_gap*0.76`->`*0.82`),
  `icon_top` +104/96 -> +124/118, `row_gap` 150/136 -> 164/150.
- Lineas de dependencia y hover-card reubicados al nuevo tamano.
- Leyenda de estados: punto 10->12, font 7->8, paso 104->116.
- `tests/test_gui_design_contract.py`: la huella de no-solape de cada ruta pasa
  de `y-40..y+94` a `y-44..y+104` para reflejar el contenido mas grande.

Verificacion:
- `python -m py_compile gui\discovery_map_panel.py tests\test_gui_design_contract.py` OK.
- `python -m pytest tests -q` OK, 12 tests (incluye no-solape del flujo en 4 tamanos).
- Chequeo geometrico headless: gap etiqueta-etapa->icono 14-20 px; fondo de la
  ultima fila 443-459 px, entra en ventanas 470/573/590/760; leyenda no se pisa.

Backup:
`backups/light_patch_backup_20260606_enlarge_flow_icons_text/`

No se toco `multiagente_conn/`.

Siguiente paso seguro:
abrir `INICIAR_GUI.bat` y confirmar visualmente el nuevo tamano. Si en la fuente
real de Windows algun titulo de ruta envuelve a 2 lineas, subir un poco
`lane_width` o bajar 1 pt el font del titulo en `_draw_flow_route_icon`.

---

## ULTIMO UPDATE: 2026-06-06 - Claude (CLAUDE_SOLO): quitar titulo FLUJO APA v2 + GUIA VISUAL del mapa

**Modo aplicado:** `docs/AI_CONTROL.md` indica `AI_MODE = CLAUDE_SOLO`.
Codex se quedo sin tokens; Claude retoma como agente activo.

El usuario marco en rojo, sobre la captura del mapa, dos bloques y pidio
"QUITAR ESTO":
1. Titulo superior izquierdo `FLUJO APA v2` + subtitulo de flujo + linea
   "Solo senal in silico...".
2. Panel superior derecho `GUIA VISUAL - usa el mapa sin saber los menus`
   con los 4 pasos.
Luego confirmo tambien quitar el mensaje inferior "Selecciona un icono...".

Cambios aplicados por Claude:
- `gui/discovery_map_panel.py`:
  - `_draw_clean_flow_map()` ya no dibuja el titulo `FLUJO APA v2`, ni su
    subtitulo, ni la linea "Solo senal in silico...".
  - Se elimino el metodo `_draw_visual_guide()` y su llamada (panel GUIA VISUAL).
  - Se elimino el mensaje inferior "Selecciona un icono...".
  - Se elimino la constante `GUIDE_STEPS` (sin uso tras quitar la guia).
  - El diagrama de flujo se subio (`y_flow` 120/124 -> 72/76 en
    `_draw_clean_flow_map` y `_flow_route_layout`) para ocupar el espacio
    liberado. Es una traslacion uniforme: no cambia separaciones ni solapes.
- `tests/test_gui_design_contract.py`:
  - El contrato que EXIGIA la guia visual ahora exige lo contrario:
    `FLUJO APA v2` y `_draw_visual_guide` NO deben volver al mapa.
- Parche previo roto retirado (decision del usuario en esta sesion):
  - `ui_cleanup.py` tenia un SyntaxError (ruta `...\ui_cleanup.py` dentro de un
    docstring no-raw -> se interpretaba `\u` como escape unicode). Nunca corrio:
    el `try/except` del entrypoint lo ignoraba en silencio. Por eso el usuario
    seguia viendo los elementos. Se ELIMINO el archivo.
  - `CONN_CURE_GUI.py`: se quito la funcion `_activar_limpieza_visual` y su
    llamada en `main()`; docstring actualizado.

Verificacion:
- `python -m py_compile gui\discovery_map_panel.py CONN_CURE_GUI.py tests\test_gui_design_contract.py` OK.
- `python -m pytest tests -q` OK, 12 tests.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.
- Sin referencias a `ui_cleanup` salvo una nota en el docstring del entrypoint.

Backup:
`backups/light_patch_backup_20260606_remove_flow_title_visual_guide/`
(incluye discovery_map_panel.py, test_gui_design_contract.py, CONN_CURE_GUI.py
y copia del ui_cleanup.py eliminado).

No se toco `multiagente_conn/`.

Siguiente paso seguro:
abrir la GUI con `INICIAR_GUI.bat` y confirmar visualmente que el mapa ya no
muestra titulo, guia ni mensaje inferior, y que el flujo queda centrado sin
hueco grande arriba. El smoke Tk sigue bloqueado por el entorno local
(`init.tcl`); validacion automatica via tests estaticos/geometricos.

Para Codex cuando vuelva: el usuario debe poner `AI_MODE = SYNC_ONLY` para que
Codex se ponga al dia. IMPORTANTE: `ui_cleanup.py` ya no existe; NO reintroducir
el parche en runtime. La limpieza visual se hace en el origen, en
`gui/discovery_map_panel.py`.

---

## ULTIMO UPDATE: 2026-06-06 - Guia visual dentro del mapa

**Modo aplicado:** `AI_CONTROL.md` indica `AI_MODE = CODEX_SOLO`.

El usuario compartio referencias visuales tipo infografia y aclaro que depender
de menus hace el software poco entendible para alguien no experto. La prioridad
pasa a ser que el mapa guie el uso del programa sin obligar al usuario a conocer
la estructura interna.

Cambios aplicados por Codex:
- `gui/discovery_map_panel.py`:
  - Agrega panel `GUIA VISUAL - usa el mapa sin saber los menus`.
  - La guia explica el flujo de uso:
    1. leer el flujo;
    2. pasar el mouse para resumen;
    3. hacer click en una ruta;
    4. usar el boton recomendado.
  - Agrega leyenda de estados cuando hay altura suficiente.
  - Cambia nombres de rutas para lenguaje mas claro:
    `Blancos comunes`, `Filtro safety`, `Peptido-HLA paso base`,
    `Firma APA despues de HLA`.
  - Refuerza que `Firma APA` depende primero de `Peptido-HLA + atlas`.
- `tests/test_gui_design_contract.py`:
  - Contrato para que exista la guia visual y no se vuelva a depender solo de
    menus.
  - Contrato para nombres de rutas mas claros y dependencias.

Verificacion:
- `python -m py_compile gui\discovery_map_panel.py tests\test_gui_design_contract.py` OK.
- `python -m pytest tests\test_gui_design_contract.py -q` OK, 8 tests.
- `python -m pytest tests -q` OK, 12 tests.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.

Backup:
`backups/light_patch_backup_20260606_guided_visual_map/`

No se toco `multiagente_conn/`.

---

## ULTIMO UPDATE: 2026-06-06 - Menus agrupados + hover explicativo en mapa

**Modo aplicado:** `AI_CONTROL.md` indica `AI_MODE = CODEX_SOLO`.

El usuario aclaro que los menus superiores seguian haciendo ruido porque
mostraban encabezados planos/deshabilitados. Tambien pidio que el mapa explique
cada elemento al pasar el mouse y que se quite el medallon central que parecia
adrenal/tejido y distraia del camino.

Cambios aplicados por Codex:
- `gui/main_window.py`:
  - Agrega helper `_new_menu()` con fuente `Segoe UI Emoji`.
  - Agrega helper `_add_menu_group()`.
  - `Ejecucion`, `Analisis`, `Validacion inmunologica` y `Seguridad` ahora
    usan cascadas desplegables por grupo.
  - `Validacion inmunologica` ya no usa encabezados planos deshabilitados:
    `Asistente Maestro`, `Binding`, `Inmunogenicidad`, `Evidencia`,
    `Seguridad`, `Cobertura`, `Estructura`, `Modelos`, `Pipeline` son
    submenus reales.
- `gui/discovery_map_panel.py`:
  - Quita el medallon APA/adrenal del mapa principal.
  - Agrega dependencias visuales discretas:
    `Peptido-HLA -> Firma APA`, `Localizacion -> Entrega`,
    `Blancos APA -> APA vs adrenal`.
  - Agrega hover-card para etapas y rutas:
    explica que es, que se hizo, que falta, dependencia y accion.
  - `Firma APA` queda explicitamente descrita como dependiente de
    `Peptido-HLA + atlas`: primero candidatos, luego firma diferencial.
- `tests/test_gui_design_contract.py`:
  - Nuevo contrato para menus agrupados.
  - Contrato para hover y dependencias del mapa.
  - Contrato para que no vuelva el medallon central al mapa principal.

Verificacion:
- `python -m pytest tests\test_gui_design_contract.py -q` OK, 8 tests.
- `python -m pytest tests -q` OK, 12 tests.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.

Backup:
`backups/light_patch_backup_20260606_grouped_menus_hover_map/`

No se toco `multiagente_conn/`.

---

## ULTIMO UPDATE: 2026-06-06 - Pantallas de ruta accionables + no solape de textos

**Modo aplicado:** `AI_CONTROL.md` indica `AI_MODE = CODEX_SOLO`.

El usuario reporto que al hacer click en una ruta parecia que "solo sale una
imagen" y no quedaba claro que hacer. Tambien marco textos montados en el flujo
principal y contenido cortado hacia el borde derecho.

Cambios aplicados por Codex:
- `gui/discovery_map_panel.py`:
  - El mapa principal ahora calcula layout con `_flow_route_layout()` para
    separar icono/texto/estado de cada ruta.
  - En alturas compactas ya no dibuja el medallon APA central encima de las
    rutas; evita solape visual.
  - La pantalla de ruta fue reemplazada por una vista accionable:
    - flujo Entrada -> Evidencia -> Bloqueo -> Salida;
    - panel `DECISION DE LA RUTA` con significado, bloqueo y accion segura;
    - botones reales: abrir modulo recomendado, actualizar mapa, volver al
      flujo.
  - Las rutas navegan a modulos existentes del GUI (`analysis`, `risk`,
    `experts`) segun la rama.
- `tests/test_gui_design_contract.py`:
  - Nuevo contrato para detectar solapes de etiquetas en el flujo principal.
  - Nuevo contrato para impedir que la pantalla de ruta vuelva a ser
    decorativa/densa sin acciones.

Verificacion:
- `python -m py_compile gui\discovery_map_panel.py tests\test_gui_design_contract.py` OK.
- `python -m pytest tests\test_gui_design_contract.py -q` OK, 7 tests.
- `python -m pytest tests -q` OK, 11 tests.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.

Backup:
`backups/light_patch_backup_20260606_route_action_screens/`

No se toco `multiagente_conn/`.

---

## ULTIMO UPDATE: 2026-06-06 - Submenus movidos al menubar superior

**Modo aplicado:** `AI_CONTROL.md` indica `AI_MODE = CODEX_SOLO`.

El usuario aclaro que los submenus no debian aparecer como cajones dentro de
las pantallas: debian observarse en el menu superior de la aplicacion.

Cambios aplicados por Codex:
- `gui/main_window.py`:
  - Nuevo menu superior `Navegacion`.
  - Desplegables por etapa: Mapa, Inicio, Setup, Descubrimiento, Analisis,
    Outreach, IP y Ayuda.
  - Tercer nivel tambien queda arriba: `Como funciona` tiene Tour/Flujo/
    Botones/Innovacion/Prompt/Visual; `Expertos` tiene Tracker/Models/Roadmap.
- `gui/drawer_notebook.py`:
  - Agrega `navigation_visible=False` para mantener notebooks ocultos sin
    pintar rail/cajon/botones dentro del contenido.
- `gui/etapa_wrapper.py`, `gui/discovery_explainer_panel.py`,
  `gui/experts_panel.py`:
  - Los submenus internos quedan invisibles; el contenido ocupa el espacio.
- `gui/i18n.py`:
  - Agrega `menu_navigation` ES/EN.
- `tests/test_gui_design_contract.py`:
  - Contrato para evitar volver a submenus laterales visibles y asegurar
    navegacion por menubar.

Verificacion:
- `python -m py_compile gui\drawer_notebook.py gui\etapa_wrapper.py gui\discovery_explainer_panel.py gui\experts_panel.py gui\main_window.py gui\i18n.py tests\test_gui_design_contract.py` OK.
- `python -m pytest tests -q` OK, 10 tests.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.

Backup:
`backups/light_patch_backup_20260606_top_menubar_submenus/`

No se toco `multiagente_conn/`.

---

## ULTIMO UPDATE: 2026-06-06 - Codex retoma con AI_CONTROL + flujo APA simplificado

**Modo aplicado:** `AI_CONTROL.md` indica `AI_MODE = CODEX_SOLO`.

El usuario compartio revision de Gemini sobre dos frentes:
1. Agente 8 tiene riesgo de sobreclaim cientifico y falta criterio de
   inmunopeptidomica/HLA ligandome.
2. El Mapa APA v2 seguia pesado: cajas, botones internos, nombres en ingles,
   solapes y falta de flujo real.

Cambios aplicados por Codex:
- `gui/discovery_map_panel.py`:
  - Pantalla principal ahora es `FLUJO APA v2`.
  - Se eliminaron del infograma principal los botones internos, brujula,
    leyenda y cajas/islas de ruta.
  - Las rutas se muestran como iconos + etiquetas breves en espanol,
    agrupadas por etapa.
  - Flujo visible: `PREDICCION -> ATLAS -> LOCALIZACION -> SEGURIDAD -> REVISION`.
  - Click en icono abre `PROCESO DE RUTA`, con pasos de proceso, no snapshot
    denso.
- `tests/test_gui_design_contract.py`:
  - Agrega contratos para impedir volver a cajas, route_frame, botones internos
    o pantalla de ruta densa.
- `multiagente_conn/agents/agent8_director.py`:
  - Solo lectura. No se modifico por zona protegida.
  - Recomendacion pendiente: si el usuario autoriza tocar `multiagente_conn/`,
    cambiar Agente 8 a rol de validacion translacional/inmunopeptidomica y
    quitar lenguaje de "cura", "Nobel", "Pre-IND" y "validado".

Verificacion:
- `python -m pytest tests -q` OK, 10 tests.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.
- `python -m py_compile gui\discovery_map_panel.py tests\test_gui_design_contract.py` OK.

Backup:
`backups/light_patch_backup_20260606_flow_infographic_simplify/`

Nota de control:
la entrada previa de Claude en este archivo menciona `CLAUDE_SOLO`, pero
`docs/AI_CONTROL.md` actualmente dice `CODEX_SOLO`; se respeto
`AI_CONTROL.md` como fuente de verdad.

Siguiente paso seguro:
abrir la GUI y revisar visualmente `FLUJO APA v2`. Para tocar Agente 8, pedir
autorizacion explicita porque esta en `multiagente_conn/`.

---

## ULTIMO UPDATE: 2026-06-06 - Simplificacion del control IA (1 variable, 1 archivo)

**Tarea autorizada por el usuario: reemplazar el sistema complejo
`AI_LOCK.md` (MODO + AGENTE_ACTIVO + AGENTE_PAUSADO + DUAL_AGENT...) por
una sola variable en un solo archivo: `AI_MODE` en `docs/AI_CONTROL.md`.**

Estado actual:

```
AI_MODE = CLAUDE_SOLO
```

Codex se quedó sin tokens. Claude continúa como agente activo con
`AUTO_CONTINUE_CONTROLADO`.

Cambios aplicados (1 archivo nuevo + 4 modificados con backup previo):

NUEVO:
- `docs/AI_CONTROL.md` — archivo maestro con la variable `AI_MODE` y los
  7 valores permitidos (CODEX_SOLO / CLAUDE_SOLO /
  CODEX_LEAD_CLAUDE_REVIEW / CLAUDE_LEAD_CODEX_REVIEW / PARALLEL_SPLIT /
  SYNC_ONLY / GEMINI_REVIEW_ONLY). Incluye política AUTO_CONTINUE y
  zonas protegidas.

MODIFICADOS:
- `AGENTS.md` — seccion 'Control de modo IA' apuntando a AI_CONTROL.md
  + simplificada la seccion Gemini para apuntar al mismo lugar.
- `CLAUDE.md` — seccion 'Control de modo IA' con los 7 modos para Claude.
- `docs/AI_LOCK.md` — marcado como DEPRECATED, redirige a AI_CONTROL.md,
  mantiene contenido como historia.
- `docs/AI_CURRENT_TASK.md` — esta entrada.
- `docs/AI_HANDOFF.md` — bitácora completa.

Verificacion:
- AI_CONTROL.md creado y legible.
- multiagente_conn/, gui/, branches/, dynamic_map/, safety_gates/,
  assets/, tests/ NO tocados.
- Backup liviano en
  `backups/light_patch_backup_20260606_ai_control_simplification/`.

Siguiente paso seguro:
- Cuando Codex vuelva, el usuario solo edita la línea
  `AI_MODE = ...` en `docs/AI_CONTROL.md`. No necesita prompts largos.
- Tarea técnica que quedó identificada pero NO ejecutada en esta sesión
  (postpuesta para que el usuario decida cuándo):
  agregar tests unitarios para los 3 safety_gates nuevos
  (antigen_presentation_safety, single_aa_discriminability_safety,
  apa_tissue_feasibility_safety). Bajo riesgo, area autorizada
  (`tests/`), no toca código en producción.

Pendientes humanos siguen iguales: enviar respuesta a Gomez-Sanchez,
pasaporte, USPTO/ID.me, upgrade `.ots` blockchain.

---

## UPDATE PREVIO: 2026-06-06 - Gemini integrado como revisor externo (solo docs)

**Tarea puntual de Claude autorizada por el usuario.**

El usuario quiso integrar a Gemini (versión gratuita) como abogado del
diablo / ojo crítico externo, sin poder de decisión sobre el proyecto.
Claude pidió permiso explícito antes de tocar archivos (siguiendo
protocolo `AI_LOCK.md` de SOLO_LECTURA para IA que vuelve), y el
usuario confirmó.

Cambios aplicados (5 archivos nuevos + 4 modificados con backup previo):

NUEVOS:
- `docs/AI_REVIEWERS.md` — política de revisores externos
- `docs/prompts/gemini_critic_master.md` — prompt para pegar a Gemini
- `docs/prompts/codex_claude_filter.md` — prompt para filtrar crítica de Gemini en Codex/Claude
- `docs/prompts/sanitization_checklist.md` — checklist verificable antes de pegar a Gemini

MODIFICADOS:
- `AGENTS.md` — nueva sección "Revisores externos (Gemini)" con resumen rápido
- `docs/AI_LOCK.md` — bloque "Revisores externos" + modo temporal DUAL_AGENT durante la edición
- `docs/AI_CURRENT_TASK.md` — esta entrada
- `docs/AI_HANDOFF.md` — bitácora completa

Regla clave establecida:
- Codex y Claude = motores principales.
- Gemini = revisor externo de bajo poder decisional, NO tercer piloto.
- Toda observación de Gemini pasa por Codex o Claude antes de aplicarse.
- Sanitización obligatoria antes de pegar contenido a Gemini.

Verificación:
- `AGENTS.md` y los 4 docs nuevos legibles.
- `multiagente_conn/`, `gui/`, `branches/`, `dynamic_map/`,
  `safety_gates/`, `assets/` NO tocados.
- Backup liviano en `backups/light_patch_backup_20260606_gemini_reviewer/`.

Siguiente paso seguro:
- Mantener `MODO: SINGLE_AGENT` con `AGENTE_ACTIVO: CODEX` y
  `AGENTE_PAUSADO: CLAUDE` (estado al cierre de esta sesión).
- Cuando Codex vuelva, lee este task + handoff y continúa la
  validación visual de Mapa APA v2 / FASE 3 que ya estaba en curso.
- Cuando el usuario quiera usar Gemini, sigue los 3 prompts en
  `docs/prompts/`.

---

## UPDATE PREVIO: 2026-06-06 - AI_LOCK para continuidad Codex/Claude

**Protocolo de coordinacion multi-IA.**

El usuario pregunto que hacer si una IA se queda sin tokens/creditos y la otra
debe seguir trabajando sola, y como reintegrar la IA que vuelve.

Cambios aplicados:
- Nuevo `docs/AI_LOCK.md`.
- Modo actual definido como:
  - `MODO: SINGLE_AGENT`
  - `AGENTE_ACTIVO: CODEX`
  - `AGENTE_PAUSADO: CLAUDE`
- Define flujo para:
  - `SINGLE_AGENT`: una IA toma el rumbo y actualiza memoria.
  - `DUAL_AGENT_SYNC`: la IA que vuelve entra solo a leer/auditar.
  - `DUAL_AGENT`: roles separados cuando ambas estan sincronizadas.
- Incluye prompts listos para:
  - la IA que queda sola;
  - la IA que vuelve.
- Mantiene zonas bloqueadas:
  - `multiagente_conn/`
  - `.ots`
  - PDFs firmados
  - carpetas confidenciales/trade secret
  - credenciales/API keys

Verificacion:
- `docs/AI_LOCK.md` creado y leido.
- `git status --short` no aplica porque `PA_GUI` no es repo Git.

Backup:
`backups/light_patch_backup_20260606_ai_lock_protocol/`

Siguiente paso seguro:
cuando Claude vuelva, pedirle SOLO LECTURA/AUDITORIA y que lea
`docs/AI_LOCK.md` antes de editar. Mientras tanto Codex puede seguir como
`SINGLE_AGENT`, actualizando `AI_CURRENT_TASK.md` y `AI_HANDOFF.md`.

---

## UPDATE PREVIO: 2026-06-06 - Escalon jerarquico + auditoria diseño GUI

**Ajuste UX/validacion solicitado por el usuario.**

El usuario pidio que los submenus fueran en escalon segun nivel, que el mapa
no tuviera imagen de fondo y que no se declarara listo sin validar defectos.

Cambios aplicados:
- `gui/drawer_notebook.py` ahora acepta `level`.
- Nivel 2: drawer de etapa con badge `N2`.
- Nivel 3: drawer interno con badge `N3`, gutter negro lateral, marcas de
  escalon y prefijo `↘️` en los items.
- `gui/etapa_wrapper.py`: submenus de etapa usan `level=2`.
- `gui/discovery_explainer_panel.py` y `gui/experts_panel.py`: submenus internos
  usan `level=3`.
- `gui/discovery_map_panel.py`: eliminado `map_canvas_panel.png` del diccionario
  UI y `Focus Map` tambien queda negro `#000000`.
- Nuevo `tests/test_gui_design_contract.py` con contratos de diseño:
  fondo negro plano, sin asset de fondo, 9 cajas sin solape en 6 tamanos,
  niveles N2/N3 y sin notebooks visibles extra.

Verificacion:
- `python -m py_compile gui\drawer_notebook.py gui\etapa_wrapper.py gui\discovery_explainer_panel.py gui\experts_panel.py gui\discovery_map_panel.py tests\test_gui_design_contract.py` OK.
- `python -m pytest tests\test_gui_design_contract.py -q` OK, 4 tests.
- `python tests\test_immunopeptidomics_atlas.py` OK, 4 tests.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.
- `python -m pytest tests -q` OK, 8 tests.
- Busqueda estatica final OK:
  sin `map_canvas_panel`, `map_canvas`, colores de fondo previos ni
  `top.configure(bg=BG)` en `discovery_map_panel.py`; solo quedan notebooks en
  `drawer_notebook.py` y `main_window.py`.

Backup:
`backups/light_patch_backup_20260606_design_stair_audit/`

Limitacion:
el smoke Tk completo sigue bloqueado por el entorno Tcl/Tk local antes de crear
`MainWindow` (`Can't find a usable init.tcl`). La validacion se hizo con tests
estaticos/geometricos que no requieren abrir ventana.

Siguiente paso seguro:
abrir la GUI con `INICIAR_GUI.bat` en el entorno normal del usuario y revisar
visualmente el escalon N2/N3. Si la fuente real cambia ancho de texto, ajustar
solo padding/ancho del drawer o tamanos compactos del mapa.

---

## UPDATE PREVIO: 2026-06-06 - Mapa negro plano + cajas sin solape

**Ajuste visual directo al Mapa APA v2.**

El usuario reporto que el fondo aun parecia imagen/textura y que varias cajas
del mapa se montaban en la altura visible de la GUI.

Cambios aplicados:
- `gui/discovery_map_panel.py` ahora usa fondo negro real `#000000` en frame y
  canvas.
- `_draw_background()` ya no dibuja halos, puntos, borde ni textura.
- `_draw_map_watermark()` queda desactivado; no aparece wallpaper ni watermark
  de fondo.
- El layout compacto se activa antes (`h < 700`) para la ventana real del
  usuario.
- La fila inferior de 5 cajas ahora se reparte en slots equidistantes.
- Cajas compactas reducidas y con más separación vertical.
- El sobredibujo del PNG `route_frame` bajo de `+26/+20` a `+8/+6`.

Verificacion:
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.
- `python tests\test_immunopeptidomics_atlas.py` OK, 4 tests.
- Check geometrico 1365x573: `MAP_LAYOUT_OK True`, 9 cajas sin solape con
  margen extra de 8 px.

Backup:
`backups/light_patch_backup_20260606_black_map_no_overlap/`

Siguiente paso seguro:
abrir la GUI con `INICIAR_GUI.bat` y revisar visualmente el mapa negro plano.
Si alguna caja sigue pisando texto por la fuente real de Windows, bajar 5-10 px
mas el ancho/alto compacto en `gui/discovery_map_panel.py`.

---

## UPDATE PREVIO: 2026-06-06 - Submenus apilados y colapsables

**Ajuste UX posterior al mapa.**

El usuario pidio que los submenus de 2do/3er nivel no se vieran como otra fila
de pestanas y que los iconos tipo ASCII/corchetes pasaran a iconos visuales.

Cambios aplicados:
- Nuevo `gui/drawer_notebook.py`: drawer lateral reutilizable con rail de emoji,
  cajon apilado y `ttk.Notebook` interno sin tabs visibles.
- `gui/etapa_wrapper.py`: cada etapa ahora navega sus subpantallas desde un
  submenu lateral colapsable, no desde pestanas horizontales.
- `gui/discovery_explainer_panel.py`: el tercer nivel de "Como funciona" ahora
  usa drawer `GUIA`.
- `gui/experts_panel.py`: el tercer nivel de Expertos ahora usa drawer
  `EXPERTOS`.
- `gui/i18n.py`: se quitaron `[1]`/`[2]` del menubar y se agregaron keys ES/EN
  para la guia interna.

Verificacion:
- `python -m py_compile gui\drawer_notebook.py gui\etapa_wrapper.py gui\discovery_explainer_panel.py gui\experts_panel.py gui\i18n.py` OK.
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.
- `python tests\test_immunopeptidomics_atlas.py` OK, 4 tests.
- Import de drawer/i18n OK con `PYTHONIOENCODING=utf-8`.
- `git status --short` no aplica porque `PA_GUI` no es repo Git.
- Smoke Tk recomendado sigue bloqueado por entorno Tcl/Tk local antes de crear
  `MainWindow`: `TclError: Can't find a usable init.tcl`.
- Error transitorio: un `py_compile` fallo una vez con `WinError 5` por correr
  compilaciones en paralelo sobre el mismo `__pycache__`; repetido en secuencia
  quedo OK.

Backup:
`backups/light_patch_backup_20260606_submenu_drawers/`

Siguiente paso seguro:
abrir la GUI con `INICIAR_GUI.bat` y revisar visualmente si el drawer lateral
resuelve el ruido de submenus. Si aun se siente apretado, ajustar padding/ancho
del drawer y no tocar `multiagente_conn/`.

---

## UPDATE PREVIO: 2026-06-06 - Mapa limpio + flujo de proceso + retorno global

**Ajuste visual/navegacion posterior al scaffold FASE 3.**

El usuario reporto que el mapa con PNGs IA tenia demasiado ruido visual:
imagenes algo superpuestas, lineas de fondo sin conexion clara, flujos muy
brillantes y dificultad para regresar al mapa cuando entraba a otras pantallas.

Cambios aplicados:
- Fondo del mapa ahora es negro/limpio; `map_canvas_panel.png` ya no se usa
  como wallpaper principal porque metia lineas ruidosas.
- El mapa se define visualmente como **flujo de proceso**, no solo mapa mental.
- Nueva cinta: `FLUJO DEL PROCESO`:
  `Prediccion -> Atlas -> Firma diferencial -> Safety -> Panel experto`.
- Conexiones entre centro y ramas ahora son lineas finas y terminan en el borde
  de cada isla.
- Se desactivaron los sprites grandes de flujo para evitar solapamiento.
- La rama `apa_immunopeptidome_signature` se movio a la fila inferior para no
  tapar el centro.
- Se redujo tamano de islas para bajar solapes.
- `route_island_frame_ai.png` fue recortado para quitar un fragmento visual
  residual de otro asset.
- `gui/main_window.py` tiene boton global `← MAPA` en la barra superior
  persistente.
- `_select_map()` fuerza volver al mapa principal aunque estuviera abierta una
  rama.

Verificacion:
- `python -m compileall -q gui dynamic_map branches\immunopeptidomics_atlas tests` OK.
- `python tests\test_immunopeptidomics_atlas.py` OK, 4 tests.
- `MAP_CLEANUP_OK FLUJO DEL PROCESO True`.

Backup:
`backups/light_patch_backup_20260606_085233_map_flow_nav_cleanup/`

---

## UPDATE PREVIO: 2026-06-06 - FASE 3 APA Immunopeptidome Signature scaffold

**FASE 3 iniciada en codigo con una rama nueva segura, local/offline y
hypothesis-generating.**

Nueva rama principal:
`branches/immunopeptidomics_atlas/`

Objetivo:
evolucionar CONN-CURE hacia `APA Differential Immunopeptidome Signature
Discovery`, comparando candidatos peptido-HLA contra tablas de atlas
HLA-ligandome/locales, referencias adrenal normal y futuros CSV anonimizados.

Implementado:
- Normalizadores HLA/peptido/gen/UniProt/tejido.
- Parser CSV/TSV para candidatos y ligandos atlas.
- Exact match, near match, overlap, source protein y wild-type matching.
- Riesgo adrenal normal / tejidos esenciales.
- APA Differential Ligandome Signature Score 0-100.
- Dataset hunter metadata-only, sin descarga por default.
- Schema de ingesta futura de evidencia anonimizada.
- Reportes JSON/CSV/HTML sinteticos.
- Datasets sinteticos de ejemplo.
- Tests basicos.
- Nueva rama visual en `dynamic_map`: `apa_immunopeptidome_signature`.
- `dynamic_status.json` ahora tiene 9 rutas.
- Nuevo asset: `assets/generated_map/apa_immunopeptidome_signature.png`.
- Plan tecnico:
  `docs/IMMUNOPEPTIDOMICS_ATLAS_INTEGRATION_PLAN.md`.

Verificacion realizada:
- `python -m compileall -q branches\immunopeptidomics_atlas dynamic_map gui tests` OK.
- `python tests\test_immunopeptidomics_atlas.py` OK, 4 tests.
- `python -m branches.immunopeptidomics_atlas.report` OK.
- `REPORT_OK 3 DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS`.
- `DYNAMIC_STATUS_ROUTES 9`.
- `MAP_ROUTE_ASSET apa_immunopeptidome_signature.png`.

Backup liviano previo:
`backups/light_patch_backup_20260606_082449_immunopeptidomics_atlas_signature/`

**NO TOCAR:** `multiagente_conn/`. Esta fase no lo modifico.

Siguiente paso seguro:
importar una tabla publica/local pequena de atlas ligandome en modo
`PUBLIC_ATLAS_ONLY` y ejecutar el mismo pipeline sin bajar datasets pesados.

---

## UPDATE PREVIO: 2026-06-06 - FASE 2 mapa con lenguaje PNG IA

**FASE 2 implementada en codigo y corregida por feedback del usuario.**
`Mapa APA v2` ahora es la primera pantalla interna del GUI; las pestanas
top-level estan ocultas.

El primer intento se sentia demasiado tecnico/complexo; el segundo aun se veia
descuadrado y sin presencia; el tercero seguia demasiado basado en cajas. Se
actualizo la arquitectura visual, luego se hizo un pulido cinematico y despues
se amplio el mapa quitando el titulo superior:
- Las pestanas top-level estan ocultas; el mapa es la primera pantalla.
- La navegacion principal ahora vive dentro del infograma como enlaces.
- El breadcrumb visible tambien se oculto para reducir ruido.
- El bloque superior de titulo/subtitulo/tagline/senal ya no se dibuja en la
  pantalla principal para dar mas aire al mapa.
- El mapa normal muestra un boton permanente `< INICIO` arriba a la izquierda
  para regresar sin tener que interpretar los waypoints.
- En `FOCUS MAP`, ese espacio muestra `CERRAR` para salir de la ventana
  dedicada.
- La navegacion interna ya no usa botones blancos: ahora es una linea de
  waypoints integrada al mapa y ubicada arriba.
- Se agrego modo compacto automatico para que las rutas no se pisen cuando el
  area disponible es baja.
- La vista principal ya no usa tarjetas como base: dibuja islas/regiones
  organicas tipo mapa conectadas al nodo APA.
- Las islas de ruta ahora tienen mas padding entre texto, borde, estado,
  icono y barra de readiness.
- Los iconos de ruta ya no dependen solo de dibujo Canvas: ahora usan PNGs
  generados por IA desde `assets/generated_map/`, cargados por diccionario
  `route_id -> PNG` con fallback vectorial.
- El resto del lenguaje visual principal tambien paso a PNGs IA:
  lienzo/fondo, marcos/islas, lineas de flujo, nodo central, embudos, compas y
  botones. El Canvas queda para texto dinamico, estado, barras y eventos click.
- Agrega compas/leyenda y caminos curvos multicapa desde el tejido APA hacia
  cada zona, con glow y puntos de flujo.
- Fondo redisenado con profundidad, halos, textura sutil y grilla secundaria
  menos dominante.
- `gui/discovery_map_panel.py` guia con imagenes/dibujos:
- Pantalla 1: mapa/infograma completo en Canvas, usando toda el area disponible.
- Pantalla 2: vista dedicada de rama al hacer click, con boton volver al mapa.
- Sin panel lateral fijo ni header duplicado dentro del panel.
- Botones `RELOAD`, `REFRESH`, `FOCUS MAP`: ahora son oscuros/glass para no
  competir visualmente con el mapa.
- Boton `FOCUS MAP`: abre ventana dedicada/maximizada sin ruido de pestanas
  (`Esc` cierra la ventana).
- Pictogramas por ruta: diana, escudo+embudo, lupa, puente DX/TX, vehiculo,
  silenciamiento, HLA/peptido y checklist.
- Esos pictogramas ahora tienen version raster IA en PNG transparente.
- Nodo central con mas volumen visual y cascada de embudos:
  `DATOS -> SAFETY -> PORTFOLIO`.
- Los embudos centrales estan mas separados y desplazados hacia afuera para
  evitar choques con el tejido y las lineas.
- El nodo central y embudos ahora tienen version raster IA.

**Verificacion realizada:**
- `python -m py_compile gui\discovery_map_panel.py gui\main_window.py gui\i18n.py` OK.
- Import tests OK: `IMPORT_OK CONN-CURE v2 True`.
- Exit button keys OK: `EXIT_KEYS_OK < INICIO CERRAR`.
- Asset dictionary OK: `ASSET_MAP_OK 8 True`.
- PNG assets OK: `PNG_COUNT 9`.
- UI asset dictionary OK: `UI_ASSETS_OK 10 8 True`.
- Alfa transparente OK en assets UI principales.
- `dynamic_map.status_builder.build_status()` OK: `STATUS_OK 8 28`.
- `git status --short` no aplica: esta carpeta no es repo Git.
- Smoke test GUI con `tk.Tk()` NO pudo completarse por problema local Tcl/Tk:
  `TclError: Can't find a usable init.tcl...` antes de crear `MainWindow`.

**NO TOCAR:** nada del pipeline core, nada del Risk Calibration existente,
nada de `multiagente_conn/` salvo opt-in explicito por env var.

---

## Estado del codigo (lo mas reciente)

| Componente | Estado | Sesion |
|---|---|---|
| FASE 1 fundacion multi-ruta (`branches/`, `dynamic_map/`, `safety_gates/`) | OK | 2026-06-05 Claude |
| `dynamic_map/dynamic_status.json` | OK, 8 rutas, cycle 28 | 2026-06-05 |
| `gui/discovery_map_panel.py` | NUEVO, mapa fullscreen con boton `< INICIO`, PNGs IA para lienzo/rutas/flujos/filtros/nodo central + nav interna | 2026-06-06 Codex |
| `assets/generated_map/` | NUEVO, atlas IA de iconos + atlas IA UI + PNGs transparentes para mapa | 2026-06-06 Codex |
| Top-level tabs visibles | Ocultas; navegacion por infograma/menu | 2026-06-05 Codex |
| i18n ES/EN Discovery Map | Integrado | 2026-06-05 Codex |
| GUI Tk smoke test | BLOQUEADO por Tcl/Tk local antes de crear GUI | 2026-06-05 Codex |
| GUI 7 etapas previas + sub-tabs | Sin cambios de logica | 2026-06-04 |
| StatusStrip/Breadcrumb | Sin cambios funcionales | 2026-06-04 |
| Risk Calibration | Sin cambios | 2026-06-04 |
| Expertos/Outreach/Notario | Sin cambios | 2026-06-03/04 |

---

## Archivos modificados en la ultima sesion Codex

```
gui/discovery_map_panel.py   <- NUEVO panel visual Discovery Map, corregido a modelo cartografico con regiones
gui/main_window.py           <- oculta tabs top-level, mapa primero, callback nav infograma
gui/i18n.py                  <- keys ES/EN para Discovery Map
docs/AI_HANDOFF.md           <- bitacora actualizada
docs/AI_CURRENT_TASK.md      <- este estado actualizado
backups/light_patch_backup_20260605_202553_phase2_discovery_map/backup_manifest.json
backups/light_patch_backup_20260605_204736_infographic_redesign/backup_manifest.json
backups/light_patch_backup_20260605_205743_fullscreen_map_redesign/backup_manifest.json
backups/light_patch_backup_20260605_210658_visual_icons_map/backup_manifest.json
backups/light_patch_backup_20260605_211614_remove_tabs_map_nav/backup_manifest.json
backups/light_patch_backup_20260605_212514_map_oriented_navigation/backup_manifest.json
backups/light_patch_backup_20260605_213435_cinematic_map_polish/backup_manifest.json
backups/light_patch_backup_20260606_untitled_expanded_map/
backups/light_patch_backup_20260606_map_exit_button/
backups/light_patch_backup_20260606_ai_png_assets/
backups/light_patch_backup_20260606_full_png_map_language/
```

Backup liviano previo:
`backups/light_patch_backup_20260605_202553_phase2_discovery_map/`

Backup de la correccion visual:
`backups/light_patch_backup_20260605_204736_infographic_redesign/`

Backup del redisenio fullscreen:
`backups/light_patch_backup_20260605_205743_fullscreen_map_redesign/`

Backup de pictogramas visuales:
`backups/light_patch_backup_20260605_210658_visual_icons_map/`

Backup sin pestanas visibles/nav infograma:
`backups/light_patch_backup_20260605_211614_remove_tabs_map_nav/`

Backup modelo cartografico:
`backups/light_patch_backup_20260605_212514_map_oriented_navigation/`

Backup pulido cinematico:
`backups/light_patch_backup_20260605_213435_cinematic_map_polish/`

Backup mapa ampliado sin titulo superior:
`backups/light_patch_backup_20260606_untitled_expanded_map/`

Backup boton de salida del mapa:
`backups/light_patch_backup_20260606_map_exit_button/`

Backup antes de assets PNG IA:
`backups/light_patch_backup_20260606_ai_png_assets/`

Assets PNG IA actuales:
`assets/generated_map/`

Backup antes del lenguaje PNG completo:
`backups/light_patch_backup_20260606_full_png_map_language/`

---

## Ultimo error observado

El smoke test recomendado:

```
python -c "import sys; sys.path.insert(0,'.'); from gui.main_window import MainWindow; import tkinter as tk; r=tk.Tk(); r.withdraw(); w=MainWindow(r); print('OK', len(w.notebook.tabs())); r.destroy()"
```

falla antes de instanciar `MainWindow`:

```
_tkinter.TclError: Can't find a usable init.tcl
```

Se verifico que `C:\Users\USUARIO\AppData\Local\Programs\Python\Python310\tcl\tcl8.6\init.tcl`
existe. Tambien falla fijando `TCL_LIBRARY` y `TK_LIBRARY`. Esto parece problema
del entorno Tcl/Tk local, no del parche.

---

## Siguiente paso seguro

1. Abrir la GUI desde el entorno habitual del usuario (`INICIAR_GUI.bat`) y revisar visualmente `Mapa APA v2`.
2. Si abre, probar `Reload JSON` y luego `Refresh Discovery Map`.
3. Si Tcl/Tk falla tambien fuera de Codex, reparar/reinstalar soporte Tcl/Tk de Python 3.10 antes de seguir validando GUI.
4. Proxima fase tecnica posible: FASE 3 adapter/portfolio Peptide-HLA detallado, sin tocar comportamiento default de `multiagente_conn/`.

---

## Pendientes humanos previos

1. Enviar respuesta a Gomez-Sanchez si aun no se envio.
2. Renovar/actualizar pasaporte ecuatoriano.
3. Crear cuenta USPTO.gov + verificacion ID.me.
4. GUI -> Notario -> Upgrade blockchain de archivos `.ots` pendientes.

---

## Opciones probables para la siguiente IA

- Validar visualmente y pulir `Mapa APA v2` si la GUI abre.
- Corregir entorno Tcl/Tk si la GUI no abre localmente.
- Hacer upgrade blockchain en Notario.
- Procesar 18 emails adicionales si el usuario pasa la lista.
- Implementar FASE 3 en stubs nuevos sin tocar `multiagente_conn/`.
