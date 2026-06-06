# AI_CURRENT_TASK.md - Donde te quedaste exactamente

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
