"""
i18n.py — Internacionalización (ES / EN) para CONN-CURE GUI.

Uso:
    import gui.i18n as i18n
    i18n.t("btn_start")   # → texto en idioma actual
    i18n.toggle()         # cambia ES ↔ EN
    i18n.on_change(cb)    # callback para re-render
"""

ES: dict = {
    # Header
    "app_subtitle":   "Síndrome de Conn — Investigación multi-agente IA",
    # Botones principales
    "btn_start":      "▶  INICIAR CONTINUO",
    "btn_one":        "▷  1 ciclo + pausa",
    "btn_next_gate":  "SIGUIENTE SEGURO",
    "btn_green_plus": "AUDITORIA GREEN+",
    "btn_historico": "📈  ANALISIS HISTORICO",
    "btn_expander":  "🔬  EXPANDIR CANDIDATOS",
    "btn_mhc":       "✅  VALIDAR MHC",
    "btn_cyp11b1":   "🚨  CHECK CYP11B1",
    "btn_steroido":  "🧪  SAFETY ADRENAL",
    "btn_netmhcpan": "🌐  NetMHCpan (IEDB)",
    "btn_categorize":"🎯  TIER 1 vs 2",
    "lbl_free_tools": "🔧 Análisis ($0):",
    "btn_resolve_amber": "RESOLVER AMBER",
    # Menubar
    "menu_file":        "📁 Archivo",
    "menu_navigation":  "🧭 Navegación",
    "menu_settings":    "⚙️  Configuración…",
    "menu_quit":        "🚪  Salir",
    "mi_file_anexo":    "📋  Generar documento / dossier…",
    # Dialogo Generar documento
    "dlg_doc_title":    "📋 Generar documento / dossier",
    "dlg_doc_intro":    "Selecciona qué documento generar:",
    "dlg_doc_btn_open": "📂 Abrir carpeta IP_REGISTROS",
    "dlg_doc_btn_run":  "▶ Generar",
    "dlg_doc_btn_cancel": "Cancelar",
    "dlg_doc_empty":    "(no se encontraron generadores en tools/_generate_*.py)",
    "menu_cycle":       "🔬 Ejecución",
    "menu_analysis":    "📊 Análisis ($0)",
    "menu_validation":  "🧬 Validación inmunológica",
    "menu_safety":      "🛡️ Seguridad",
    "menu_view":        "👁️ Ver",
    "menu_refresh_dashboard": "🔄  Refrescar dashboard (re-leer JSON)",
    "menu_toggle_theme":"🌓  Cambiar tema (Dark/Light)",
    "menu_toggle_lang": "🌐  Cambiar idioma (ES/EN)",
    "menu_help":        "ℹ️ Ayuda",
    "menu_about":       "ℹ️  Acerca de CONN-CURE…",
    "dx_tab_tour":      "🎬  Tour paso a paso",
    "dx_tab_flow":      "🧩  Diagrama de flujo",
    "dx_tab_buttons":   "🎛️  Botones",
    "dx_tab_innov":     "🌟  Innovación",
    "dx_tab_prompt":    "🎨  Prompt imagen",
    "dx_tab_visual":    "🖼️  Diagrama visual",
    # Menu items — Ejecución
    "mi_run_continuous":"▶  INICIAR continuo",
    "mi_run_one":       "▷  1 ciclo + pausa",
    "mi_run_safe":      "🛡  SIGUIENTE SEGURO (cerrar AMBER)",
    "mi_run_green_plus":"🟢  AUDITORIA GREEN+ (validacion dura)",
    "mi_run_stop":      "⏹  DETENER proceso",
    "mi_run_new":       "↺  Nuevo ciclo (desde cero)",
    # Menu items — Análisis ($0)
    "mi_an_historical": "📈  Análisis histórico de ciclos",
    "mi_an_expander":   "🔬  Expandir candidatos (Epitope Expander)",
    "mi_an_categorize": "🎯  Categorizar Tier 1 (driver) vs Tier 2 (TAA)",
    "mi_an_integrate":  "🎼  Integrar evidencia al Score (NetMHCpan + AF3)",
    # Menu items — Validación inmunológica
    "mi_vl_mhcflurry":  "✅  MHCflurry-2 (binding MHC-I local)",
    "mi_vl_netmhcpan":  "🌐  NetMHCpan 4.1 (IEDB) — cross-validación",
    "mi_vl_extra_abc":  "🧪  Validación avanzada A+B+C "
                        "(estabilidad + procesamiento + cobertura HLA)",
    "mi_vl_immuno":     "🔥  Inmunogenicidad CTL (Calis 2013 local)",
    "mi_vl_prime":      "⭐  PRIME 2.1 — neoantígeno-specific (Gfeller, WSL)",
    "mi_vl_md":         "🧬  MD estabilidad pMHC (analítica Capa 3)",
    "mi_vl_md_kaggle":  "🚀  MD 100ns Kaggle GPU (generar notebooks)",
    "mi_vl_md_upload":  "⬆️  Subir notebooks MD a Kaggle (auto-run GPU)",
    "mi_vl_md_status":  "🔍  Estado runs MD Kaggle (running/complete) + auto-download",
    "mi_vl_md_asistente": "🪄  Asistente subida MANUAL a Kaggle (web, sin token)",
    "mi_vl_h2pan":      "🐭  NetH2pan — viabilidad experimento ratón (cross-binding H-2)",
    "mi_vl_iedb":       "🔎  IEDB lookup — ¿hay evidencia experimental?",
    "mi_vl_nettcr":     "🎯  NetTCR-2.2 — predicción reconocimiento TCR (WSL local)",
    # ── Seguridad biologica avanzada (nuevas) ──
    "mi_vl_blast":      "🚨  BLAST proteoma humano (filtro #1 antes de wet-lab)",
    "mi_vl_segbio":     "🛡️  Asistente seguridad: VaxiJen+AllerCatPro+ToxinPred+AlphaFold",
    "mi_vl_popcov":     "🌍  IEDB Population Coverage oficial (cobertura HLA real)",
    # Nuevas sub-secciones del menu Validacion
    "mi_vl_hdr_evidence":"📚  Evidencia experimental existente",
    "mi_vl_hdr_mouse":   "🧪  Modelos experimentales",
    "mi_vl_hdr_safety":  "🛡️  Seguridad biológica avanzada",
    "mi_vl_hdr_coverage":"🌍  Cobertura HLA poblacional",
    # ── Asistente Maestro ──
    "mi_vl_hdr_maestro":  "🧙  Asistente Maestro (orquestador)",
    "mi_vl_maestro_dash": "📊  Dashboard de estado (qué se hizo, qué falta)",
    "mi_vl_maestro_crit": "🔴  Ejecutar CRÍTICAS faltantes (auto-detect)",
    "mi_vl_maestro_pend": "▶️  Ejecutar TODAS las pendientes en cadena",
    # Sub-headers del menu Validacion (separadores visuales)
    "mi_vl_hdr_binding": "🧬  Binding & Stability",
    "mi_vl_hdr_immuno":  "🔥  Inmunogenicidad",
    "mi_vl_hdr_struct":  "🧊  Estructura / Dinámica",
    "mi_vl_hdr_pipeline":"🔗  Pipeline integrado",
    # Menu items — Seguridad
    "mi_sf_cyp11b1":    "🚨  CYP11B1 (cross-reactivity cortisol/Addison)",
    "mi_sf_steroido":   "🧪  Safety Adrenal (cadena esteroidogénesis)",
    "mi_sf_amber":      "🛠  Resolver AMBER (revalidar SIRGLLFY)",
    "btn_stop":       "⏹  DETENER",
    "btn_new":        "↺  Nuevo ciclo (desde cero)",
    # Modo / Estado
    "lbl_mode":       "Modo:",
    "lbl_status":     "Estado:",
    "mode_cont":      "Continuo",
    "mode_one":       "1 ciclo + pausa",
    "st_stopped":     "Detenido",
    "st_running":     "Corriendo",
    "st_error":       "Error",
    # Tabs
    "tab_dashboard":  "📊  Dashboard",
    "tab_console":    "📟  Consola",
    "tab_config":     "⚙️  Configuración",
    "tab_outreach":   "📧  Emails / Outreach",
    "tab_kaggle":     "🧬  GPU Kaggle",
    "tab_v3d":        "🧬  Validación 3D",
    "tab_stages":     "🧭  Inicio",
    "tab_discovery_map": "Mapa APA v2",
    "tab_etapa0":     "⚙️  Etapa 0 · Setup",
    "tab_etapa1":     "🔬  Etapa 1 · Descubrimiento",
    "tab_etapa2":     "📊  Etapa 2 · Análisis",
    "tab_etapa3":     "📧  Etapa 3 · Outreach",
    "tab_etapa4":     "🔏  Etapa 4 · Trazabilidad IP",
    "tab_help":       "ℹ️  Ayuda",
    # Tabs legacy (para compatibilidad con apply_lang antiguo y otros refs)
    "tab_atlas":      "🗺️  Atlas Molecular",
    "tab_notario":    "🔏  Notario",
    "tab_risk":       "📊  Risk Calibration",
    "tab_experts":    "🧠  Expertos",
    # Pestana Etapas (dashboard de flujo)
    "stages_title":       "🧭 CONN-CURE — Flujo del Proyecto",
    "stages_btn_refresh": "Refrescar estado",
    "stages_footer":      "Regla: completar etapas en orden. Solo hablar de hipótesis revisable DESPUÉS de revisar Etapa 2 + Etapa 3 con datos reales.",
    "stages_next_actions_prefix": "⚠️  Próximas acciones recomendadas:",
    "stages_all_running":         "✓  Todas las etapas están en marcha. Mantén ciclo: outreach + risk + IP defense.",
    "stages_next_action_label":   "→ Próxima acción:",
    "stages_tabs_label":          "Pestañas:",
    # EtapaWrapper — encabezado y labels generales
    "etapa_prefix":           "ETAPA",
    "etapa_info_btn_hide":    "▼ Info",
    "etapa_info_btn_show":    "▶ Info",
    "etapa_info_what_does":   "💡  ¿Qué se hace aquí?",
    "etapa_info_what_affects":"⚠️  ¿Qué afecta?",
    "etapa_info_safe_title":  "🟢  SEGURO — no afecta resultados",
    "etapa_info_critical_title":"🔴  CRÍTICO — modifica resultados / IP",
    # BreadcrumbBar
    "breadcrumb_youre_in":    "Estás en:",
    # StatusStrip
    "status_score_pending":   "🎯 Score —",
    "status_score":           "🎯 Score",
    "status_maturity":        "🧪 Madurez (in silico):",
    "status_labready":        "Candidatos seguros: 0",
    "status_presentable":     "Hipótesis presentables: sí",
    "status_next_evidence":   "Falta: MS / IHC / 2º dataset / Dim 5",
    "status_evidence":        "Evidencia experimental: pendiente",
    "status_cycle_pending":   "Ciclo —",
    "status_cycle":           "Ciclo",
    "status_trend":           "Tendencia",
    "status_last_run_pending":"📅 Última corrida: —",
    "status_last_run":        "📅 Última corrida:",
    "status_ago_minutes":     "hace {n} min",
    "status_ago_hours":       "hace {n} h",
    "status_ago_days":        "hace {n} días",
    "status_phase":           "🛈 Estado:",
    # Discovery Map v2
    "map_title":              "CONN-CURE v2 - Mapa APA",
    "map_subtitle":           "Solo senal computacional - no es validacion biologica.",
    "map_signal_note":        "Computational signal only - not biological validation.",
    "map_btn_reload":         "Releer JSON",
    "map_btn_refresh":        "Refresh Discovery Map",
    "map_readiness":          "Laboratory Readiness Index",
    "map_best_route":         "Mejor ruta actual",
    "map_universal":          "Ruta mas universal",
    "map_localization":       "Mejor localizacion",
    "map_blocker":            "Bloqueador critico",
    "map_central_title":      "Tejido APA productor de aldosterona anormal",
    "map_central_subtitle":   "CYP11B2-positive / aldosterone-producing / mutation-diverse adrenal lesion",
    "map_detail_title":       "Detalle de ruta",
    "map_no_route":           "Selecciona una ruta del mapa.",
    "map_status":             "Estado",
    "map_priority":           "Prioridad",
    "map_maturity":           "Madurez",
    "map_score":              "Score",
    "map_candidates":         "Candidatos",
    "map_generated":          "Generados",
    "map_primary":            "Primarios",
    "map_excluded":           "Excluidos",
    "map_evidence":           "Evidencia",
    "map_best_candidate":     "Mejor candidato",
    "map_main_blocker":       "Bloqueador principal",
    "map_next_action":        "Siguiente accion",
    "map_validation":         "Validacion requerida",
    "map_badges":             "Badges",
    "map_changes_title":      "What Changed Since Last Run",
    "map_no_changes":         "Sin cambios estructurales desde el ultimo snapshot.",
    "map_load_error":         "No se pudo leer dynamic_status.json",
    "map_refreshed":          "Mapa actualizado desde status_builder.",
    "map_error_title":        "Discovery Map",
    "map_refresh_error":      "No se pudo refrescar el Discovery Map",
    "map_green_note":         "GREEN significa sin red flags computacionales criticos para revision experta, no validacion biologica.",
    # Sub-tab labels (dentro de etapas)
    "subtab_config":          "⚙️  Configuración",
    "subtab_discovery_explainer": "📖  Cómo funciona",
    "subtab_dashboard":       "📊  Dashboard",
    "subtab_console":         "📟  Consola",
    "subtab_kaggle":          "🧬  GPU Kaggle",
    "subtab_atlas":           "🗺️  Atlas Molecular",
    "subtab_v3d":             "🧬  Validación 3D (AlphaFold)",
    "subtab_risk":            "📊  Risk Calibration",
    "subtab_experts":         "🧠  Expertos (Tracker · Models · Roadmap)",
    "subtab_outreach":        "📧  Emails / Outreach",
    "subtab_notario":         "🔏  Notario blockchain",
    # ETAPA 0 — Setup
    "etapa0_title":           "Setup",
    "etapa0_subtitle":        "Configuración del pipeline core",
    "etapa0_what_does":       "Ajustar parámetros del pipeline multi-agente: endpoints, ventanas de búsqueda, semillas, modo de ejecución. No corres nada todavía aquí.",
    "etapa0_what_affects":    "Cambios aquí afectan TODOS los próximos ciclos del pipeline. Si cambias un parámetro, los resultados pueden divergir de corridas previas.",
    "etapa0_safe_1":          "Ver valores actuales",
    "etapa0_safe_2":          "Cambiar idioma / tema",
    "etapa0_safe_3":          "Ajustar paths de salida (no destructivo)",
    "etapa0_critical_1":      "Modificar parámetros del pipeline (afecta runs futuros)",
    "etapa0_critical_2":      "Cambiar endpoints / API keys",
    "etapa0_critical_3":      "Resetear configuración a default",
    # ETAPA 1 — Descubrimiento Computacional
    "etapa1_title":           "Descubrimiento Computacional",
    "etapa1_subtitle":        "Pipeline multi-agente: mutaciones → péptidos → filtrado",
    "etapa1_what_does":       "Aquí se ejecuta el pipeline real de CONN-CURE: genera péptidos derivados de mutaciones APA, los pasa por 14 herramientas (MHCflurry, NetMHCpan, BLAST, CYP11B1, Categorizer, etc.) y produce el cocktail final.",
    "etapa1_what_affects":    "Cada corrida del pipeline GENERA y MODIFICA archivos en results/. Los resultados previos NO se borran (todos timestampeados), pero la última corrida es la que muestra el Atlas y el Risk.",
    "etapa1_safe_1":          "Ver Dashboard (estado de runs)",
    "etapa1_safe_2":          "Leer Consola (log)",
    "etapa1_safe_3":          "Revisar resultados de runs anteriores",
    "etapa1_critical_1":      "INICIAR CONTINUO / 1 ciclo + pausa (ejecuta el pipeline real)",
    "etapa1_critical_2":      "Nuevo ciclo (desde cero) — IRREVERSIBLE",
    "etapa1_critical_3":      "GPU Kaggle: lanzar corrida en nube (consume recursos)",
    # ETAPA 2 — Análisis y Priorización
    "etapa2_title":           "Análisis y Priorización",
    "etapa2_subtitle":        "Atlas + Estructural pMHC + Wet-lab Feasibility",
    "etapa2_what_does":       "Visualizar y analizar los candidatos del último cocktail. Risk Calibration evalúa Presentation (Ruta A) e Immunogenicity (Ruta B) por separado, en escala 0-50 cada una.",
    "etapa2_what_affects":    "Aquí NO modificas el pipeline ni los candidatos. Solo lees, comparas y rankeas. Los CSV/MD generados (composite_wetlab_*) sí se escriben en disco para auditoría — todos timestampeados.",
    "etapa2_safe_1":          "Ver Atlas Molecular (candidatos)",
    "etapa2_safe_2":          "Inspeccionar reportes estructurales pMHC",
    "etapa2_safe_3":          "Refrescar tabla del Risk Calibration",
    "etapa2_safe_4":          "Ejecutar las 4 dimensiones (Dim 1-4) — solo computa scores",
    "etapa2_safe_5":          "Composite — recalcula el ranking compuesto",
    "etapa2_critical_1":      "(ninguna acción destructiva en esta etapa)",
    # ETAPA 3 — Outreach Científico
    "etapa3_title":           "Outreach Científico",
    "etapa3_subtitle":        "Tracker de expertos + envíos de emails",
    "etapa3_what_does":       "Gestionar la conversación con expertos externos (Purcell, Gomez-Sanchez, Walz, etc.). Tracker registra respuestas y acciones derivadas. Outreach prepara y envía emails.",
    "etapa3_what_affects":    "Editar el Tracker afecta archivos JSON locales. Enviar emails desde la pestaña Outreach ES UNA ACCIÓN EXTERNA: el correo sale a un PI real. Cuidado con destinatarios, asunto y adjuntos.",
    "etapa3_safe_1":          "Ver Tracker (lista de expertos contactados)",
    "etapa3_safe_2":          "Leer Biological Models Matrix",
    "etapa3_safe_3":          "Leer Experimental Roadmap",
    "etapa3_safe_4":          "Editar notas / acciones derivadas del Tracker",
    "etapa3_safe_5":          "Preview de emails antes de enviar",
    "etapa3_critical_1":      "ENVIAR EMAIL (sale a un PI real, IRREVERSIBLE)",
    "etapa3_critical_2":      "Cambiar estado de un experto a 'responded_negative'",
    "etapa3_critical_3":      "Eliminar entradas del Tracker",
    # ETAPA 4 — Trazabilidad IP
    "etapa4_title":           "Trazabilidad IP",
    "etapa4_subtitle":        "OpenTimestamps blockchain + notarización",
    "etapa4_what_does":       "Estampar archivos críticos del proyecto en blockchain Bitcoin para fijar fecha de descubrimiento. Funciona en 2 pasos: stamp (rápido) + upgrade (24h).",
    "etapa4_what_affects":    "Crea archivos .ots al lado de cada archivo vigilado. Los .ots son tu prueba criptográfica de fecha — NO los borres nunca. El estado de blockchain es público e inmutable.",
    "etapa4_safe_1":          "Refrescar estado (consulta de read-only)",
    "etapa4_safe_2":          "Ver lista de archivos vigilados",
    "etapa4_safe_3":          "Estampar archivos nuevos (crea .ots, no afecta original)",
    "etapa4_safe_4":          "Upgrade a blockchain (descarga prueba, no afecta original)",
    "etapa4_safe_5":          "Verificar un .ots específico",
    "etapa4_critical_1":      "Borrar archivos .ots (PIERDES prueba de timestamp)",
    # Risk Calibration (Wet-lab feasibility)
    "risk_title":      "Wet-lab Feasibility Risk Calibration",
    "risk_subtitle":   "Probabilidad informada pre-experimental (NO certeza). Objetivo: fallar menos tontamente.",
    "risk_btn_refresh":"Refrescar tabla",
    "risk_log_label":  "Salida en vivo",
    # Expertos (Feedback Tracker + Models + Roadmap)
    "expert_tracker_title":    "Expert Feedback Tracker",
    "expert_tracker_subtitle": "Registro de expertos contactados, respuestas y acciones derivadas.",
    "tracker_btn_add":         "+ Añadir experto",
    "tracker_btn_edit":        "Editar seleccionado",
    "tracker_btn_refresh":     "Refrescar",
    "tracker_btn_export":      "Exportar CSV",
    "tracker_detail_title":    "Detalle del experto seleccionado",
    "models_title":            "Biological Models Matrix",
    "models_subtitle":         "Modelos experimentales: qué sirven, riesgo, ruta que validan.",
    "roadmap_title":           "Experimental Roadmap",
    "roadmap_subtitle":        "Flujo secuencial: computational → presentation (A) → immunogenicity (B) → revision externa.",
    "experts_subtab_tracker":  "📋  Feedback Tracker",
    "experts_subtab_models":   "🧪  Biological Models",
    "experts_subtab_roadmap":  "🗺️  Experimental Roadmap",
    # Notario blockchain (OpenTimestamps)
    "notario_title":       "Notario blockchain — OpenTimestamps",
    "notario_subtitle":    "Prueba criptográfica de fecha de los archivos críticos del proyecto",
    "notario_btn_stamp":   "Estampar TODOS los nuevos",
    "notario_btn_upgrade": "Upgrade a blockchain (pendientes)",
    "notario_btn_all":     "Estampar + Upgrade",
    "notario_btn_refresh": "Refrescar estado",
    "notario_btn_pick":    "Estampar archivo específico…",
    "notario_log_label":   "Salida en vivo",
    "notario_col_file":    "Archivo (relativo a IP_REGISTROS)",
    "notario_col_status":  "Estado",
    # Atlas Molecular APA
    "atlas_title":            "Atlas Molecular APA — candidatos priorizados",
    "atlas_subtitle":         ("Vista interna: muestra secuencias peptídicas para inspección técnica local. "
                               "Agrupa y cruza evidencia computacional por gen driver. "
                               "Refleja el principio: el síndrome de Conn / APA "
                               "no es una sola enfermedad, sino varios subtipos "
                               "moleculares. No destinada a "
                               "distribución pública."),
    "atlas_refresh":          "Actualizar",
    "atlas_menu_actions":     "Acciones",
    "atlas_menu_reports":     "Reportes",
    "atlas_menu_advanced":    "Avanzado",
    "atlas_open_report":      "Abrir reporte HTML",
    "atlas_export_cocktail":  "Exportar cocktail",
    "atlas_optimize_latam":   "Optimizar LATAM",
    "atlas_validate_latam_top": "Validar LATAM Top 5",
    "atlas_prelab_package":   "Generar paquete pre-lab",
    "atlas_prelab_gate":      "Validar pendientes pre-lab Top 10",
    "atlas_survival_optimizer": "Optimizar supervivencia wet-lab",
    "atlas_close_prelab_lot": "Cerrar lote pre-lab",
    "atlas_col_peptide":      "Péptido",
    "atlas_col_gene":         "Gen driver",
    "atlas_col_mutation":     "Mutación",
    "atlas_col_subtype":      "Subtipo molecular",
    "atlas_col_npeptides":    "Péptidos",
    "atlas_col_hla":          "HLA representativos",
    "atlas_col_mhcflurry":    "MHCflurry",
    "atlas_col_netmhc":       "NetMHCpan",
    "atlas_col_abc":          "Score A+B+C",
    "atlas_col_coverage":     "Cobertura",
    "atlas_col_safety":       "Estado seguridad",
    "atlas_col_risk":         "Riesgo off-target",
    "atlas_col_tier":         "Tier",
    "atlas_col_priority":     "Prioridad experimental",
    "atlas_legend":           ("Vista computacional interna. A+B+C integra estabilidad, procesamiento y cobertura; "
                               "seguridad cruza BLAST, CYP11B1 y panel esteroidogénico. "
                               "Los subtipos EXCLUDED no se priorizan para inmunología."),
    "atlas_no_data":          "Sin datos cargados aún",
    "atlas_footer_empty":     "Ejecuta NetMHCpan + BLAST primero",
    "atlas_footer_prefix":    "Actualizado",
    "atlas_summary_empty":    "Sin candidatos cargados aún.",
    "atlas_summary_rows":     "{n} candidatos cargados. Ejecuta A+B+C para ver cobertura de cocktail.",
    "atlas_summary_prelab":    "Shortlist pre-lab: {n} READY | top: {top} | siguiente: validar otro Top 10 o cerrar lote.",
    "atlas_summary_cocktail": ("Cocktail computacional: {n} péptidos | cobertura LATAM estimada {cov}% | "
                               "alelos: {alleles} | veredicto: {verdict}"),
    "atlas_report_missing_title": "Reporte no encontrado",
    "atlas_report_missing_msg":   "Aún no hay reportes HTML en results/reportes/.",
    "atlas_export_none_title":    "Nada que exportar",
    "atlas_export_none_msg":      "No hay candidatos marcados por A+B+C como cocktail actual.",
    "atlas_export_done_title":    "Cocktail exportado",
    "atlas_export_done_msg":      "Generado en results/reportes/:\n{csv}\n{html}",
    "atlas_run_expansion":    "Ejecutar Expansión",
    "atlas_run_all":          "Re-correr TODO sobre set EXPANDIDO",
    "atlas_runall_confirm_title": "Re-ejecutar pipeline completo con set EXPANDIDO",
    "atlas_runall_confirm_msg":   ("¿Ejecutar Asistente Maestro --run-all con "
                                   "set EXPANDIDO (22 mutaciones)?\n\n"
                                   "• Activa CONN_CURE_EXPANDED_SET=1\n"
                                   "• Epitope Expander usará las 22 mutaciones\n"
                                   "  documentadas (KCNJ5×7, CACNA1D×6,\n"
                                   "  ATP1A1×4, ATP2B3×2, CTNNB1×3)\n"
                                   "• Las 14 herramientas re-corren sobre\n"
                                   "  los nuevos candidatos\n\n"
                                   "⏱️  Tiempo estimado: 30-50 minutos\n"
                                   "(BLAST EBI es el cuello de botella).\n\n"
                                   "• Se abre una consola nueva.\n"
                                   "• NO cierres esa ventana hasta que termine.\n"
                                   "• Los JSON viejos NO se sobreescriben.\n"
                                   "• Cada herramienta genera nuevo JSON.\n\n"
                                   "¿Continuar?"),
    "atlas_runall_running_title": "Pipeline completo en ejecución",
    "atlas_runall_running_msg":   ("El Asistente Maestro está corriendo en "
                                   "una consola nueva (--run-all).\n\n"
                                   "Puedes minimizar esta GUI mientras "
                                   "trabaja. Verás el progreso paso a paso "
                                   "en la consola nueva.\n\n"
                                   "Cuando termine (30-50 min), vuelve a "
                                   "esta pestaña y pulsa '↻ Actualizar' "
                                   "para ver los subtipos actualizados."),
    "atlas_confirm_title":    "Confirmar ejecución de expansión",
    "atlas_confirm_msg":      ("¿Ejecutar epitope_expander con el set "
                               "EXPANDIDO de 22 mutaciones documentadas?\n\n"
                               "• El proceso abre una consola nueva.\n"
                               "• Tarda varios minutos.\n"
                               "• Los JSON antiguos NO se sobreescriben.\n"
                               "• Genera un JSON nuevo timestamped en "
                               "results/sesiones/.\n\n"
                               "Después de terminar, ejecuta el Asistente "
                               "Maestro para procesar los nuevos candidatos "
                               "por NetMHCpan + BLAST + capas siguientes.\n\n"
                               "¿Continuar?"),
    "atlas_running_title":    "Expansión iniciada",
    "atlas_running_msg":      ("La expansión está corriendo en una consola "
                               "nueva.\n\nNO cierres esa ventana hasta que "
                               "termine.\n\nCuando termine, vuelve aquí y "
                               "pulsa '↻ Actualizar' para ver los nuevos "
                               "subtipos."),
    "atlas_error_title":      "Error en expansión",
    "atlas_err_wrapper_missing": "No se encontró el wrapper:\n{p}",
    "atlas_err_json_missing":    "No se encontró el JSON de entrada:\n{p}",
    "atlas_err_launch_expansion": "Error al lanzar la expansión:\n{err}",
    "atlas_err_launch_pipeline":  "Error al lanzar el pipeline completo:\n{err}",
    "atlas_err_latam_missing":    "No se encontro el optimizador LATAM:\n{p}",
    "atlas_err_launch_latam":     "Error al lanzar optimizacion LATAM:\n{err}",
    "atlas_latam_running_title":  "Optimizacion LATAM iniciada",
    "atlas_latam_running_msg":    ("Generando reporte local de cobertura South America/LATAM.\n\n"
                                   "No usa creditos ni APIs pagas.\n"
                                   "Cuando termine, se abrira un HTML con los candidatos "
                                   "que conviene validar para subir cobertura."),
    "atlas_err_latam_top_missing": "No se encontro el validador LATAM Top:\n{p}",
    "atlas_err_launch_latam_top":  "Error al lanzar validacion LATAM Top:\n{err}",
    "atlas_latam_top_confirm_title": "Validar candidatos LATAM Top 5",
    "atlas_latam_top_confirm_msg": ("Esto validara los 5 mejores candidatos del reporte LATAM.\n\n"
                                    "Incluye BLAST humano EBI, seguridad adrenal y A+B+C.\n"
                                    "Puede tardar 10-25 minutos segun EBI.\n\n"
                                    "No modifica el cocktail ni el dossier principal; genera un anexo HTML.\n\n"
                                    "¿Continuar?"),
    "atlas_latam_top_running_title": "Validacion LATAM Top 5 iniciada",
    "atlas_latam_top_running_msg": ("La validacion esta corriendo en Consola.\n\n"
                                    "Puedes dejarla trabajar. Al terminar abrira un HTML "
                                    "con el resumen BLAST + seguridad + A+B+C."),
    "atlas_err_prelab_missing": "No se encontro el generador pre-lab:\n{p}",
    "atlas_err_launch_prelab":  "Error al lanzar paquete pre-lab:\n{err}",
    "atlas_prelab_confirm_title": "Generar paquete pre-lab",
    "atlas_prelab_confirm_msg": ("Generar Top 20 experimental, Top 50 reserva, "
                                 "Top 100 archivo, familias de rescate y rama "
                                 "sintetica separada?\n\n"
                                 "No modifica el dossier principal ni el cocktail. "
                                 "Solo crea JSON/CSV/HTML timestamped."),
    "atlas_prelab_running_title": "Paquete pre-lab iniciado",
    "atlas_prelab_running_msg": ("El paquete pre-lab se esta generando en Consola.\n\n"
                                 "Al terminar se abrira un HTML con Top 20, reserva, "
                                 "rescate y excluidos."),
    "atlas_err_prelab_gate_missing": "No se encontro el validador pre-lab:\n{p}",
    "atlas_err_launch_prelab_gate":  "Error al lanzar validador pre-lab:\n{err}",
    "atlas_prelab_gate_confirm_title": "Validar pendientes pre-lab Top 10",
    "atlas_prelab_gate_confirm_msg": ("Esto toma los primeros 10 candidatos con Enviar lab=NO "
                                      "y gate NEEDS_BLAST_STEROID_ABC.\n\n"
                                      "Corre BLAST humano EBI + panel esteroidogenico + A+B+C.\n"
                                      "Puede tardar 20-60 minutos segun EBI.\n\n"
                                      "No modifica el dossier. Genera un anexo y luego puedes "
                                      "regenerar el paquete pre-lab para promover nuevos YES.\n\n"
                                      "Continuar?"),
    "atlas_prelab_gate_running_title": "Validacion pre-lab iniciada",
    "atlas_prelab_gate_running_msg": ("La validacion de pendientes pre-lab esta corriendo en Consola.\n\n"
                                      "Al terminar abrira un HTML. Luego vuelve a generar "
                                      "el paquete pre-lab para actualizar los YES/NO."),
    "atlas_err_survival_missing": "No se encontro el optimizador wet-lab:\n{p}",
    "atlas_err_launch_survival":  "Error al lanzar optimizador wet-lab:\n{err}",
    "atlas_survival_running_title": "Optimizador wet-lab iniciado",
    "atlas_survival_running_msg": ("Calculando supervivencia estimada del panel y cola de accion.\n\n"
                                   "No usa red ni APIs pagas. Al terminar abrira un HTML."),
    "atlas_err_close_lot_missing": "No se encontro el cerrador de lote pre-lab:\n{p}",
    "atlas_err_launch_close_lot":  "Error al cerrar lote pre-lab:\n{err}",
    "atlas_close_lot_confirm_title": "Cerrar lote pre-lab",
    "atlas_close_lot_confirm_msg": ("Automatiza los pasos posteriores a una validacion pre-lab terminada:\n\n"
                                    "1. Regenera el paquete pre-lab.\n"
                                    "2. Recalcula supervivencia wet-lab.\n"
                                    "3. Genera un reporte con la siguiente accion.\n\n"
                                    "No lanza BLAST ni valida nuevos pendientes.\n\n"
                                    "Continuar?"),
    "atlas_close_lot_running_title": "Cierre de lote iniciado",
    "atlas_close_lot_running_msg": ("Cerrando lote pre-lab en Consola.\n\n"
                                    "Al terminar abrira un HTML con la decision: falta 3D, "
                                    "validar otro Top 10 o shortlist consolidada."),
    # Dashboard — secciones
    "sec_score":      "🎯  CONFIANZA DE INVESTIGACIÓN",
    "sec_cycle":      "📊  ESTADO DEL CICLO",
    "sec_dims":       "🔬  DESGLOSE POR DIMENSIÓN",
    "sec_race":       "🏁  CARRERA DE ESTRATEGIAS — META: 85%",
    "sec_findings":   "💡  ÚLTIMOS HALLAZGOS",
    # Métricas
    "m_ciclo":        "🔄 Ciclo",
    "m_gasto":        "💰 Gasto USD",
    "m_prob":         "📈 Probabilidad",
    "m_hallazgos":    "🔍 Hallazgos",
    "m_uptime":       "⏱ Uptime",
    # Consola
    "con_title":      "📟 CONSOLA EN VIVO",
    "con_filter":     "Filtrar:",
    "con_autoscroll": "Auto-scroll",
    "con_clear":      "🗑 Limpiar",
    "con_waiting":    "Esperando inicio...",
    # Barra estado
    "sb_tray":        "🔽  Minimizar al tray",
    "sb_min":         "🔽  Minimizar",
    # Diálogos
    "dlg_already":    "El proceso ya está corriendo.",
    "dlg_stop_q":     "¿Detener el proceso?\nEl checkpoint se guarda automáticamente.",
    "dlg_new_q":      "El proceso está corriendo. ¿Detenerlo e iniciar ciclo nuevo?",
    "dlg_quit_msg":   "El proceso está corriendo.\n\n"
                      "SÍ = Salir y detener el proceso\n"
                      "NO = Minimizar al tray (sigue corriendo)\n"
                      "CANCELAR = Volver",
    "dlg_stop":       "Detener",
    "dlg_new_cycle":  "Nuevo ciclo",
    "dlg_quit":       "Salir",
    # Toggles
    "btn_lang":       "EN",
    "btn_theme_dark": "🌙 Dark",
    "btn_theme_light":"☀️ Light",
    # Info
    "info_hotreload": (
        "ℹ️  No es necesario cerrar la interfaz al detener el proceso.\n"
        "   Pulsa INICIAR o 1 CICLO + PAUSA para retomar con el código más reciente."
    ),
    # Barra de estado inferior
    "sb_ciclo":   "Ciclo",
    "sb_score":   "Score",
    "sb_gasto":   "Gasto",
    "sb_uptime":  "Uptime",
    # Consola
    "con_cleared":    "Consola limpiada.",
    "con_lines":      "Líneas",
    "con_buffer":     "Buffer",
    # Config panel — secciones
    "cfg_apis":       "🔑  CLAVES DE API",
    "cfg_model":      "🤖  MODELO DE IA",
    "cfg_budget":     "💰  PRESUPUESTO (USD)",
    "cfg_email_sec":  "📧  EMAIL Y DESTINATARIOS",
    "cfg_exec":       "⚙️  EJECUCIÓN",
    "cfg_security":   "🔒  SEGURIDAD Y OUTREACH",
    "cfg_save":       "💾  GUARDAR CONFIGURACIÓN",
    "cfg_reset_btn":  "🔄  Resetear contador de gasto",
    "cfg_add":        "➕ Agregar",
    "cfg_remove":     "🗑 Quitar",
    "cfg_recipients": "Destinatarios del reporte",
    "cfg_outreach_cb":"Outreach MANUAL (recomendado — emails a universidades requieren acción humana)",
    "cfg_saved_title":"Guardado",
    "cfg_saved_ok":   "Configuración guardada correctamente.\nLos cambios se aplican al próximo ciclo.",
    "cfg_err_title":  "Error al guardar",
    "cfg_reset_title":"Resetear gasto",
    "cfg_reset_q":    "¿Borrar el contador de gasto acumulado?\nÚsalo solo cuando hayas recargado créditos en Anthropic.",
    "cfg_reset_ok":   "Listo",
    "cfg_reset_done": "Contador de gasto reseteado.",
    "cfg_note":       "⚠ Las claves de API se guardan en .env (nunca en el código).\nLos cambios de parámetros se aplican al próximo ciclo.",
    "cfg_wf_section":  "🧪  WORKFLOW DE DESCUBRIMIENTO (agentes)",
    "cfg_wf_topn":     "Tamaño del embudo genome-wide (top-N)",
    "cfg_wf_mincorr":  "Co-expresión mínima |r| para entrar al pool",
    "cfg_wf_fdr":      "FDR q-valor (significancia)",
    "cfg_wf_flat":     "Umbral señal 'plana' |log2FC| (cross-dataset)",
    "cfg_wf_coexpr":   "Umbral score de eje para línea co-expresión",
    "cfg_wf_save":     "💾  Guardar workflow",
    "cfg_wf_reset":    "🔄  Restaurar valores por defecto",
    "cfg_wf_saved":    "Parámetros de workflow guardados.\nSe aplican la próxima vez que corras los agentes.",
    "cfg_wf_reset_q":  "¿Restaurar los parámetros de workflow a sus valores por defecto?",
    "cfg_wf_reset_done":"Parámetros de workflow restaurados a default.",
    "cfg_wf_tip_topn": "Cuántos candidatos genome-wide pasan a convergencia/shortlist. Más alto = más candidatos a revisar (no relaja gates). Default 120.",
    "cfg_wf_tip_mincorr":"Correlación mínima con el eje CYP11B2 para considerar un gen. Default 0.5.",
    "cfg_wf_tip_fdr":  "q-valor Benjamini-Hochberg para marcar 'significativo'. Default 0.10.",
    "cfg_wf_tip_flat": "Por debajo de este |log2FC| la señal se considera plana (no cuenta como confirmada/discordante). Default 0.15.",
    "cfg_wf_tip_coexpr":"Score de ligadura al eje ≥ esto cuenta como línea de co-expresión en convergencia. Default 45.",
    # Dashboard — semáforo APIs
    "dash_api_status":    "🚦  Estado APIs",
    "dash_verified":      "Verificado:",
    "dash_not_verified":  "Sin verificar",
    # Outreach panel — estático
    "out_attachments":    "  📎 Adjuntos  ",
    "out_recipients_lbl": "  📬 Destinatarios  ",
    "out_preview_lbl":    "  👁 Preview del email  ",
    "out_preview_hint":   "Selecciona un destinatario para ver el email →",
    "out_view_es":        "🌐 Ver en Español",
    "out_view_en":        "🌐 Ver en Inglés (EN)",
    "out_col_name":       "Nombre / Institución",
    "out_col_lang":       "Idioma",
    "out_col_status":     "Estado",
    "out_add":            "➕ Agregar destinatario",
    "out_edit":           "✏️ Editar seleccionado",
    "out_delete":         "🗑 Eliminar",
    "out_sel_all":        "☑ Selec. todos",
    "out_desel_all":      "☐ Deselec. todos",
    "out_sent":           "✅ Enviado",
    "out_pending":        "⏳ Pendiente",
    "out_send_btn":       "📧  ENVIAR SELECCIONADOS",
    "out_test_btn":       "🧪  Enviar prueba a MI correo",
    "out_no_sel":         "Sin selección",
    "out_no_sel_msg":     "Selecciona al menos un destinatario (clic en ✓).",
    "out_del_confirm":    "Eliminar",
    "out_del_q":          "¿Eliminar a {name}?",
    "out_attach_auto":    "✅  Adjuntos enviados automáticamente por SMTP.  📄 Blueprint = HTML (abre en navegador)  📁 NDAs = TXT",
    # Outreach — diálogo envío SMTP
    "out_dlg_test":       "🧪 Prueba de email",
    "out_dlg_send":       "📧 Enviar email",
    "out_body_lbl":       "Cuerpo (editable):",
    "out_lang_note":      "(el email se enviará en el idioma que esté visible)",
    "out_toggle_es":      "🌐 Ver en ESPAÑOL",
    "out_toggle_en":      "🌐 Ver en INGLÉS (EN)",
    "out_attach_lbl":     "📎 Adjuntos:",
    "out_add_file":       "+ Agregar archivo",
    "out_regen_blueprint":"Regenerar blueprint HTML",
    "out_regen_working":  "Generando blueprint...",
    "out_regen_done":     "Blueprint actualizado: {name}",
    "out_from":           "Desde:",
    "out_no_email":       "sin email",
    "out_no_pass":        "sin contraseña configurada",
    "out_no_smtp_pass":   "❌ Sin contraseña SMTP — añade EMAIL_PASSWORD al .env",
    "out_close":          "✅ Cerrar",
    "out_copy":           "📋 Copiar cuerpo",
    "out_send_now":       "📤  ENVIAR AHORA",
    "out_sending":        "⏳ Enviando…",
    "out_sent_ok":        "✅ Enviado a {dest}",
    "out_none_attach":    "(ninguno — pulsa + Agregar archivo)",
    "out_select_file":    "Seleccionar adjunto(s)",
    "out_view_file":      "👁 Ver",
    "out_attach_desc_html": "Blueprint HTML (se abre en navegador — abre con Chrome/Edge)",
    "out_attach_desc_pdf":  "Blueprint PDF",
    "out_attach_desc_txt":  "NDA — Acuerdo de Confidencialidad",
    # Outreach — envío masivo
    "out_batch_title":    "📧 Envío masivo",
    "out_batch_sending":  "Enviando a {n} destinatario(s) por SMTP.",
    "out_attach_all":     "📎 Adjuntos a incluir en TODOS:",
    "out_start_send":     "📤  INICIAR ENVÍO",
    "out_completed":      "✅ Completado",
    "out_sent_count":     "── {ok}/{total} enviados ──",
    # Outreach — diálogo editar destinatario
    "out_edit_name":      "Nombre completo",
    "out_edit_inst":      "Institución",
    "out_edit_email":     "Email",
    "out_edit_lang":      "Idioma (EN/ES/FR)",
    "out_edit_subject":   "Asunto (opcional)",
    "out_save":           "Guardar",
    "out_cancel":         "Cancelar",
    "out_err":            "Error",
    "out_err_email":      "Email inválido.",
    "out_err_name":       "Nombre requerido.",
    # Tab Ayuda
    "help_content": """
╔═══════════════════════════════════════════════════════════════════════════╗
║         🧬  CONN-CURE — Control Center de Investigación Multi-Agente     ║
╚═══════════════════════════════════════════════════════════════════════════╝

OBJETIVO: Construir un dossier computacional AMBER para Sindrome de Conn (APA).
          Baxdrostat es comparador/puente; Pembrolizumab es solo analogia.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CÓMO USAR:

  ▶ INICIAR CONTINUO:  Corre ciclos automáticamente. Para solo si se agota el presupuesto.
  ▷ 1 CICLO + PAUSA:  Corre un ciclo completo, ejecuta post-ciclo y se detiene.
  ⏹ DETENER:           Para el proceso. El checkpoint se guarda automáticamente.
  ↺ NUEVO CICLO:       Ignora el checkpoint y empieza un ciclo fresco.

  ✅ IMPORTANTE: NO es necesario cerrar esta interfaz al detener el proceso.
     Solo pulsa INICIAR o 1 CICLO + PAUSA para retomar. El código se recarga
     automáticamente en cada nuevo inicio.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DASHBOARD (pasa el cursor sobre cualquier elemento para ver su descripción):
  • Score global 0-100 con barra de progreso
  • Meta: 85% = suficiente para recomendar paso a laboratorio físico
  • Carrera de estrategias A/B/C
  • Se actualiza automáticamente cada 2 segundos

CONSOLA:
  • Output en tiempo real con código de colores por agente
  • Filtro de texto, auto-scroll configurable

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TOKENS NECESARIOS:
  • ANTHROPIC_API_KEY  — OBLIGATORIO  (console.anthropic.com)
  • HF_TOKEN          — Estructura 3D péptidos (huggingface.co/settings/tokens)
  • KAGGLE USERNAME + TOKEN — GPU gratis para MD (kaggle.com → Settings → API)

PARA INSTALAR SYSTEM TRAY:
  pip install pystray pillow
""",
    # Kaggle panel — botones agregados 2026-05-19
    "kg_blast":          "🛡️  Validar BLAST (Agent 11)",
    "kg_blast_busy":     "⏳  BLAST corriendo...",
    "kg_admet":          "💊  Correr ADMET (RDKit)",
    "kg_admet_busy":     "⏳  ADMET...",
    "kg_mut_wt":         "🔬  Comparación MUT vs WT (Kaggle)",
    "kg_md_blast_combo": "🚀  Iniciar MD + BLAST (combo)",
    "kg_recalc":         "🔢  Recalcular veredictos (sin GPU)",
    "kg_legend_post":    "ADMET: requiere RDKit | MUT vs WT: lanza nuevo Kaggle (8-10h)",
    "kg_legend_combo":   "Combo: lanza Kaggle MD y al toque BLAST en paralelo | Recalc: re-aplica criterios a JSONs existentes",
    # Validacion 3D
    "v3d_title":        "🧬  Validación estructural 3D de complejos pMHC",
    "v3d_info":         ("Selecciona uno o varios candidatos y elige una opción de validación.\n"
                         "• AlphaFold Server (Google) — mejor calidad, manual, gratis con cuenta Google\n"
                         "• ColabFold — gratis en Colab, soporta pMHC complex\n"
                         "• ESMFold — automático vía HuggingFace, solo péptido aislado (sanity check)"),
    "v3d_col_seq":      "Péptido",
    "v3d_col_gen":      "Gen / Mutación",
    "v3d_col_ic50":     "IC50 mín",
    "v3d_col_verd":     "Veredicto",
    "v3d_col_alelos":   "Alelos HLA",
    "v3d_btn_af":       "📤 AlphaFold Server (mejor)",
    "v3d_btn_cf":       "🖥️ Abrir ColabFold",
    "v3d_btn_esm":      "⚡ ESMFold automático",
    "v3d_btn_import":   "📥 Importar PDB/CIF (cerrar loop)",
    "v3d_import_title": "Importar estructura descargada de AlphaFold/ColabFold",
    "v3d_no_candidates": "Sin candidatos cribados — corre primero 'VALIDAR MHC' en la barra superior",
    "v3d_no_source":    "(sin fuente cargada)",
    "v3d_no_sel":       "Selecciona al menos un péptido en la tabla.",
    "v3d_loaded":       "{n} candidatos cargados — selecciona y elige acción.",
    # Semáforo de ciclos
    "sec_ciclos_salud":  "Salud de los ciclos",
    "ciclos_plateau":    "⚠  PLATEAU DETECTADO: los últimos 3 ciclos generaron <5 hallazgos. "
                         "Atacá Inmunología, Seguridad y Farmacología con trabajo técnico — "
                         "no con más iteraciones.",
    # Tabs nuevas
    "tab_candidates":    "🧪 Candidatos",
    "tab_roles":         "🧩 Roles",
    # Panel de Roles de investigación
    "roles_header":      "🧩 Roles de Investigación — ejecutables desde la interfaz",
    "roles_help_btn":    "❓ Ayuda / Help",
    "roles_reminder":    "Hipótesis computacionales para revisión experta · "
                         "lab_ready = False · seguridad y evidencia biológica no establecidas",
    "roles_log_intro":   "Elegí un rol y un paso para ejecutar. La salida aparece acá.\n",
    "roles_busy":        "\n[ocupado] esperá a que termine el paso actual.\n",
    "roles_fin":         "\n[fin] código: {code}\n",
    "roles_does":        "Hace: {text}",
    "roles_not_proves":  "NO prueba: {text}",
    "roles_model_untrained": "⚪ Modelo APA: NO entrenado todavía — pulsá Gatekeeper "
                             "(entrena en segundos, no queda corriendo).",
    "roles_model_trained":   "🟢 Modelo APA ENTRENADO: {gen} · {auc} · {n} candidatos · "
                             "entrena en segundos (no queda corriendo en segundo plano).",
    "roles_model_unreadable": "🟡 Modelo APA: reporte ilegible; re-corré Gatekeeper.",
    # Cargar 2do dataset (file-picker import_apa)
    "roles_load_btn":    "📥 Cargar 2do dataset APA (archivo CSV)…",
    "roles_load_title":  "Elegí el CSV de expresión APA (APA-vs-normal)",
    "roles_load_filter": "CSV de expresión APA",
    "roles_load_none":   "[cancelado] no se eligió archivo.\n",
    "roles_load_run":    "Importando 2do dataset APA: {path}\n",
    "roles_load_hint":   ("Carga un dataset APA-vs-normal (CSV) y regenera la cartera "
                          "teranóstica. NO es lab-ready; es evidencia externa para "
                          "cruzar (consistencia cross-dataset)."),
    "roles_help_title":  "Ayuda / Help — Roles de Investigación",
    # Panel V30 Investigación
    "tab_v30":           "🧭 V30 Investigación",
    "v30_title":         "CONN-CURE v30 — Investigación por grupos de agentes",
    "v30_intro":         ("V30 no maquilla 0 candidatos seguros. Convierte AMBER en "
                          "tareas de evidencia, briefs y paquetes de revisión. V30.2 "
                          "es la entrada de evidencia biológica real."),
    "v30_help_btn":      "❓ Ayuda / Help",
    "v30_help_title":    "Ayuda / Help — V30 Investigación",
    "v30_sec_base":      "Base v30",
    "v30_sec_exec":      "v30.1 Ejecutores",
    "v30_sec_evidence":  "v30.2 Evidencia real / expansión",
    "v30_btn_genplan":   "Generar plan",
    "v30_btn_openreport": "Abrir reporte",
    "v30_btn_openresults": "Abrir resultados",
    "v30_btn_openjson":  "Abrir JSON",
    "v30_btn_t06":       "T06 Expert Packet",
    "v30_btn_runall":    "Ejecutar todo v30.1",
    "v30_btn_extbrief":  "Brief externo",
    "v30_btn_zip":       "Paquete ZIP",
    "v30_btn_templates": "Crear plantillas",
    "v30_btn_openevidence": "Abrir carpeta evidencia",
    "v30_btn_ingest":    "Ingerir evidencia",
    "v30_btn_expand":    "Expandir candidatos",
    "v30_btn_runall2":   "Ejecutar V30.2 todo",
    "v30_intro_text":    ("CONN-CURE v30 — Research Agent Groups\n"
                          "========================================================================\n\n"
                          "Ruta recomendada:\n"
                          "  1) Generar plan\n"
                          "  2) T06 Expert Packet\n"
                          "  3) Brief externo\n"
                          "  4) Paquete ZIP\n"
                          "  5) V30.2: Crear plantillas → llenar CSV con evidencia real → "
                          "Ejecutar V30.2 todo\n\n"
                          "Importante:\n"
                          "  V30.2 no inventa evidencia. Si los CSV quedan vacíos o con "
                          "ADD_REAL_...,\n  el sistema seguirá marcando falta MS / IHC / "
                          "segundo dataset / Dim 5.\n\n"
                          "Primer paso ahora: pulsá 'Crear plantillas' y luego "
                          "'Abrir carpeta evidencia'."),
    "v30_help_es":       ("V30 organiza la investigación en 3 bloques, de izquierda a derecha:\n\n"
                          "  • Base v30: genera el PLAN (qué tareas de evidencia faltan) y abre\n"
                          "    el reporte / resultados / JSON.\n"
                          "  • v30.1 Ejecutores: produce el Expert Packet, el brief NO confidencial\n"
                          "    y el paquete ZIP listo para revisión manual (no envío automático).\n"
                          "  • v30.2 Evidencia real: crea plantillas CSV, las ingiere y expande\n"
                          "    candidatos SOLO con evidencia real que vos cargás.\n\n"
                          "Ruta sugerida: Generar plan → T06 → Brief externo → Paquete ZIP →\n"
                          "V30.2 (plantillas → llenar CSV → Ejecutar V30.2 todo).\n\n"
                          "NO prueba nada lab-ready: sin evidencia real (MS/IHC/2º dataset/Dim5)\n"
                          "el sistema sigue marcando lo que falta. Todo es para revisión experta."),
    "v30_help_en":       ("V30 organizes research into 3 blocks, left to right:\n\n"
                          "  • v30 Base: generates the PLAN (which evidence tasks are missing) and\n"
                          "    opens the report / results / JSON.\n"
                          "  • v30.1 Executors: produces the Expert Packet, the NON-confidential\n"
                          "    brief and the ZIP package ready for manual review (no auto-send).\n"
                          "  • v30.2 Real evidence: creates CSV templates, ingests them and expands\n"
                          "    candidates ONLY with real evidence that you load.\n\n"
                          "Suggested path: Generate plan → T06 → External brief → ZIP package →\n"
                          "V30.2 (templates → fill CSV → Run all V30.2).\n\n"
                          "It proves nothing lab-ready: without real evidence (MS/IHC/2nd dataset/\n"
                          "Dim5) the system keeps flagging what is missing. All for expert review."),
    # Config panel — etiquetas de campo
    "cfg_lbl_anthropic": "Anthropic (Claude)",
    "cfg_lbl_gemini": "Google Gemini",
    "cfg_lbl_deepseek": "DeepSeek",
    "cfg_lbl_emailpass": "Contraseña Email Gmail",
    "cfg_lbl_hf": "HuggingFace Token",
    "cfg_lbl_kaggle_user": "Usuario Kaggle",
    "cfg_lbl_kaggle_token": "Token API Kaggle",
    "cfg_lbl_ncbi": "NCBI API Key",
    "cfg_lbl_model": "Modelo primario",
    "cfg_lbl_maxtokens": "Tokens máx respuesta",
    "cfg_lbl_thinking": "Tokens razonamiento extendido",
    "cfg_lbl_budget_max": "Máximo USD (parar aquí)",
    "cfg_lbl_budget_alert": "Alerta USD (email de aviso)",
    "cfg_lbl_budget_beep": "Pitido USD (aviso sonoro)",
    "cfg_lbl_sender": "Email remitente",
    "cfg_lbl_smtp": "Puerto SMTP",
    "cfg_lbl_cycle_hours": "Horas entre ciclos",
    "cfg_lbl_email_hours": "Horas entre reportes email",
    "cfg_lbl_pubmed": "Artículos PubMed por búsqueda",
    # Config panel — tooltips
    "cfg_tip_anthropic": "Obligatoria — console.anthropic.com",
    "cfg_tip_gemini": "Agente 1 literatura pública",
    "cfg_tip_deepseek": "Solo Agente 7 (datos públicos ChEMBL)",
    "cfg_tip_emailpass": "Contraseña de App, no la normal — myaccount.google.com > Seguridad",
    "cfg_tip_hf": "huggingface.co/settings/tokens",
    "cfg_tip_kaggle_user": "Tu nombre de usuario en kaggle.com",
    "cfg_tip_kaggle_token": "kaggle.com → Settings → Create New Token",
    "cfg_tip_ncbi": "Opcional — aumenta rate limit PubMed. ncbi.nlm.nih.gov/account",
    "cfg_tip_model": "Opus=máxima calidad/costo. Sonnet=equilibrio. Haiku=mínimo costo.",
    "cfg_tip_thinking": "Más tokens = análisis más profundo pero más caro",
    "cfg_tip_budget_max": ("El sistema se detiene cuando el tracker local llega a este "
                           "valor.\nActualizar al recargar créditos en console.anthropic.com"),
    "cfg_tip_sender": "Cuenta Gmail desde donde se envían los reportes",
    "cfg_tip_cycle_hours": "Cada cuántas horas corre un ciclo completo (todos los agentes)",
    "cfg_tip_reset": "Borra gasto_acumulado.json. Úsalo cuando recargues créditos en Anthropic.",
    "cfg_tip_outreach": ("TRUE = los emails se preparan pero NO se envían solos.\nFALSE = "
                         "envío automático (NO usar sin patente provisional SENADI)."),
    # Config panel — ayuda
    "cfg_help_btn": "❓ Ayuda / Help",
    "cfg_help_title": "Ayuda / Help — Configuración",
    "cfg_help_es": ("CONFIGURACIÓN — todo se guarda local (claves -> .env, resto -> config).\n\n"
                    "  • APIs: claves secretas (Anthropic obligatoria). El ojo 👁 muestra/oculta.\n"
                    "  • Modelo IA: modelo y tokens (Opus calidad / Haiku barato).\n"
                    "  • Presupuesto: el sistema SE DETIENE al llegar al máximo USD (tracker local).\n"
                    "  • Email: remitente y destinatarios de los reportes.\n"
                    "  • Ejecución: cada cuántas horas corre un ciclo / reporte.\n"
                    "  • Seguridad: 'Outreach manual' = los emails NO se envían solos (recomendado).\n\n"
                    "Pulsá 'Guardar' para escribir los cambios. Las claves nunca salen de tu equipo."),
    "cfg_help_en": ("SETTINGS — everything is stored locally (keys -> .env, rest -> config).\n\n"
                    "  • APIs: secret keys (Anthropic required). The eye 👁 shows/hides.\n"
                    "  • AI model: model and tokens (Opus quality / Haiku cheap).\n"
                    "  • Budget: the system STOPS when it reaches max USD (local tracker).\n"
                    "  • Email: sender and recipients of the reports.\n"
                    "  • Execution: how many hours between a cycle / report.\n"
                    "  • Safety: 'Manual outreach' = emails are NOT sent automatically (recommended).\n\n"
                    "Press 'Save' to write changes. Keys never leave your machine."),
    # Process Center panel
    "pc_title":          "🧭 Centro de Procesos CONN-CURE",
    "pc_subtitle":       ("Orden lógico: preparar datos → evaluar rutas → fabricar "
                          "candidatos → actualizar mapa → revisar reportes. 0 lab-ready "
                          "automático."),
    "pc_btn_all":        "▶ Ejecutar flujo seguro completo",
    "pc_btn_status":     "↻ Solo actualizar mapa",
    "pc_btn_reports":    "📄 Abrir reportes",
    "pc_btn_clear":      "Limpiar consola",
    "pc_help_btn":       "❓ Ayuda / Help",
    "pc_help_title":     "Ayuda / Help — Centro de Procesos",
    "pc_console_title":  "Consola de ejecución",
    "pc_console_ready":  "Centro listo. Ejecuta paso por paso o el flujo seguro completo.\n",
    "pc_running":        "\n=== Ejecutando: {m} ===\n",
    "pc_exit":           "[exit code] {code}\n",
    "pc_stopped":        "Flujo detenido por error. Revisa la salida anterior.\n",
    "pc_done":           ("\nProceso finalizado. Ahora revisa mapa, Candidate Factory "
                          "y Brief visual.\n"),
    "pc_btn_run":        "Ejecutar",
    "pc_btn_help_step":  "Ayuda",
    "pc_route_label":    "Comandos por ruta del mapa:",
    "pc_btn_run_route":  "Ejecutar ruta seleccionada",
    "pc_route_none":     "No hay pasos ejecutables para esta ruta; usa checklist/revision experta.",
    "pc_script_missing": ("Herramienta local no encontrada: {path}\n"
                          "Puede depender del repo hermano IP_REGISTROS en esta PC.\n"),
    "pc_reports_msg_title": "Reportes",
    "pc_reports_none":   "Aún no hay reportes generados. Ejecuta el flujo primero.",
    "pc_reports_window": "Reportes CONN-CURE",
    "pc_reports_available": "Reportes disponibles",
    "pc_help_es":        ("CENTRO DE PROCESOS: un solo lugar para correr los procesos "
                          "locales, en orden lógico de izquierda a derecha.\n\n"
                          "  0) Preparar evidencia (GTEx/UniProt/GSE64957/HPA).\n"
                          "  1) Evaluar rutas (cartera teranóstica, firma APA).\n"
                          "  2) Fabricar candidatos (Candidate Factory).\n"
                          "  3) Actualizar mapa (dynamic_status) + abrir reportes.\n\n"
                          "Podés correr paso por paso o 'Ejecutar flujo seguro completo'.\n"
                          "NO cambia gates ni scoring; 0 lab-ready automático. Todo es "
                          "para revisión experta."),
    "pc_help_en":        ("PROCESS CENTER: a single place to run the local processes, in "
                          "logical order from left to right.\n\n"
                          "  0) Prepare evidence (GTEx/UniProt/GSE64957/HPA).\n"
                          "  1) Evaluate routes (theranostic portfolio, APA signature).\n"
                          "  2) Build candidates (Candidate Factory).\n"
                          "  3) Update map (dynamic_status) + open reports.\n\n"
                          "You can run step by step or 'Run full safe flow'.\n"
                          "It does NOT change gates or scoring; 0 automatic lab-ready. "
                          "Everything is for expert review."),
    # Atlas Molecular — ayuda
    "atlas_help_btn":    "❓ Ayuda / Help",
    "atlas_help_title":  "Ayuda / Help — Atlas Molecular",
    "atlas_help_es":     ("ATLAS MOLECULAR: compara los candidatos péptido-HLA predichos "
                          "contra atlas y referencias para priorizar hipótesis, y muestra "
                          "el cóctel en una tabla.\n\n"
                          "  • ↻ Actualizar: relee los últimos resultados.\n"
                          "  • Menú 'Avanzado': corre el pipeline completo.\n"
                          "  • Menú 'Reportes': abre el último reporte / exporta el cóctel.\n"
                          "  • Menú 'Acciones': optimizador LATAM, validadores, paquete "
                          "pre-lab y expansión.\n"
                          "  • Tabla: colores por riesgo (verde=óptimo … rojo=alto). "
                          "Doble clic abre el reporte.\n\n"
                          "NO es validación ni lab-ready: son hipótesis priorizadas para "
                          "revisión experta. La presentación natural exige "
                          "inmunopeptidómica MS."),
    "atlas_help_en":     ("MOLECULAR ATLAS: compares the predicted peptide-HLA candidates "
                          "against atlases and references to prioritize hypotheses, and "
                          "shows the cocktail in a table.\n\n"
                          "  • ↻ Refresh: re-reads the latest results.\n"
                          "  • 'Advanced' menu: runs the full pipeline.\n"
                          "  • 'Reports' menu: opens the latest report / exports the cocktail.\n"
                          "  • 'Actions' menu: LATAM optimizer, validators, pre-lab package "
                          "and expansion.\n"
                          "  • Table: risk colors (green=optimal … red=high). Double-click "
                          "opens the report.\n\n"
                          "It is NOT validation or lab-ready: these are prioritized "
                          "hypotheses for expert review. Natural presentation requires "
                          "MS immunopeptidomics."),
    # Kaggle MD panel
    "kg_title":          "🧬 Simulación MD — GPU Kaggle (gratis)",
    "kg_subtitle":       ("Ejecuta dinámica molecular real (OpenMM 100ns) en GPU T4 de "
                          "Kaggle. 30 horas gratis por semana. Desbloquea el tope de "
                          "89.9% → 94.9%."),
    "kg_semaforo_unknown": "❓ DESCONOCIDO",
    "kg_loading":        "Cargando estado…",
    "kg_row_start":      "Inicio del job:",
    "kg_row_elapsed":    "Tiempo transcurrido:",
    "kg_row_remaining":  "Tiempo restante (est):",
    "kg_row_results":    "Resultados locales:",
    "kg_row_url":        "URL del kernel:",
    "kg_btn_start":      "▶  Iniciar Kaggle MD",
    "kg_btn_test":       "🧪  Test rápido (1 péptido)",
    "kg_btn_refresh":    "🔄  Refrescar estado",
    "kg_btn_stop":       "⏹  Detener job",
    "kg_btn_recover":    "📥  Recuperar último",
    "kg_btn_folder":     "📁  Ver resultados",
    "kg_log_live":       "  Log en vivo  ",
    "kg_help_btn":       "❓ Ayuda / Help",
    "kg_help_title":     "Ayuda / Help — Simulación MD (Kaggle)",
    "kg_help_es":        ("SIMULACIÓN MD (Kaggle GPU): corre dinámica molecular real en la "
                          "GPU gratis de Kaggle (30 h/semana) para refinar candidatos.\n\n"
                          "  • Iniciar / Test rápido: lanzan el job MD en Kaggle.\n"
                          "  • Refrescar / Detener / Recuperar / Ver resultados: gestionan "
                          "el job y sus salidas.\n"
                          "  • BLAST / ADMET / mut-vs-WT / combo: análisis post-proceso.\n"
                          "  • La tarjeta de estado muestra el semáforo y los tiempos.\n\n"
                          "Necesita usuario/token Kaggle (pestaña Configuración). NO es "
                          "lab-ready: es refinamiento computacional para revisión experta."),
    "kg_help_en":        ("MD SIMULATION (Kaggle GPU): runs real molecular dynamics on "
                          "Kaggle's free GPU (30 h/week) to refine candidates.\n\n"
                          "  • Start / Quick test: launch the MD job on Kaggle.\n"
                          "  • Refresh / Stop / Recover / View results: manage the job and "
                          "its outputs.\n"
                          "  • BLAST / ADMET / mut-vs-WT / combo: post-processing analyses.\n"
                          "  • The status card shows the traffic light and the timings.\n\n"
                          "Needs a Kaggle username/token (Settings tab). It is NOT "
                          "lab-ready: it is computational refinement for expert review."),
    # ── Strings visibles que faltaban (paneles de pestaña) ──────────────────
    "ui_help_btn": "❓ Ayuda / Help",
    "ui_save": "Guardar",
    "ui_cancel": "Cancelar",
    # Candidate Factory
    "cf_title": "Candidate Factory + Matriz de Evidencia (APA model)",
    "cf_btn_run": "▶ Ejecutar cartera",
    "cf_btn_rerank": "🧪 Re-ranking APA (modelo)",
    "cf_btn_refresh": "↻ Refrescar matriz",
    "cf_btn_report": "📄 Abrir reporte HTML",
    "cf_btn_dossier": "📋 Abrir ficha",
    "cf_reminder": ("Hipótesis computacionales para revisión experta · lab_ready = "
                    "False · GREEN-COMPUTATIONAL ≠ lab-ready · evidencia externa pendiente"),
    "cf_status_ready": "Listo. Clic en una fila para ver por qué su estado.",
    # Dashboard
    "dash_apis": "🚦  Estado APIs",
    "dash_unverified": "Sin verificar",
    "dash_badge_winner": "🏆 GANADORA",
    "dash_badge_meta": "🟢 META CRUZADA",
    "dash_badge_running": "🏃 Corriendo",
    "dash_badge_discarded": "🔴 Descartada",
    "dash_no_cycles": "Sin ciclos previos en estado_global.json",
    # Experts
    "exp_header": "EXPERTOS",
    "exp_route_a": "Ruta A (Presentation)",
    "exp_route_b": "Ruta B (Immunogenicity)",
    # Discovery explainer
    "dx_guide": "GUÍA",
    "dx_prev": "← Paso anterior",
    "dx_next": "Paso siguiente →",
    "dx_technical": "🔧  Detalles técnicos",
    "dx_adjust": "⟳ Ajustar",
    # Stages
    "st_next_actions": "⚠️  Próximas acciones recomendadas:  ",
    "st_all_running": ("✓  Todas las etapas están en marcha. Mantén ciclo: "
                       "outreach + risk + IP defense."),
    # Main window
    "mw_control_center": "🧬  CONN-CURE — Centro de Control",
    "mw_back_map": "← MAPA",
    # Barra de navegación lateral
    "nav_map": "Mapa", "nav_home": "Etapas", "nav_candidates": "Candidatos",
    "nav_processes": "Procesos", "nav_v30": "V30 Investigación", "nav_setup": "Setup",
    "nav_discovery": "Descubrir", "nav_atlas": "Atlas", "nav_risk": "Riesgo",
    "nav_v3d": "3D", "nav_experts": "Expertos", "nav_outreach": "Outreach",
    "nav_ip": "IP", "nav_help": "Ayuda", "nav_safe_flow": "▶ Flujo seguro",
    "nav_path": "🧬 Ruta CONN-CURE", "nav_wizard": "🪄 Asistente",
    "nav_needs": "📋 Estado NEEDS_*", "nav_reports": "📂 Reportes CONN-CURE",
    "nav_findings": "Hallazgos",
    "nav_factory": "🏭 Fábrica de Candidatos",
    "findings_title": "Hallazgos actuales",
    "findings_subtitle": ("Separador honesto entre avance de software y evidencia biologica: "
                          "truth ladder, bloqueos, firma sangre/orina/saliva, HTR4/MC2R y peptidos."),
    "findings_disclaimer": ("Nivel 0 = prueba sintetica del motor, no hallazgo biologico. "
                            "Predicho no significa presentado ni seguro; lab_ready siempre false."),
    "findings_btn_refresh": "Refrescar",
    "findings_btn_write": "Escribir HTML/JSON",
    "findings_btn_json": "Abrir JSON",
    "findings_btn_html": "Abrir HTML",
    "findings_btn_dir": "Abrir carpeta",
    "findings_missing_report": "Reporte no encontrado: {path}. Pulsa 'Escribir HTML/JSON'.",
    "cdf_title": "🏭 Fábrica de Candidatos — descubrimiento",
    "cdf_subtitle": ("Genera candidatos NUEVOS o combinaciones nuevas (firmas de sangre, AND-gates de "
                     "superficie, moléculas/análogos, neoantígenos). Rechaza lo trivial/conocido."),
    "cdf_disclaimer": ("Candidatos = HIPÓTESIS computacionales. No es de uso clínico ni humano; sin fármaco, "
                       "vector, dosis ni recomendación médica. Predicho ≠ presentado; presentado ≠ seguro."),
    "cdf_summary_title": "Resumen de candidatos",
    "cdf_summary_empty": "Sin candidatos todavía. Pulsa 'Ejecutar fábrica completa'.",
    "cdf_console": "Consola",
    "cdf_novel": "Nuevos", "cdf_rejected": "Rechazados (triviales/conocidos)", "cdf_top10": "Top candidatos",
    "cdf_total": "Total generados", "cdf_synthetic_warning": "Aviso smoke sintético",
    "cdf_next_exp": "Siguiente experimento (top)",
    "cdf_running": "=== Ejecutando: {m} ===",
    "cdf_btn_full": "Ejecutar fábrica completa", "cdf_btn_blood": "Firmas de sangre",
    "cdf_btn_surface": "AND-gates superficie", "cdf_btn_molecule": "Moléculas/análogos",
    "cdf_btn_neo": "Neoantígenos", "cdf_btn_view_novel": "Ver candidatos nuevos",
    "cdf_btn_view_rejected": "Ver rechazados", "cdf_btn_experiments": "Abrir experimentos",
    "cdf_btn_help": "Ayuda",
    "cdf_help_es": ("FÁBRICA DE CANDIDATOS: produce TABLAS de candidatos, no reportes.\n\n"
                    "- Firmas de sangre: combinaciones (no solo ARR/18oxoF) con CV.\n"
                    "- AND-gates: combinaciones de marcadores (no HTR4 solo) con penalización off-target.\n"
                    "- Moléculas: análogos + de-novo (RDKit), SOLO preclínico, sin dosis ni consumo.\n"
                    "- Neoantígenos: péptidos nuevos vs los ya del proyecto.\n\n"
                    "Lo trivial/conocido va a 'rechazados'. Cada candidato trae next_experiment. "
                    "Ninguna salida es de uso clínico ni humano."),
    "cdf_help_en": ("CANDIDATE FACTORY: produces candidate TABLES, not reports.\n\n"
                    "- Blood signatures: combinations (not just ARR/18oxoF) with CV.\n"
                    "- AND-gates: marker combinations (not HTR4 alone) with off-target penalty.\n"
                    "- Molecules: analogs + de-novo (RDKit), preclinical ONLY, no dose/consumption.\n"
                    "- Neoantigens: peptides new vs those already in the project.\n\n"
                    "Trivial/known go to 'rejected'. Each candidate has a next_experiment. "
                    "No output is for clinical or human use."),
    # Sección Firma sanguínea -> neoantígeno (motor compute-only)
    "cdf_btn_blood_engine": "Firma sanguínea → neoantígeno (compute-only)",
    "cdf_btn_view_bridge": "Ver puente firma→neoantígeno",
    "cdf_bsn_title": "Firma sanguínea → neoantígeno (motor compute-only)",
    "cdf_bsn_compute_only": ("MODO COMPUTE-ONLY: cohorte SINTÉTICA determinista (seed=0). Todo sale de "
                             "código ejecutado (permutación de features → modelos → CV → bootstrap → "
                             "importancia por permutación → ablación). NO es resultado biológico."),
    "cdf_bsn_warning": ("Smoke sintético: las firmas y subtipos son *_like (probables); NUNCA mutación "
                        "exacta sin FFPE/ddPCR/secuenciación. Predicho ≠ presentado ≠ seguro."),
    "cdf_bsn_top": "Top firmas computadas (subtipo · gen · score)",
    "cdf_bsn_bridge": "Puente hacia neoantígenos (gen → péptidos candidatos → siguiente experimento)",
    "cdf_bsn_empty": "Sin motor de sangre todavía. Pulsa 'Firma sanguínea → neoantígeno (compute-only)'.",
    "cdf_btn_frontier_cycle": "Ejecutar ciclo frontier",
    "cdf_btn_view_frontier": "Ver tabla frontier",
    "cdf_btn_frontier_rejected": "Ver rechazos frontier",
    "cdf_btn_frontier_templates": "Abrir plantillas G",
    "cdf_btn_frontier_template_manifest": "Abrir manifest G",
    "cdf_btn_frontier_inputs": "Abrir carpeta inputs G",
    "cdf_btn_frontier_real_join": "Abrir join real ChEMBL",
    "cdf_btn_frontier_real_join_csv": "Abrir CSV join real",
    "cdf_frontier_title": "Frontera autónoma de hipótesis",
    "cdf_frontier_compute_only": "MODO COMPUTE-ONLY: ejecuta una campaña acotada por clic y conserva truth ladder.",
    "cdf_frontier_top": "Top hipótesis frontier",
    "cdf_frontier_empty": "Sin ciclo frontier todavía. Pulsa 'Ejecutar ciclo frontier'.",
    "cdf_frontier_dataset_title": "Estado de plantillas G",
    "cdf_frontier_template_count": "Plantillas",
    "cdf_frontier_template_manifest": "Manifest de plantillas",
    "cdf_frontier_missing_inputs": "Inputs reales faltantes",
    "cdf_frontier_input_dir": "Carpeta esperada",
    "cdf_frontier_dataset_note": ("Plantillas o faltantes no son evidencia biológica; solo guían qué "
                                  "archivos cargar para un ciclo posterior."),
    "cdf_frontier_real_title": "Join real ChEMBL CYP11B2/CYP11B1",
    "cdf_frontier_real_status": "Estado de dataset",
    "cdf_frontier_real_universe": "Universo real medido",
    "cdf_frontier_real_negative_control": "Control negativo F",
    "cdf_frontier_real_top": "Top reales por selectividad",
    "cdf_frontier_real_note": ("Potencia/selectividad real != seguridad. Esta vista separa DATASET_SUPPORTED_REAL_CHEMBL "
                               "de scaffolds F LEVEL_0 y no autoriza uso humano."),
    "cdf_frontier_real_missing": "Join real no encontrado: {path}",
    "cdf_frontier_path_missing": "Ruta no encontrada: {path}",
    # CONN-CURE Path panel (camino completo desde la GUI, sin comandos)
    "ccp_title": "🧬 Ruta CONN-CURE — camino completo",
    "ccp_subtitle": ("Ejecuta el camino real desde botones: datos → firma → forma → mutación → HLA → "
                     "secuencia → péptidos → NetMHCpan → BLAST → gates → reporte. Sin escribir comandos."),
    "ccp_disclaimer": ("Genera HIPÓTESIS de investigación. NO es de uso clínico ni humano; sin fármaco, "
                       "vector, dosis ni recomendación médica. Predicho ≠ presentado; presentado ≠ seguro."),
    "ccp_section_steps": "Pasos ejecutables",
    "ccp_status_title": "Estado del camino completo (NEEDS_*)",
    "ccp_status_empty": "Sin estado todavía. Pulsa 'Ejecutar dry-run completo' o 'Ver estado NEEDS_*'.",
    "ccp_console_title": "Consola",
    "ccp_tier": "Nivel:",
    "ccp_btn_run": "Ejecutar",
    "ccp_btn_help_step": "Ayuda",
    "ccp_btn_wizard": "🪄 Asistente",
    "ccp_btn_init": "Inicializar plantillas",
    "ccp_btn_loadcohort": "Cargar cohorte",
    "ccp_btn_dryrun": "Ejecutar dry-run completo",
    "ccp_btn_status": "Ver estado NEEDS_*",
    "ccp_btn_lang": "Idioma ES/EN",
    "ccp_btn_help": "Ayuda",
    "ccp_btn_open_exec": "Abrir reporte ejecutivo",
    "ccp_btn_open_reports": "Abrir carpeta de reportes",
    "ccp_btn_export": "Exportar resumen colaborador",
    "ccp_no_cohort": "Cohorte: ninguna (se usa cohorte sintética)",
    "ccp_cohort_loaded": "Cohorte: {name}",
    "ccp_running": "=== Ejecutando: {m} ===",
    "ccp_export_header": "Resumen CONN-CURE para colaborador (estado del camino, NEEDS_*).",
    "ccp_wizard_title": "🪄 Asistente CONN-CURE",
    "ccp_wizard_intro": ("Te guía paso a paso: idioma → modo → cohorte → ejecutar → reportes. "
                         "No necesitas escribir comandos."),
    "ccp_wizard_mode": "Elige modo:",
    "ccp_wizard_synth": "(si no cargas cohorte, se usa una sintética para demostración)",
    "ccp_lang_label": "Idioma:",
    "ccp_help_es": ("RUTA CONN-CURE: ejecuta el camino completo desde la GUI.\n\n"
                    "1) Inicializa plantillas. 2) Carga cohorte (o usa sintética). 3) Ejecuta dry-run.\n"
                    "Cada paso corre un módulo real y actualiza el estado NEEDS_*.\n\n"
                    "Significado de NEEDS_*: falta ese dato/herramienta (cohorte, HLA, FASTA, NetMHCpan, "
                    "BLAST, FFPE, MS, T-cell). No es un error del programa.\n\n"
                    "Niveles: sin lab=hipótesis; sangre molecular=research-only; FFPE=confirmación genética; "
                    "MS/T-cell=candidato experimental. Ninguna salida es de uso clínico ni humano."),
    "ccp_help_en": ("CONN-CURE PATH: run the whole path from the GUI.\n\n"
                    "1) Initialize templates. 2) Load a cohort (or use synthetic). 3) Run dry-run.\n"
                    "Each step runs a real module and refreshes the NEEDS_* status.\n\n"
                    "NEEDS_* meaning: that data/tool is missing (cohort, HLA, FASTA, NetMHCpan, BLAST, "
                    "FFPE, MS, T-cell). It is not a program error.\n\n"
                    "Tiers: no lab=hypothesis; blood-molecular=research-only; FFPE=gene-confirmed; "
                    "MS/T-cell=experimental candidate. No output is for clinical or human use."),
    # Tendencia (valores de datos)
    "trend_rising": "subiendo", "trend_falling": "bajando", "trend_stable": "estable",
    # Diálogos comunes
    "ui_info": "Información", "ui_error": "Error", "ui_warning": "Aviso",
    "ui_copy": "Copiar", "ui_close": "Cerrar", "ui_copy_path": "Copiar ruta",
    # Blueprint email dialog
    "mw_blueprint": "📧 Blueprint",
    "bp_title": "📧  Enviar Blueprint por Correo",
    "bp_steps": ("Pasos: 1) Abre el blueprint en Chrome → Ctrl+P → Guardar como PDF\n"
                 "2) Haz clic en 'Abrir correo' → adjunta el PDF → envía"),
    "bp_file": "📄 Blueprint:", "bp_recipients": "Destinatarios:",
    "bp_open_mail": "📧 Abrir correo", "bp_subject": "Asunto:",
    "bp_body": "Cuerpo del correo:", "bp_copy_body": "📋 Copiar cuerpo completo",
    # Timestamps panel
    "ts_total": "Total", "ts_unstamped": "Sin estampar", "ts_pending": "Pendientes",
    "ts_confirmed": "Confirmados", "ts_select_file": "Selecciona archivo a estampar",
    "ts_ots_missing": "ots_manager no encontrado",
    # Outreach panel
    "or_blueprint_dash": "📄 Blueprint: —", "or_ndas_dash": "📁 NDAs: —",
    "or_col_email": "Email",
    "or_blueprint_missing": "📄 Blueprint: No encontrado — ejecuta un ciclo",
    "or_add_recipient": "Agregar destinatario", "or_edit_recipient": "Editar destinatario",
    "or_sending": "Enviando…", "or_err_open": "Error al abrir",
    "kg_runner_unavail": "❌  Runner no disponible",
    # Varios (paneles chicos)
    "ui_results": "Resultados", "ui_select": "Selecciona", "ui_exported": "Exportado",
    "ui_err_copy": "Error copiando",
    "dash_starting": "Iniciando...", "dash_loading_cycles": "Cargando ciclos…",
    "dash_score_placeholder": "Score: 0.000  |  P(lab): —%  |  Ciclo: —",
    "ir_process_center": "Centro de Procesos", "ir_run_cf": "Ejecutar cartera v29.3",
    "ir_candidates_v": "Candidatos v29.3",
    "ew_submenu": "SUBMENÚ",
    "br_brief_visual": "📄 Brief visual",
    "br_generate": "📄 Generar brief no confidencial visual",
    # main_window — títulos de diálogos de acción
    "mw_msg_safety_gate": "Gate de seguridad", "mw_msg_green_audit": "Auditoria GREEN+",
    "mw_msg_master_crit": "Asistente Maestro — CRITICAS",
    "mw_msg_master_all": "Asistente Maestro — TODAS las pendientes",
    "mw_msg_blast": "BLAST proteoma humano", "mw_msg_kaggle_upload": "Subir MD a Kaggle",
    "mw_msg_adv_abc": "Validacion avanzada A+B+C", "mw_msg_resolve_amber": "Resolver AMBER",
}

EN: dict = {
    # Header
    "app_subtitle":   "Conn's Syndrome — Multi-Agent AI Research",
    # Main buttons
    "btn_start":      "▶  START CONTINUOUS",
    "btn_one":        "▷  1 cycle + pause",
    "btn_next_gate":  "SAFE NEXT STEP",
    "btn_green_plus": "GREEN+ AUDIT",
    "btn_historico": "📈  HISTORICAL ANALYSIS",
    "btn_expander":  "🔬  EXPAND CANDIDATES",
    "btn_mhc":       "✅  VALIDATE MHC",
    "btn_cyp11b1":   "🚨  CHECK CYP11B1",
    "btn_steroido":  "🧪  ADRENAL SAFETY",
    "btn_netmhcpan": "🌐  NetMHCpan (IEDB)",
    "btn_categorize":"🎯  TIER 1 vs 2",
    "lbl_free_tools": "🔧 Analysis ($0):",
    "btn_resolve_amber": "RESOLVE AMBER",
    # Menubar
    "menu_file":        "📁 File",
    "menu_navigation":  "🧭 Navigation",
    "menu_settings":    "⚙️  Settings…",
    "menu_quit":        "🚪  Quit",
    "mi_file_anexo":    "📋  Generate document / dossier…",
    "dlg_doc_title":    "📋 Generate document / dossier",
    "dlg_doc_intro":    "Select which document to generate:",
    "dlg_doc_btn_open": "📂 Open IP_REGISTROS folder",
    "dlg_doc_btn_run":  "▶ Generate",
    "dlg_doc_btn_cancel": "Cancel",
    "dlg_doc_empty":    "(no generators found in tools/_generate_*.py)",
    "menu_cycle":       "🔬 Execution",
    "menu_analysis":    "📊 Analysis ($0)",
    "menu_validation":  "🧬 Immunological validation",
    "menu_safety":      "🛡️ Safety",
    "menu_view":        "👁️ View",
    "menu_refresh_dashboard": "🔄  Refresh dashboard (re-read JSON)",
    "menu_toggle_theme":"🌓  Toggle theme (Dark/Light)",
    "menu_toggle_lang": "🌐  Toggle language (ES/EN)",
    "menu_help":        "ℹ️ Help",
    "menu_about":       "ℹ️  About CONN-CURE…",
    "dx_tab_tour":      "🎬  Step tour",
    "dx_tab_flow":      "🧩  Process flow",
    "dx_tab_buttons":   "🎛️  Buttons",
    "dx_tab_innov":     "🌟  Innovation",
    "dx_tab_prompt":    "🎨  Image prompt",
    "dx_tab_visual":    "🖼️  Visual diagram",
    # Menu items — Execution
    "mi_run_continuous":"▶  START continuous",
    "mi_run_one":       "▷  1 cycle + pause",
    "mi_run_safe":      "🛡  SAFE NEXT STEP (close AMBER)",
    "mi_run_green_plus":"🟢  GREEN+ AUDIT (hard validation)",
    "mi_run_stop":      "⏹  STOP process",
    "mi_run_new":       "↺  New cycle (from scratch)",
    # Menu items — Analysis ($0)
    "mi_an_historical": "📈  Historical cycle analysis",
    "mi_an_expander":   "🔬  Expand candidates (Epitope Expander)",
    "mi_an_categorize": "🎯  Categorize Tier 1 (driver) vs Tier 2 (TAA)",
    "mi_an_integrate":  "🎼  Integrate evidence into Score (NetMHCpan + AF3)",
    # Menu items — Immunological validation
    "mi_vl_mhcflurry":  "✅  MHCflurry-2 (local MHC-I binding)",
    "mi_vl_netmhcpan":  "🌐  NetMHCpan 4.1 (IEDB) — cross-validation",
    "mi_vl_extra_abc":  "🧪  Advanced validation A+B+C "
                        "(stability + processing + HLA coverage)",
    "mi_vl_immuno":     "🔥  CTL Immunogenicity (Calis 2013 local)",
    "mi_vl_prime":      "⭐  PRIME 2.1 — neoantigen-specific (Gfeller, WSL)",
    "mi_vl_md":         "🧬  MD pMHC stability (analytical Layer 3)",
    "mi_vl_md_kaggle":  "🚀  MD 100ns Kaggle GPU (generate notebooks)",
    "mi_vl_md_upload":  "⬆️  Upload MD notebooks to Kaggle (auto-run GPU)",
    "mi_vl_md_status":  "🔍  MD Kaggle runs status (running/complete) + auto-download",
    "mi_vl_md_asistente": "🪄  MANUAL upload assistant for Kaggle (web, no token)",
    "mi_vl_h2pan":      "🐭  NetH2pan — mouse experiment viability (H-2 cross-binding)",
    "mi_vl_iedb":       "🔎  IEDB lookup — is there experimental evidence?",
    "mi_vl_nettcr":     "🎯  NetTCR-2.2 — TCR recognition prediction (WSL local)",
    "mi_vl_blast":      "🚨  BLAST human proteome (safety filter #1 before wet-lab)",
    "mi_vl_segbio":     "🛡️  Safety assistant: VaxiJen+AllerCatPro+ToxinPred+AlphaFold",
    "mi_vl_popcov":     "🌍  IEDB Population Coverage official (real HLA coverage)",
    "mi_vl_hdr_evidence":"📚  Existing experimental evidence",
    "mi_vl_hdr_mouse":   "🧪  Experimental models",
    "mi_vl_hdr_safety":  "🛡️  Advanced biological safety",
    "mi_vl_hdr_coverage":"🌍  HLA population coverage",
    "mi_vl_hdr_maestro":  "🧙  Master Assistant (orchestrator)",
    "mi_vl_maestro_dash": "📊  Status dashboard (what's done, what's missing)",
    "mi_vl_maestro_crit": "🔴  Run CRITICAL pending (auto-detect)",
    "mi_vl_maestro_pend": "▶️  Run ALL pending tools in chain",
    "mi_vl_hdr_binding": "🧬  Binding & Stability",
    "mi_vl_hdr_immuno":  "🔥  Immunogenicity",
    "mi_vl_hdr_struct":  "🧊  Structure / Dynamics",
    "mi_vl_hdr_pipeline":"🔗  Integrated pipeline",
    # Menu items — Safety
    "mi_sf_cyp11b1":    "🚨  CYP11B1 (cortisol/Addison cross-reactivity)",
    "mi_sf_steroido":   "🧪  Adrenal Safety (steroidogenesis chain)",
    "mi_sf_amber":      "🛠  Resolve AMBER (re-validate SIRGLLFY)",
    "btn_stop":       "⏹  STOP",
    "btn_new":        "↺  New cycle (from scratch)",
    # Mode / Status
    "lbl_mode":       "Mode:",
    "lbl_status":     "Status:",
    "mode_cont":      "Continuous",
    "mode_one":       "1 cycle + pause",
    "st_stopped":     "Stopped",
    "st_running":     "Running",
    "st_error":       "Error",
    # Tabs
    "tab_dashboard":  "📊  Dashboard",
    "tab_console":    "📟  Console",
    "tab_config":     "⚙️  Settings",
    "tab_outreach":   "📧  Emails / Outreach",
    "tab_kaggle":     "🧬  GPU Kaggle",
    "tab_v3d":        "🧬  3D Validation",
    "tab_stages":     "🧭  Home",
    "tab_discovery_map": "APA Map v2",
    "tab_etapa0":     "⚙️  Stage 0 · Setup",
    "tab_etapa1":     "🔬  Stage 1 · Discovery",
    "tab_etapa2":     "📊  Stage 2 · Analysis",
    "tab_etapa3":     "📧  Stage 3 · Outreach",
    "tab_etapa4":     "🔏  Stage 4 · IP traceability",
    "tab_help":       "ℹ️  Help",
    # Legacy
    "tab_atlas":      "🗺️  Molecular Atlas",
    "tab_notario":    "🔏  Notary",
    "tab_risk":       "📊  Risk Calibration",
    "tab_experts":    "🧠  Experts",
    # Stages dashboard
    "stages_title":       "🧭 CONN-CURE — Project Flow",
    "stages_btn_refresh": "Refresh status",
    "stages_footer":      "Rule: complete stages in order. Only talk about a reviewable hypothesis AFTER reviewing Stage 2 + Stage 3 with real data.",
    "stages_next_actions_prefix": "⚠️  Recommended next actions:",
    "stages_all_running":         "✓  All stages are running. Keep cycling: outreach + risk + IP defense.",
    "stages_next_action_label":   "→ Next action:",
    "stages_tabs_label":          "Tabs:",
    # EtapaWrapper
    "etapa_prefix":           "STAGE",
    "etapa_info_btn_hide":    "▼ Info",
    "etapa_info_btn_show":    "▶ Info",
    "etapa_info_what_does":   "💡  What's done here?",
    "etapa_info_what_affects":"⚠️  What does it affect?",
    "etapa_info_safe_title":  "🟢  SAFE — does not affect results",
    "etapa_info_critical_title":"🔴  CRITICAL — modifies results / IP",
    # BreadcrumbBar
    "breadcrumb_youre_in":    "You are in:",
    # StatusStrip
    "status_score_pending":   "🎯 Score —",
    "status_score":           "🎯 Score",
    "status_maturity":        "🧪 Maturity (in silico):",
    "status_labready":        "Safe candidates: 0",
    "status_presentable":     "Presentable hypotheses: yes",
    "status_next_evidence":   "Next: MS / IHC / 2nd dataset / Dim 5",
    "status_evidence":        "Experimental evidence: pending",
    "status_cycle_pending":   "Cycle —",
    "status_cycle":           "Cycle",
    "status_trend":           "Trend",
    "status_last_run_pending":"📅 Last run: —",
    "status_last_run":        "📅 Last run:",
    "status_ago_minutes":     "{n} min ago",
    "status_ago_hours":       "{n} h ago",
    "status_ago_days":        "{n} days ago",
    "status_phase":           "🛈 State:",
    # Discovery Map v2
    "map_title":              "CONN-CURE v2 - APA Discovery Map",
    "map_subtitle":           "Computational signal only - not biological validation.",
    "map_signal_note":        "Computational signal only - not biological validation.",
    "map_btn_reload":         "Reload JSON",
    "map_btn_refresh":        "Refresh Discovery Map",
    "map_readiness":          "Laboratory Readiness Index",
    "map_best_route":         "Best current route",
    "map_universal":          "Most universal route",
    "map_localization":       "Best localization route",
    "map_blocker":            "Critical blocker",
    "map_central_title":      "Abnormal aldosterone-producing APA tissue",
    "map_central_subtitle":   "CYP11B2-positive / aldosterone-producing / mutation-diverse adrenal lesion",
    "map_detail_title":       "Route detail",
    "map_no_route":           "Select a route in the map.",
    "map_status":             "Status",
    "map_priority":           "Priority",
    "map_maturity":           "Maturity",
    "map_score":              "Score",
    "map_candidates":         "Candidates",
    "map_generated":          "Generated",
    "map_primary":            "Primary",
    "map_excluded":           "Excluded",
    "map_evidence":           "Evidence",
    "map_best_candidate":     "Best candidate",
    "map_main_blocker":       "Main blocker",
    "map_next_action":        "Next action",
    "map_validation":         "Validation requirement",
    "map_badges":             "Badges",
    "map_changes_title":      "What Changed Since Last Run",
    "map_no_changes":         "No structural changes since the last snapshot.",
    "map_load_error":         "Could not read dynamic_status.json",
    "map_refreshed":          "Map refreshed from status_builder.",
    "map_error_title":        "Discovery Map",
    "map_refresh_error":      "Could not refresh Discovery Map",
    "map_green_note":         "GREEN means no critical computational red flags for expert review, not biological validation.",
    # Sub-tab labels
    "subtab_config":          "⚙️  Settings",
    "subtab_discovery_explainer": "📖  How it works",
    "subtab_dashboard":       "📊  Dashboard",
    "subtab_console":         "📟  Console",
    "subtab_kaggle":          "🧬  GPU Kaggle",
    "subtab_atlas":           "🗺️  Molecular Atlas",
    "subtab_v3d":             "🧬  3D Validation (AlphaFold)",
    "subtab_risk":            "📊  Risk Calibration",
    "subtab_experts":         "🧠  Experts (Tracker · Models · Roadmap)",
    "subtab_outreach":        "📧  Emails / Outreach",
    "subtab_notario":         "🔏  Blockchain Notary",
    # STAGE 0 — Setup
    "etapa0_title":           "Setup",
    "etapa0_subtitle":        "Core pipeline configuration",
    "etapa0_what_does":       "Adjust multi-agent pipeline parameters: endpoints, search windows, seeds, execution mode. You don't run anything here yet.",
    "etapa0_what_affects":    "Changes here affect ALL future pipeline runs. If you change a parameter, results may diverge from previous runs.",
    "etapa0_safe_1":          "View current values",
    "etapa0_safe_2":          "Change language / theme",
    "etapa0_safe_3":          "Adjust output paths (non-destructive)",
    "etapa0_critical_1":      "Modify pipeline parameters (affects future runs)",
    "etapa0_critical_2":      "Change endpoints / API keys",
    "etapa0_critical_3":      "Reset config to default",
    # STAGE 1 — Computational Discovery
    "etapa1_title":           "Computational Discovery",
    "etapa1_subtitle":        "Multi-agent pipeline: mutations → peptides → filtering",
    "etapa1_what_does":       "Here the real CONN-CURE pipeline runs: generates peptides from APA mutations, passes them through 14 tools (MHCflurry, NetMHCpan, BLAST, CYP11B1, Categorizer, etc.) and produces the final cocktail.",
    "etapa1_what_affects":    "Each pipeline run GENERATES and MODIFIES files in results/. Previous results are NOT deleted (all timestamped), but the latest run is what Atlas and Risk display.",
    "etapa1_safe_1":          "View Dashboard (run status)",
    "etapa1_safe_2":          "Read Console (log)",
    "etapa1_safe_3":          "Review results from previous runs",
    "etapa1_critical_1":      "START CONTINUOUS / 1 cycle + pause (runs the real pipeline)",
    "etapa1_critical_2":      "New cycle (from scratch) — IRREVERSIBLE",
    "etapa1_critical_3":      "GPU Kaggle: launch cloud run (consumes resources)",
    # STAGE 2 — Analysis & Prioritization
    "etapa2_title":           "Analysis & Prioritization",
    "etapa2_subtitle":        "Atlas + Structural pMHC + Wet-lab Feasibility",
    "etapa2_what_does":       "Visualize and analyze the latest cocktail's candidates. Risk Calibration scores Presentation (Route A) and Immunogenicity (Route B) separately, on 0-50 scale each.",
    "etapa2_what_affects":    "Here you do NOT modify the pipeline nor the candidates. You only read, compare and rank. The generated CSV/MD files (composite_wetlab_*) ARE written to disk for audit — all timestamped.",
    "etapa2_safe_1":          "View Molecular Atlas (candidates)",
    "etapa2_safe_2":          "Inspect structural pMHC reports",
    "etapa2_safe_3":          "Refresh Risk Calibration table",
    "etapa2_safe_4":          "Run the 4 dimensions (Dim 1-4) — scores only",
    "etapa2_safe_5":          "Composite — recompute combined ranking",
    "etapa2_critical_1":      "(no destructive action at this stage)",
    # STAGE 3 — Scientific Outreach
    "etapa3_title":           "Scientific Outreach",
    "etapa3_subtitle":        "Expert tracker + email sending",
    "etapa3_what_does":       "Manage conversation with external experts (Purcell, Gomez-Sanchez, Walz, etc.). Tracker records replies and derived actions. Outreach prepares and sends emails.",
    "etapa3_what_affects":    "Editing the Tracker affects local JSON files. Sending emails from Outreach IS AN EXTERNAL ACTION: the email goes to a real PI. Watch out for recipients, subject and attachments.",
    "etapa3_safe_1":          "View Tracker (list of contacted experts)",
    "etapa3_safe_2":          "Read Biological Models Matrix",
    "etapa3_safe_3":          "Read Experimental Roadmap",
    "etapa3_safe_4":          "Edit notes / derived actions in the Tracker",
    "etapa3_safe_5":          "Preview emails before sending",
    "etapa3_critical_1":      "SEND EMAIL (goes to a real PI, IRREVERSIBLE)",
    "etapa3_critical_2":      "Change an expert's status to 'responded_negative'",
    "etapa3_critical_3":      "Delete entries from the Tracker",
    # STAGE 4 — IP Traceability
    "etapa4_title":           "IP Traceability",
    "etapa4_subtitle":        "OpenTimestamps blockchain + notarization",
    "etapa4_what_does":       "Stamp critical project files on Bitcoin blockchain to fix discovery date. Works in 2 steps: stamp (fast) + upgrade (24h).",
    "etapa4_what_affects":    "Creates .ots files next to each watched file. The .ots are your cryptographic date proof — NEVER delete them. Blockchain state is public and immutable.",
    "etapa4_safe_1":          "Refresh status (read-only query)",
    "etapa4_safe_2":          "View list of watched files",
    "etapa4_safe_3":          "Stamp new files (creates .ots, doesn't touch original)",
    "etapa4_safe_4":          "Upgrade to blockchain (downloads proof, doesn't touch original)",
    "etapa4_safe_5":          "Verify a specific .ots",
    "etapa4_critical_1":      "Delete .ots files (YOU LOSE timestamp proof)",
    # Risk Calibration (Wet-lab feasibility)
    "risk_title":      "Wet-lab Feasibility Risk Calibration",
    "risk_subtitle":   "Informed pre-experimental probability (NOT certainty). Goal: fail less stupidly.",
    "risk_btn_refresh":"Refresh table",
    "risk_log_label":  "Live output",
    # Experts (Feedback Tracker + Models + Roadmap)
    "expert_tracker_title":    "Expert Feedback Tracker",
    "expert_tracker_subtitle": "Registry of contacted experts, responses, and derived actions.",
    "tracker_btn_add":         "+ Add expert",
    "tracker_btn_edit":        "Edit selected",
    "tracker_btn_refresh":     "Refresh",
    "tracker_btn_export":      "Export CSV",
    "tracker_detail_title":    "Selected expert detail",
    "models_title":            "Biological Models Matrix",
    "models_subtitle":         "Experimental models: what they're for, risk, validation route.",
    "roadmap_title":           "Experimental Roadmap",
    "roadmap_subtitle":        "Sequential flow: computational → presentation (A) → immunogenicity (B) → external review.",
    "experts_subtab_tracker":  "📋  Feedback Tracker",
    "experts_subtab_models":   "🧪  Biological Models",
    "experts_subtab_roadmap":  "🗺️  Experimental Roadmap",
    # Blockchain Notary (OpenTimestamps)
    "notario_title":       "Blockchain Notary — OpenTimestamps",
    "notario_subtitle":    "Cryptographic date proof for the project's critical files",
    "notario_btn_stamp":   "Stamp ALL new files",
    "notario_btn_upgrade": "Upgrade to blockchain (pending)",
    "notario_btn_all":     "Stamp + Upgrade",
    "notario_btn_refresh": "Refresh status",
    "notario_btn_pick":    "Stamp specific file…",
    "notario_log_label":   "Live output",
    "notario_col_file":    "File (relative to IP_REGISTROS)",
    "notario_col_status":  "Status",
    # Molecular APA Atlas
    "atlas_title":            "Molecular APA Atlas — prioritized candidates",
    "atlas_subtitle":         ("Internal view: displays peptide sequences for local technical inspection. "
                               "It groups and cross-checks computational evidence by driver gene. "
                               "It reflects the principle that Conn's syndrome / "
                               "APA is not one single disease but several molecular "
                               "subtypes. Not intended for public "
                               "distribution."),
    "atlas_refresh":          "Refresh",
    "atlas_menu_actions":     "Actions",
    "atlas_menu_reports":     "Reports",
    "atlas_menu_advanced":    "Advanced",
    "atlas_open_report":      "Open HTML report",
    "atlas_export_cocktail":  "Export cocktail",
    "atlas_optimize_latam":   "Optimize LATAM",
    "atlas_validate_latam_top": "Validate LATAM Top 5",
    "atlas_prelab_package":   "Generate pre-lab package",
    "atlas_prelab_gate":      "Validate pre-lab pending Top 10",
    "atlas_survival_optimizer": "Optimize wet-lab survival",
    "atlas_close_prelab_lot": "Close pre-lab lot",
    "atlas_col_peptide":      "Peptide",
    "atlas_col_gene":         "Driver gene",
    "atlas_col_mutation":     "Mutation",
    "atlas_col_subtype":      "Molecular subtype",
    "atlas_col_npeptides":    "Peptides",
    "atlas_col_hla":          "Representative HLA",
    "atlas_col_mhcflurry":    "MHCflurry",
    "atlas_col_netmhc":       "NetMHCpan",
    "atlas_col_abc":          "A+B+C score",
    "atlas_col_coverage":     "Coverage",
    "atlas_col_safety":       "Safety status",
    "atlas_col_risk":         "Off-target risk",
    "atlas_col_tier":         "Tier",
    "atlas_col_priority":     "Experimental priority",
    "atlas_legend":           ("Internal computational view. A+B+C integrates stability, processing and coverage; "
                               "safety cross-checks BLAST, CYP11B1 and the steroidogenic panel. "
                               "EXCLUDED subtypes are not prioritized for immunology."),
    "atlas_no_data":          "No data loaded yet",
    "atlas_footer_empty":     "Run NetMHCpan + BLAST first",
    "atlas_footer_prefix":    "Updated",
    "atlas_summary_empty":    "No candidates loaded yet.",
    "atlas_summary_rows":     "{n} candidates loaded. Run A+B+C to see cocktail coverage.",
    "atlas_summary_prelab":    "Pre-lab shortlist: {n} READY | top: {top} | next: validate another Top 10 or close lot.",
    "atlas_summary_cocktail": ("Computational cocktail: {n} peptides | estimated LATAM coverage {cov}% | "
                               "alleles: {alleles} | verdict: {verdict}"),
    "atlas_report_missing_title": "Report not found",
    "atlas_report_missing_msg":   "No HTML reports found in results/reportes/ yet.",
    "atlas_export_none_title":    "Nothing to export",
    "atlas_export_none_msg":      "No candidates are currently marked by A+B+C as the active cocktail.",
    "atlas_export_done_title":    "Cocktail exported",
    "atlas_export_done_msg":      "Generated in results/reportes/:\n{csv}\n{html}",
    "atlas_run_expansion":    "Run Expansion",
    "atlas_run_all":          "Re-run ALL on EXPANDED set",
    "atlas_runall_confirm_title": "Re-run full pipeline with EXPANDED set",
    "atlas_runall_confirm_msg":   ("Run Master Assistant --run-all with "
                                   "EXPANDED set (22 mutations)?\n\n"
                                   "• Activates CONN_CURE_EXPANDED_SET=1\n"
                                   "• Epitope Expander uses the 22 documented\n"
                                   "  mutations (KCNJ5×7, CACNA1D×6,\n"
                                   "  ATP1A1×4, ATP2B3×2, CTNNB1×3)\n"
                                   "• All 14 tools re-run on the new\n"
                                   "  candidate set\n\n"
                                   "⏱️  Estimated time: 30-50 minutes\n"
                                   "(BLAST EBI is the bottleneck).\n\n"
                                   "• Opens a new console window.\n"
                                   "• DO NOT close that window until done.\n"
                                   "• Existing JSONs are NOT overwritten.\n"
                                   "• Each tool generates a new JSON.\n\n"
                                   "Continue?"),
    "atlas_runall_running_title": "Full pipeline running",
    "atlas_runall_running_msg":   ("Master Assistant is running in a new "
                                   "console window (--run-all).\n\n"
                                   "You can minimize this GUI while it "
                                   "works. Progress shown step-by-step in "
                                   "the new console.\n\n"
                                   "When it finishes (30-50 min), return to "
                                   "this tab and press '↻ Refresh' to see "
                                   "updated subtypes."),
    "atlas_confirm_title":    "Confirm expansion run",
    "atlas_confirm_msg":      ("Run epitope_expander with the EXPANDED set "
                               "of 22 documented driver mutations?\n\n"
                               "• Process opens a new console window.\n"
                               "• Takes several minutes.\n"
                               "• Existing JSONs are NOT overwritten.\n"
                               "• Generates a new timestamped JSON in "
                               "results/sesiones/.\n\n"
                               "After it finishes, run the Master Assistant "
                               "to process the new candidates through "
                               "NetMHCpan + BLAST + downstream layers.\n\n"
                               "Continue?"),
    "atlas_running_title":    "Expansion started",
    "atlas_running_msg":      ("Expansion is running in a new console "
                               "window.\n\nDO NOT close that window until "
                               "it finishes.\n\nWhen done, return here and "
                               "press '↻ Refresh' to see the new subtypes."),
    "atlas_error_title":      "Expansion error",
    "atlas_err_wrapper_missing": "Wrapper not found:\n{p}",
    "atlas_err_json_missing":    "Input JSON not found:\n{p}",
    "atlas_err_launch_expansion": "Failed to launch expansion:\n{err}",
    "atlas_err_launch_pipeline":  "Failed to launch full pipeline:\n{err}",
    "atlas_err_latam_missing":    "LATAM optimizer not found:\n{p}",
    "atlas_err_launch_latam":     "Failed to launch LATAM optimization:\n{err}",
    "atlas_latam_running_title":  "LATAM optimization started",
    "atlas_latam_running_msg":    ("Generating a local South America/LATAM coverage report.\n\n"
                                   "No paid API or credits are used.\n"
                                   "When it finishes, an HTML report opens with the "
                                   "candidates worth validating to improve coverage."),
    "atlas_err_latam_top_missing": "LATAM Top validator not found:\n{p}",
    "atlas_err_launch_latam_top":  "Failed to launch LATAM Top validation:\n{err}",
    "atlas_latam_top_confirm_title": "Validate LATAM Top 5 candidates",
    "atlas_latam_top_confirm_msg": ("This validates the 5 best candidates from the LATAM report.\n\n"
                                    "It includes EBI human BLAST, adrenal safety and A+B+C.\n"
                                    "It may take 10-25 minutes depending on EBI.\n\n"
                                    "It does not modify the cocktail or main dossier; it generates an HTML annex.\n\n"
                                    "Continue?"),
    "atlas_latam_top_running_title": "LATAM Top 5 validation started",
    "atlas_latam_top_running_msg": ("Validation is running in Console.\n\n"
                                    "Let it work. When finished, it opens an HTML report "
                                    "with BLAST + safety + A+B+C summary."),
    "atlas_err_prelab_missing": "Pre-lab generator not found:\n{p}",
    "atlas_err_launch_prelab":  "Failed to launch pre-lab package:\n{err}",
    "atlas_prelab_confirm_title": "Generate pre-lab package",
    "atlas_prelab_confirm_msg": ("Generate Top 20 experimental, Top 50 reserve, "
                                 "Top 100 archive, rescue families and a separated "
                                 "synthetic branch?\n\n"
                                 "This does not modify the main dossier or cocktail. "
                                 "It only creates timestamped JSON/CSV/HTML outputs."),
    "atlas_prelab_running_title": "Pre-lab package started",
    "atlas_prelab_running_msg": ("The pre-lab package is being generated in Console.\n\n"
                                 "When finished it opens an HTML report with Top 20, "
                                 "reserve, rescue and excluded candidates."),
    "atlas_err_prelab_gate_missing": "Pre-lab validator not found:\n{p}",
    "atlas_err_launch_prelab_gate":  "Failed to launch pre-lab validator:\n{err}",
    "atlas_prelab_gate_confirm_title": "Validate pre-lab pending Top 10",
    "atlas_prelab_gate_confirm_msg": ("This takes the first 10 candidates with Send lab=NO "
                                      "and gate NEEDS_BLAST_STEROID_ABC.\n\n"
                                      "It runs EBI human BLAST + steroidogenic panel + A+B+C.\n"
                                      "It may take 20-60 minutes depending on EBI.\n\n"
                                      "It does not modify the dossier. It generates an annex; "
                                      "then regenerate the pre-lab package to promote new YES rows.\n\n"
                                      "Continue?"),
    "atlas_prelab_gate_running_title": "Pre-lab validation started",
    "atlas_prelab_gate_running_msg": ("Pre-lab pending validation is running in Console.\n\n"
                                      "When finished it opens an HTML report. Then regenerate "
                                      "the pre-lab package to update YES/NO."),
    "atlas_err_survival_missing": "Wet-lab optimizer not found:\n{p}",
    "atlas_err_launch_survival":  "Failed to launch wet-lab optimizer:\n{err}",
    "atlas_survival_running_title": "Wet-lab optimizer started",
    "atlas_survival_running_msg": ("Calculating estimated panel survival and action queue.\n\n"
                                   "No network or paid APIs are used. It opens an HTML report when finished."),
    "atlas_err_close_lot_missing": "Pre-lab lot closer not found:\n{p}",
    "atlas_err_launch_close_lot":  "Failed to close pre-lab lot:\n{err}",
    "atlas_close_lot_confirm_title": "Close pre-lab lot",
    "atlas_close_lot_confirm_msg": ("Automates the steps after a completed pre-lab validation:\n\n"
                                    "1. Regenerate the pre-lab package.\n"
                                    "2. Recalculate wet-lab survival.\n"
                                    "3. Generate a report with the next action.\n\n"
                                    "It does not launch BLAST or validate new pending candidates.\n\n"
                                    "Continue?"),
    "atlas_close_lot_running_title": "Lot closure started",
    "atlas_close_lot_running_msg": ("Closing pre-lab lot in Console.\n\n"
                                    "When finished it opens an HTML with the decision: missing 3D, "
                                    "validate another Top 10 or consolidated shortlist."),
    # Dashboard — sections
    "sec_score":      "🎯  RESEARCH CONFIDENCE SCORE",
    "sec_cycle":      "📊  CYCLE STATUS",
    "sec_dims":       "🔬  DIMENSION BREAKDOWN",
    "sec_race":       "🏁  STRATEGY RACE — GOAL: 85%",
    "sec_findings":   "💡  LATEST FINDINGS",
    # Metrics
    "m_ciclo":        "🔄 Cycle",
    "m_gasto":        "💰 Cost USD",
    "m_prob":         "📈 Probability",
    "m_hallazgos":    "🔍 Findings",
    "m_uptime":       "⏱ Uptime",
    # Console
    "con_title":      "📟 LIVE CONSOLE",
    "con_filter":     "Filter:",
    "con_autoscroll": "Auto-scroll",
    "con_clear":      "🗑 Clear",
    "con_waiting":    "Waiting for start...",
    # Status bar
    "sb_tray":        "🔽  Minimize to tray",
    "sb_min":         "🔽  Minimize",
    # Dialogs
    "dlg_already":    "The process is already running.",
    "dlg_stop_q":     "Stop the process?\nCheckpoint is saved automatically.",
    "dlg_new_q":      "The process is running. Stop it and start a new cycle?",
    "dlg_quit_msg":   "The process is running.\n\n"
                      "YES = Quit and stop the process\n"
                      "NO = Minimize to tray (keeps running)\n"
                      "CANCEL = Go back",
    "dlg_stop":       "Stop",
    "dlg_new_cycle":  "New cycle",
    "dlg_quit":       "Quit",
    # Toggles
    "btn_lang":       "ES",
    "btn_theme_dark": "🌙 Dark",
    "btn_theme_light":"☀️ Light",
    # Info
    "info_hotreload": (
        "ℹ️  No need to close the UI when stopping.\n"
        "   Click START or 1 CYCLE + PAUSE to resume with the latest code."
    ),
    # Status bar
    "sb_ciclo":   "Cycle",
    "sb_score":   "Score",
    "sb_gasto":   "Cost",
    "sb_uptime":  "Uptime",
    # Console
    "con_cleared":    "Console cleared.",
    "con_lines":      "Lines",
    "con_buffer":     "Buffer",
    # Config panel — sections
    "cfg_apis":       "🔑  API KEYS",
    "cfg_model":      "🤖  AI MODEL",
    "cfg_budget":     "💰  BUDGET (USD)",
    "cfg_email_sec":  "📧  EMAIL & RECIPIENTS",
    "cfg_exec":       "⚙️  EXECUTION",
    "cfg_security":   "🔒  SECURITY & OUTREACH",
    "cfg_save":       "💾  SAVE CONFIGURATION",
    "cfg_reset_btn":  "🔄  Reset cost counter",
    "cfg_add":        "➕ Add",
    "cfg_remove":     "🗑 Remove",
    "cfg_recipients": "Report recipients",
    "cfg_outreach_cb":"Manual Outreach (recommended — emails to universities require human action)",
    "cfg_saved_title":"Saved",
    "cfg_saved_ok":   "Configuration saved.\nChanges apply on next cycle.",
    "cfg_err_title":  "Save error",
    "cfg_reset_title":"Reset cost",
    "cfg_reset_q":    "Delete the accumulated cost counter?\nUse only when you have reloaded credits in Anthropic.",
    "cfg_reset_ok":   "Done",
    "cfg_reset_done": "Cost counter reset.",
    "cfg_note":       "⚠ API keys are saved in .env (never in code).\nParameter changes apply on next cycle.",
    "cfg_wf_section":  "🧪  DISCOVERY WORKFLOW (agents)",
    "cfg_wf_topn":     "Genome-wide funnel size (top-N)",
    "cfg_wf_mincorr":  "Minimum co-expression |r| to enter the pool",
    "cfg_wf_fdr":      "FDR q-value (significance)",
    "cfg_wf_flat":     "'Flat' signal threshold |log2FC| (cross-dataset)",
    "cfg_wf_coexpr":   "Axis-score threshold for co-expression line",
    "cfg_wf_save":     "💾  Save workflow",
    "cfg_wf_reset":    "🔄  Restore defaults",
    "cfg_wf_saved":    "Workflow parameters saved.\nThey apply next time you run the agents.",
    "cfg_wf_reset_q":  "Restore the workflow parameters to their default values?",
    "cfg_wf_reset_done":"Workflow parameters restored to default.",
    "cfg_wf_tip_topn": "How many genome-wide candidates flow into convergence/shortlist. Higher = more candidates to review (does not relax gates). Default 120.",
    "cfg_wf_tip_mincorr":"Minimum correlation with the CYP11B2 axis to consider a gene. Default 0.5.",
    "cfg_wf_tip_fdr":  "Benjamini-Hochberg q-value to flag 'significant'. Default 0.10.",
    "cfg_wf_tip_flat": "Below this |log2FC| the signal is considered flat (not counted as confirmed/discordant). Default 0.15.",
    "cfg_wf_tip_coexpr":"Axis-linkage score ≥ this counts as a co-expression line in convergence. Default 45.",
    # Dashboard — API semaphore
    "dash_api_status":    "🚦  API Status",
    "dash_verified":      "Verified:",
    "dash_not_verified":  "Not verified",
    # Outreach panel — static
    "out_attachments":    "  📎 Attachments  ",
    "out_recipients_lbl": "  📬 Recipients  ",
    "out_preview_lbl":    "  👁 Email Preview  ",
    "out_preview_hint":   "Select a recipient to preview the email →",
    "out_view_es":        "🌐 View in Spanish",
    "out_view_en":        "🌐 View in English (EN)",
    "out_col_name":       "Name / Institution",
    "out_col_lang":       "Language",
    "out_col_status":     "Status",
    "out_add":            "➕ Add recipient",
    "out_edit":           "✏️ Edit selected",
    "out_delete":         "🗑 Delete",
    "out_sel_all":        "☑ Select all",
    "out_desel_all":      "☐ Deselect all",
    "out_sent":           "✅ Sent",
    "out_pending":        "⏳ Pending",
    "out_send_btn":       "📧  SEND SELECTED",
    "out_test_btn":       "🧪  Send test to MY email",
    "out_no_sel":         "No selection",
    "out_no_sel_msg":     "Select at least one recipient (click ✓).",
    "out_del_confirm":    "Delete",
    "out_del_q":          "Delete {name}?",
    "out_attach_auto":    "✅  Attachments sent automatically via SMTP.  📄 Blueprint = HTML (opens in browser)  📁 NDAs = TXT",
    # Outreach — SMTP send dialog
    "out_dlg_test":       "🧪 Email test",
    "out_dlg_send":       "📧 Send email",
    "out_body_lbl":       "Body (editable):",
    "out_lang_note":      "(email will be sent in the currently shown language)",
    "out_toggle_es":      "🌐 View in SPANISH",
    "out_toggle_en":      "🌐 View in ENGLISH (EN)",
    "out_attach_lbl":     "📎 Attachments:",
    "out_add_file":       "+ Add file",
    "out_regen_blueprint":"Regenerate HTML blueprint",
    "out_regen_working":  "Generating blueprint...",
    "out_regen_done":     "Blueprint updated: {name}",
    "out_from":           "From:",
    "out_no_email":       "no email",
    "out_no_pass":        "no password configured",
    "out_no_smtp_pass":   "❌ No SMTP password — add EMAIL_PASSWORD to .env",
    "out_close":          "✅ Close",
    "out_copy":           "📋 Copy body",
    "out_send_now":       "📤  SEND NOW",
    "out_sending":        "⏳ Sending…",
    "out_sent_ok":        "✅ Sent to {dest}",
    "out_none_attach":    "(none — click + Add file)",
    "out_select_file":    "Select attachment(s)",
    "out_view_file":      "👁 View",
    "out_attach_desc_html": "HTML Blueprint (opens in browser — use Chrome/Edge)",
    "out_attach_desc_pdf":  "Blueprint PDF",
    "out_attach_desc_txt":  "NDA — Non-Disclosure Agreement",
    # Outreach — batch send
    "out_batch_title":    "📧 Batch send",
    "out_batch_sending":  "Sending to {n} recipient(s) via SMTP.",
    "out_attach_all":     "📎 Attachments to include in ALL:",
    "out_start_send":     "📤  START SENDING",
    "out_completed":      "✅ Completed",
    "out_sent_count":     "── {ok}/{total} sent ──",
    # Outreach — edit recipient dialog
    "out_edit_name":      "Full name",
    "out_edit_inst":      "Institution",
    "out_edit_email":     "Email",
    "out_edit_lang":      "Language (EN/ES/FR)",
    "out_edit_subject":   "Subject (optional)",
    "out_save":           "Save",
    "out_cancel":         "Cancel",
    "out_err":            "Error",
    "out_err_email":      "Invalid email.",
    "out_err_name":       "Name required.",
    # Help tab
    "help_content": """
╔═══════════════════════════════════════════════════════════════════════════╗
║         🧬  CONN-CURE — Multi-Agent AI Research Control Center           ║
╚═══════════════════════════════════════════════════════════════════════════╝

GOAL: Build an AMBER computational dossier for Conn's Syndrome (APA).
      Baxdrostat is comparator/bridge context; Pembrolizumab is only an analogy.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

HOW TO USE:

  ▶ START CONTINUOUS:  Runs cycles automatically. Stops only if budget is exhausted.
  ▷ 1 CYCLE + PAUSE:  Runs one full cycle, completes post-cycle work, then stops.
  ⏹ STOP:              Stops the process. Checkpoint is saved automatically.
  ↺ NEW CYCLE:         Ignores checkpoint and starts a fresh cycle.

  ✅ IMPORTANT: No need to close this UI when stopping the process.
     Just click START or 1 CYCLE + PAUSE to resume. Code reloads
     automatically on every new start.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DASHBOARD (hover over any element to see its description):
  • Global score 0-100 with progress bar
  • Goal: 85% = recommended threshold to move to physical laboratory
  • Strategy race A/B/C
  • Auto-refreshes every 2 seconds

CONSOLE:
  • Real-time output color-coded by agent
  • Text filter, configurable auto-scroll

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

REQUIRED TOKENS:
  • ANTHROPIC_API_KEY  — REQUIRED  (console.anthropic.com)
  • HF_TOKEN          — 3D peptide structures (huggingface.co/settings/tokens)
  • KAGGLE USERNAME + TOKEN — Free GPU for MD (kaggle.com → Settings → API)

TO INSTALL SYSTEM TRAY:
  pip install pystray pillow
""",
    # Kaggle panel — buttons added 2026-05-19
    "kg_blast":          "🛡️  Validate BLAST (Agent 11)",
    "kg_blast_busy":     "⏳  BLAST running...",
    "kg_admet":          "💊  Run ADMET (RDKit)",
    "kg_admet_busy":     "⏳  ADMET...",
    "kg_mut_wt":         "🔬  MUT vs WT comparison (Kaggle)",
    "kg_md_blast_combo": "🚀  Run MD + BLAST (combo)",
    "kg_recalc":         "🔢  Recalculate verdicts (no GPU)",
    "kg_legend_post":    "ADMET: needs RDKit | MUT vs WT: launches new Kaggle (8-10h)",
    "kg_legend_combo":   "Combo: launches Kaggle MD then BLAST in parallel | Recalc: re-applies criteria to existing JSONs",
    # 3D Validation
    "v3d_title":        "🧬  pMHC complex 3D structural validation",
    "v3d_info":         ("Select one or more candidates and pick a validation option.\n"
                         "• AlphaFold Server (Google) — best quality, manual, free with Google account\n"
                         "• ColabFold — free in Colab, supports pMHC complex\n"
                         "• ESMFold — automatic via HuggingFace, peptide alone only (sanity check)"),
    "v3d_col_seq":      "Peptide",
    "v3d_col_gen":      "Gene / Mutation",
    "v3d_col_ic50":     "IC50 min",
    "v3d_col_verd":     "Verdict",
    "v3d_col_alelos":   "HLA alleles",
    "v3d_btn_af":       "📤 AlphaFold Server (best)",
    "v3d_btn_cf":       "🖥️ Open ColabFold",
    "v3d_btn_esm":      "⚡ ESMFold automatic",
    "v3d_btn_import":   "📥 Import PDB/CIF (close loop)",
    "v3d_import_title": "Import structure downloaded from AlphaFold/ColabFold",
    "v3d_no_candidates": "No screened candidates — first run 'VALIDATE MHC' in the top bar",
    "v3d_no_source":    "(no source loaded)",
    "v3d_no_sel":       "Select at least one peptide in the table.",
    "v3d_loaded":       "{n} candidates loaded — select and pick an action.",
    # Cycle semaphore
    "sec_ciclos_salud":  "Cycle health",
    "ciclos_plateau":    "⚠  PLATEAU DETECTED: last 3 cycles produced <5 findings each. "
                         "Attack Immunology, Safety and Pharmacology with technical work — "
                         "not more iterations.",
    # New tabs
    "tab_candidates":    "🧪 Candidates",
    "tab_roles":         "🧩 Roles",
    # Research roles panel
    "roles_header":      "🧩 Research Roles — runnable from the interface",
    "roles_help_btn":    "❓ Help / Ayuda",
    "roles_reminder":    "Computational hypotheses for expert review · "
                         "lab_ready = False · safety and biological evidence not established",
    "roles_log_intro":   "Pick a role and a step to run. Output appears here.\n",
    "roles_busy":        "\n[busy] wait for the current step to finish.\n",
    "roles_fin":         "\n[done] exit code: {code}\n",
    "roles_does":        "Does: {text}",
    "roles_not_proves":  "Does NOT prove: {text}",
    "roles_model_untrained": "⚪ APA model: NOT trained yet — press Gatekeeper "
                             "(trains in seconds, does not keep running).",
    "roles_model_trained":   "🟢 APA model TRAINED: {gen} · {auc} · {n} candidates · "
                             "trains in seconds (does not keep running in the background).",
    "roles_model_unreadable": "🟡 APA model: unreadable report; re-run Gatekeeper.",
    # Load 2nd dataset (import_apa file-picker)
    "roles_load_btn":    "📥 Load 2nd APA dataset (CSV file)…",
    "roles_load_title":  "Pick the APA expression CSV (APA-vs-normal)",
    "roles_load_filter": "APA expression CSV",
    "roles_load_none":   "[cancelled] no file selected.\n",
    "roles_load_run":    "Importing 2nd APA dataset: {path}\n",
    "roles_load_hint":   ("Load an APA-vs-normal dataset (CSV) and regenerate the "
                          "theranostic portfolio. NOT lab-ready; it is external "
                          "evidence to cross-check (cross-dataset consistency)."),
    "roles_help_title":  "Help / Ayuda — Research Roles",
    # V30 Research panel
    "tab_v30":           "🧭 V30 Research",
    "v30_title":         "CONN-CURE v30 — Research by agent groups",
    "v30_intro":         ("V30 does not dress up 0 safe candidates. It turns AMBER into "
                          "evidence tasks, briefs and review packages. V30.2 is the "
                          "intake for real biological evidence."),
    "v30_help_btn":      "❓ Help / Ayuda",
    "v30_help_title":    "Help / Ayuda — V30 Research",
    "v30_sec_base":      "v30 Base",
    "v30_sec_exec":      "v30.1 Executors",
    "v30_sec_evidence":  "v30.2 Real evidence / expansion",
    "v30_btn_genplan":   "Generate plan",
    "v30_btn_openreport": "Open report",
    "v30_btn_openresults": "Open results",
    "v30_btn_openjson":  "Open JSON",
    "v30_btn_t06":       "T06 Expert Packet",
    "v30_btn_runall":    "Run all v30.1",
    "v30_btn_extbrief":  "External brief",
    "v30_btn_zip":       "ZIP package",
    "v30_btn_templates": "Create templates",
    "v30_btn_openevidence": "Open evidence folder",
    "v30_btn_ingest":    "Ingest evidence",
    "v30_btn_expand":    "Expand candidates",
    "v30_btn_runall2":   "Run all V30.2",
    "v30_intro_text":    ("CONN-CURE v30 — Research Agent Groups\n"
                          "========================================================================\n\n"
                          "Recommended path:\n"
                          "  1) Generate plan\n"
                          "  2) T06 Expert Packet\n"
                          "  3) External brief\n"
                          "  4) ZIP package\n"
                          "  5) V30.2: Create templates → fill CSV with real evidence → "
                          "Run all V30.2\n\n"
                          "Important:\n"
                          "  V30.2 does not invent evidence. If the CSVs stay empty or with "
                          "ADD_REAL_...,\n  the system keeps flagging missing MS / IHC / "
                          "second dataset / Dim 5.\n\n"
                          "First step now: press 'Create templates' and then "
                          "'Open evidence folder'."),
    "v30_help_es":       ("V30 organiza la investigación en 3 bloques, de izquierda a derecha:\n\n"
                          "  • Base v30: genera el PLAN (qué tareas de evidencia faltan) y abre\n"
                          "    el reporte / resultados / JSON.\n"
                          "  • v30.1 Ejecutores: produce el Expert Packet, el brief NO confidencial\n"
                          "    y el paquete ZIP listo para revisión manual (no envío automático).\n"
                          "  • v30.2 Evidencia real: crea plantillas CSV, las ingiere y expande\n"
                          "    candidatos SOLO con evidencia real que vos cargás.\n\n"
                          "Ruta sugerida: Generar plan → T06 → Brief externo → Paquete ZIP →\n"
                          "V30.2 (plantillas → llenar CSV → Ejecutar V30.2 todo).\n\n"
                          "NO prueba nada lab-ready: sin evidencia real (MS/IHC/2º dataset/Dim5)\n"
                          "el sistema sigue marcando lo que falta. Todo es para revisión experta."),
    "v30_help_en":       ("V30 organizes research into 3 blocks, left to right:\n\n"
                          "  • v30 Base: generates the PLAN (which evidence tasks are missing) and\n"
                          "    opens the report / results / JSON.\n"
                          "  • v30.1 Executors: produces the Expert Packet, the NON-confidential\n"
                          "    brief and the ZIP package ready for manual review (no auto-send).\n"
                          "  • v30.2 Real evidence: creates CSV templates, ingests them and expands\n"
                          "    candidates ONLY with real evidence that you load.\n\n"
                          "Suggested path: Generate plan → T06 → External brief → ZIP package →\n"
                          "V30.2 (templates → fill CSV → Run all V30.2).\n\n"
                          "It proves nothing lab-ready: without real evidence (MS/IHC/2nd dataset/\n"
                          "Dim5) the system keeps flagging what is missing. All for expert review."),
    # Config panel — field labels
    "cfg_lbl_anthropic": "Anthropic (Claude)",
    "cfg_lbl_gemini": "Google Gemini",
    "cfg_lbl_deepseek": "DeepSeek",
    "cfg_lbl_emailpass": "Gmail Email Password",
    "cfg_lbl_hf": "HuggingFace Token",
    "cfg_lbl_kaggle_user": "Kaggle Username",
    "cfg_lbl_kaggle_token": "Kaggle API Token",
    "cfg_lbl_ncbi": "NCBI API Key",
    "cfg_lbl_model": "Primary model",
    "cfg_lbl_maxtokens": "Max response tokens",
    "cfg_lbl_thinking": "Extended reasoning tokens",
    "cfg_lbl_budget_max": "Max USD (stop here)",
    "cfg_lbl_budget_alert": "Alert USD (warning email)",
    "cfg_lbl_budget_beep": "Beep USD (sound alert)",
    "cfg_lbl_sender": "Sender email",
    "cfg_lbl_smtp": "SMTP port",
    "cfg_lbl_cycle_hours": "Hours between cycles",
    "cfg_lbl_email_hours": "Hours between email reports",
    "cfg_lbl_pubmed": "PubMed articles per search",
    # Config panel — tooltips
    "cfg_tip_anthropic": "Required — console.anthropic.com",
    "cfg_tip_gemini": "Agent 1 public literature",
    "cfg_tip_deepseek": "Agent 7 only (public ChEMBL data)",
    "cfg_tip_emailpass": "App password, not your normal one — myaccount.google.com > Security",
    "cfg_tip_hf": "huggingface.co/settings/tokens",
    "cfg_tip_kaggle_user": "Your username on kaggle.com",
    "cfg_tip_kaggle_token": "kaggle.com → Settings → Create New Token",
    "cfg_tip_ncbi": "Optional — raises PubMed rate limit. ncbi.nlm.nih.gov/account",
    "cfg_tip_model": "Opus=max quality/cost. Sonnet=balance. Haiku=min cost.",
    "cfg_tip_thinking": "More tokens = deeper analysis but more expensive",
    "cfg_tip_budget_max": ("The system stops when the local tracker reaches this value.\n"
                           "Update when you reload credits at console.anthropic.com"),
    "cfg_tip_sender": "Gmail account the reports are sent from",
    "cfg_tip_cycle_hours": "How many hours between full cycles (all agents)",
    "cfg_tip_reset": "Deletes gasto_acumulado.json. Use it when you reload credits at Anthropic.",
    "cfg_tip_outreach": ("TRUE = emails are prepared but NOT sent automatically.\nFALSE = "
                         "automatic sending (do NOT use without SENADI provisional patent)."),
    # Config panel — help
    "cfg_help_btn": "❓ Help / Ayuda",
    "cfg_help_title": "Help / Ayuda — Settings",
    "cfg_help_es": ("CONFIGURACIÓN — todo se guarda local (claves -> .env, resto -> config).\n\n"
                    "  • APIs: claves secretas (Anthropic obligatoria). El ojo 👁 muestra/oculta.\n"
                    "  • Modelo IA: modelo y tokens (Opus calidad / Haiku barato).\n"
                    "  • Presupuesto: el sistema SE DETIENE al llegar al máximo USD (tracker local).\n"
                    "  • Email: remitente y destinatarios de los reportes.\n"
                    "  • Ejecución: cada cuántas horas corre un ciclo / reporte.\n"
                    "  • Seguridad: 'Outreach manual' = los emails NO se envían solos (recomendado).\n\n"
                    "Pulsá 'Guardar' para escribir los cambios. Las claves nunca salen de tu equipo."),
    "cfg_help_en": ("SETTINGS — everything is stored locally (keys -> .env, rest -> config).\n\n"
                    "  • APIs: secret keys (Anthropic required). The eye 👁 shows/hides.\n"
                    "  • AI model: model and tokens (Opus quality / Haiku cheap).\n"
                    "  • Budget: the system STOPS when it reaches max USD (local tracker).\n"
                    "  • Email: sender and recipients of the reports.\n"
                    "  • Execution: how many hours between a cycle / report.\n"
                    "  • Safety: 'Manual outreach' = emails are NOT sent automatically (recommended).\n\n"
                    "Press 'Save' to write changes. Keys never leave your machine."),
    # Process Center panel
    "pc_title":          "🧭 CONN-CURE Process Center",
    "pc_subtitle":       ("Logical order: prepare data → evaluate routes → build "
                          "candidates → update map → review reports. 0 automatic "
                          "lab-ready."),
    "pc_btn_all":        "▶ Run full safe flow",
    "pc_btn_status":     "↻ Update map only",
    "pc_btn_reports":    "📄 Open reports",
    "pc_btn_clear":      "Clear console",
    "pc_help_btn":       "❓ Help / Ayuda",
    "pc_help_title":     "Help / Ayuda — Process Center",
    "pc_console_title":  "Execution console",
    "pc_console_ready":  "Center ready. Run step by step or the full safe flow.\n",
    "pc_running":        "\n=== Running: {m} ===\n",
    "pc_exit":           "[exit code] {code}\n",
    "pc_stopped":        "Flow stopped by an error. Check the output above.\n",
    "pc_done":           ("\nProcess finished. Now review the map, Candidate Factory "
                          "and visual Brief.\n"),
    "pc_btn_run":        "Run",
    "pc_btn_help_step":  "Help",
    "pc_route_label":    "Map route commands:",
    "pc_btn_run_route":  "Run selected route",
    "pc_route_none":     "No executable steps for this route; use checklist/expert review.",
    "pc_script_missing": ("Local tool not found: {path}\n"
                          "It may depend on the sibling IP_REGISTROS repo on this PC.\n"),
    "pc_reports_msg_title": "Reports",
    "pc_reports_none":   "No reports generated yet. Run the flow first.",
    "pc_reports_window": "CONN-CURE Reports",
    "pc_reports_available": "Available reports",
    "pc_help_es":        ("CENTRO DE PROCESOS: un solo lugar para correr los procesos "
                          "locales, en orden lógico de izquierda a derecha.\n\n"
                          "  0) Preparar evidencia (GTEx/UniProt/GSE64957/HPA).\n"
                          "  1) Evaluar rutas (cartera teranóstica, firma APA).\n"
                          "  2) Fabricar candidatos (Candidate Factory).\n"
                          "  3) Actualizar mapa (dynamic_status) + abrir reportes.\n\n"
                          "Podés correr paso por paso o 'Ejecutar flujo seguro completo'.\n"
                          "NO cambia gates ni scoring; 0 lab-ready automático. Todo es "
                          "para revisión experta."),
    "pc_help_en":        ("PROCESS CENTER: a single place to run the local processes, in "
                          "logical order from left to right.\n\n"
                          "  0) Prepare evidence (GTEx/UniProt/GSE64957/HPA).\n"
                          "  1) Evaluate routes (theranostic portfolio, APA signature).\n"
                          "  2) Build candidates (Candidate Factory).\n"
                          "  3) Update map (dynamic_status) + open reports.\n\n"
                          "You can run step by step or 'Run full safe flow'.\n"
                          "It does NOT change gates or scoring; 0 automatic lab-ready. "
                          "Everything is for expert review."),
    # Molecular Atlas — help
    "atlas_help_btn":    "❓ Help / Ayuda",
    "atlas_help_title":  "Help / Ayuda — Molecular Atlas",
    "atlas_help_es":     ("ATLAS MOLECULAR: compara los candidatos péptido-HLA predichos "
                          "contra atlas y referencias para priorizar hipótesis, y muestra "
                          "el cóctel en una tabla.\n\n"
                          "  • ↻ Actualizar: relee los últimos resultados.\n"
                          "  • Menú 'Avanzado': corre el pipeline completo.\n"
                          "  • Menú 'Reportes': abre el último reporte / exporta el cóctel.\n"
                          "  • Menú 'Acciones': optimizador LATAM, validadores, paquete "
                          "pre-lab y expansión.\n"
                          "  • Tabla: colores por riesgo (verde=óptimo … rojo=alto). "
                          "Doble clic abre el reporte.\n\n"
                          "NO es validación ni lab-ready: son hipótesis priorizadas para "
                          "revisión experta. La presentación natural exige "
                          "inmunopeptidómica MS."),
    "atlas_help_en":     ("MOLECULAR ATLAS: compares the predicted peptide-HLA candidates "
                          "against atlases and references to prioritize hypotheses, and "
                          "shows the cocktail in a table.\n\n"
                          "  • ↻ Refresh: re-reads the latest results.\n"
                          "  • 'Advanced' menu: runs the full pipeline.\n"
                          "  • 'Reports' menu: opens the latest report / exports the cocktail.\n"
                          "  • 'Actions' menu: LATAM optimizer, validators, pre-lab package "
                          "and expansion.\n"
                          "  • Table: risk colors (green=optimal … red=high). Double-click "
                          "opens the report.\n\n"
                          "It is NOT validation or lab-ready: these are prioritized "
                          "hypotheses for expert review. Natural presentation requires "
                          "MS immunopeptidomics."),
    # Kaggle MD panel
    "kg_title":          "🧬 MD Simulation — Kaggle GPU (free)",
    "kg_subtitle":       ("Runs real molecular dynamics (OpenMM 100ns) on Kaggle's T4 GPU. "
                          "30 free hours per week. Unlocks the 89.9% → 94.9% ceiling."),
    "kg_semaforo_unknown": "❓ UNKNOWN",
    "kg_loading":        "Loading status…",
    "kg_row_start":      "Job start:",
    "kg_row_elapsed":    "Elapsed time:",
    "kg_row_remaining":  "Remaining time (est):",
    "kg_row_results":    "Local results:",
    "kg_row_url":        "Kernel URL:",
    "kg_btn_start":      "▶  Start Kaggle MD",
    "kg_btn_test":       "🧪  Quick test (1 peptide)",
    "kg_btn_refresh":    "🔄  Refresh status",
    "kg_btn_stop":       "⏹  Stop job",
    "kg_btn_recover":    "📥  Recover latest",
    "kg_btn_folder":     "📁  View results",
    "kg_log_live":       "  Live log  ",
    "kg_help_btn":       "❓ Help / Ayuda",
    "kg_help_title":     "Help / Ayuda — MD Simulation (Kaggle)",
    "kg_help_es":        ("SIMULACIÓN MD (Kaggle GPU): corre dinámica molecular real en la "
                          "GPU gratis de Kaggle (30 h/semana) para refinar candidatos.\n\n"
                          "  • Iniciar / Test rápido: lanzan el job MD en Kaggle.\n"
                          "  • Refrescar / Detener / Recuperar / Ver resultados: gestionan "
                          "el job y sus salidas.\n"
                          "  • BLAST / ADMET / mut-vs-WT / combo: análisis post-proceso.\n"
                          "  • La tarjeta de estado muestra el semáforo y los tiempos.\n\n"
                          "Necesita usuario/token Kaggle (pestaña Configuración). NO es "
                          "lab-ready: es refinamiento computacional para revisión experta."),
    "kg_help_en":        ("MD SIMULATION (Kaggle GPU): runs real molecular dynamics on "
                          "Kaggle's free GPU (30 h/week) to refine candidates.\n\n"
                          "  • Start / Quick test: launch the MD job on Kaggle.\n"
                          "  • Refresh / Stop / Recover / View results: manage the job and "
                          "its outputs.\n"
                          "  • BLAST / ADMET / mut-vs-WT / combo: post-processing analyses.\n"
                          "  • The status card shows the traffic light and the timings.\n\n"
                          "Needs a Kaggle username/token (Settings tab). It is NOT "
                          "lab-ready: it is computational refinement for expert review."),
    # ── Visible strings that were missing (tab panels) ──────────────────────
    "ui_help_btn": "❓ Help / Ayuda",
    "ui_save": "Save",
    "ui_cancel": "Cancel",
    # Candidate Factory
    "cf_title": "Candidate Factory + Evidence Matrix (APA model)",
    "cf_btn_run": "▶ Run portfolio",
    "cf_btn_rerank": "🧪 APA re-ranking (model)",
    "cf_btn_refresh": "↻ Refresh matrix",
    "cf_btn_report": "📄 Open HTML report",
    "cf_btn_dossier": "📋 Open dossier",
    "cf_reminder": ("Computational hypotheses for expert review · lab_ready = False · "
                    "GREEN-COMPUTATIONAL ≠ lab-ready · external evidence pending"),
    "cf_status_ready": "Ready. Click a row to see why its status.",
    # Dashboard
    "dash_apis": "🚦  API status",
    "dash_unverified": "Unverified",
    "dash_badge_winner": "🏆 WINNER",
    "dash_badge_meta": "🟢 TARGET MET",
    "dash_badge_running": "🏃 Running",
    "dash_badge_discarded": "🔴 Discarded",
    "dash_no_cycles": "No previous cycles in estado_global.json",
    # Experts
    "exp_header": "EXPERTS",
    "exp_route_a": "Route A (Presentation)",
    "exp_route_b": "Route B (Immunogenicity)",
    # Discovery explainer
    "dx_guide": "GUIDE",
    "dx_prev": "← Previous step",
    "dx_next": "Next step →",
    "dx_technical": "🔧  Technical details",
    "dx_adjust": "⟳ Adjust",
    # Stages
    "st_next_actions": "⚠️  Recommended next actions:  ",
    "st_all_running": ("✓  All stages are running. Keep the cycle: "
                       "outreach + risk + IP defense."),
    # Main window
    "mw_control_center": "🧬  CONN-CURE Control Center",
    "mw_back_map": "← MAP",
    # Side navigation bar
    "nav_map": "Map", "nav_home": "Stages", "nav_candidates": "Candidates",
    "nav_processes": "Processes", "nav_v30": "V30 Research", "nav_setup": "Setup",
    "nav_discovery": "Discovery", "nav_atlas": "Atlas", "nav_risk": "Risk",
    "nav_v3d": "3D", "nav_experts": "Experts", "nav_outreach": "Outreach",
    "nav_ip": "IP", "nav_help": "Help", "nav_safe_flow": "▶ Safe flow",
    "nav_path": "🧬 CONN-CURE Path", "nav_wizard": "🪄 Wizard",
    "nav_needs": "📋 NEEDS_* Status", "nav_reports": "📂 CONN-CURE Reports",
    "nav_findings": "Findings",
    "nav_factory": "🏭 Candidate Factory",
    "findings_title": "Current findings",
    "findings_subtitle": ("Honest separator between software progress and biological evidence: "
                          "truth ladder, blockers, blood/urine/saliva signature, HTR4/MC2R and peptides."),
    "findings_disclaimer": ("Level 0 = synthetic engine smoke test, not a biological finding. "
                            "Predicted does not mean presented or safe; lab_ready always false."),
    "findings_btn_refresh": "Refresh",
    "findings_btn_write": "Write HTML/JSON",
    "findings_btn_json": "Open JSON",
    "findings_btn_html": "Open HTML",
    "findings_btn_dir": "Open folder",
    "findings_missing_report": "Report not found: {path}. Click 'Write HTML/JSON'.",
    "cdf_title": "🏭 Candidate Factory — discovery",
    "cdf_subtitle": ("Generates NEW candidates or new combinations (blood signatures, surface AND-gates, "
                     "molecule analogs, neoantigens). Rejects trivial/known facts."),
    "cdf_disclaimer": ("Candidates = computational HYPOTHESES. NOT for clinical or human use; no drug, "
                       "vector, dose, or medical recommendation. Predicted ≠ presented; presented ≠ safe."),
    "cdf_summary_title": "Candidate summary",
    "cdf_summary_empty": "No candidates yet. Click 'Run full candidate factory'.",
    "cdf_console": "Console",
    "cdf_novel": "Novel", "cdf_rejected": "Rejected (trivial/known)", "cdf_top10": "Top candidates",
    "cdf_total": "Total generated", "cdf_synthetic_warning": "Synthetic-smoke warning",
    "cdf_next_exp": "Next experiment (top)",
    "cdf_running": "=== Running: {m} ===",
    "cdf_btn_full": "Run full candidate factory", "cdf_btn_blood": "Discover blood signatures",
    "cdf_btn_surface": "Discover surface AND-gates", "cdf_btn_molecule": "Discover molecule analogs",
    "cdf_btn_neo": "Discover neoantigens", "cdf_btn_view_novel": "View novel candidates",
    "cdf_btn_view_rejected": "View rejected trivial", "cdf_btn_experiments": "Open suggested experiments",
    "cdf_btn_help": "Help",
    "cdf_help_es": ("FABRICA DE CANDIDATOS: produce TABLAS de candidatos, no reportes. Lo trivial/conocido "
                    "va a 'rechazados'. Cada candidato trae next_experiment. Ninguna salida es de uso clinico."),
    "cdf_help_en": ("CANDIDATE FACTORY: produces candidate TABLES, not reports.\n\n"
                    "- Blood signatures: combinations (not just ARR/18oxoF) with CV.\n"
                    "- AND-gates: marker combinations (not HTR4 alone) with off-target penalty.\n"
                    "- Molecules: analogs + de-novo (RDKit), preclinical ONLY, no dose/consumption.\n"
                    "- Neoantigens: peptides new vs those already in the project.\n\n"
                    "Trivial/known go to 'rejected'. Each candidate has a next_experiment. "
                    "No output is for clinical or human use."),
    # Blood signature -> neoantigen section (compute-only engine)
    "cdf_btn_blood_engine": "Blood signature → neoantigen (compute-only)",
    "cdf_btn_view_bridge": "View signature→neoantigen bridge",
    "cdf_bsn_title": "Blood signature → neoantigen (compute-only engine)",
    "cdf_bsn_compute_only": ("COMPUTE-ONLY MODE: deterministic SYNTHETIC cohort (seed=0). Everything comes "
                             "from executed code (feature permutation → models → CV → bootstrap → "
                             "permutation importance → ablation). NOT a biological result."),
    "cdf_bsn_warning": ("Synthetic smoke: signatures and subtypes are *_like (probable); NEVER an exact "
                        "mutation without FFPE/ddPCR/sequencing. Predicted ≠ presented ≠ safe."),
    "cdf_bsn_top": "Top computed signatures (subtype · gene · score)",
    "cdf_bsn_bridge": "Bridge to neoantigens (gene → candidate peptides → next experiment)",
    "cdf_bsn_empty": "No blood engine run yet. Click 'Blood signature → neoantigen (compute-only)'.",
    "cdf_btn_frontier_cycle": "Run frontier cycle",
    "cdf_btn_view_frontier": "View frontier table",
    "cdf_btn_frontier_rejected": "View frontier rejects",
    "cdf_btn_frontier_templates": "Open G templates",
    "cdf_btn_frontier_template_manifest": "Open G manifest",
    "cdf_btn_frontier_inputs": "Open G inputs folder",
    "cdf_btn_frontier_real_join": "Open real ChEMBL join",
    "cdf_btn_frontier_real_join_csv": "Open real join CSV",
    "cdf_frontier_title": "Autonomous hypothesis frontier",
    "cdf_frontier_compute_only": "COMPUTE-ONLY MODE: runs one bounded campaign per click and keeps truth ladder.",
    "cdf_frontier_top": "Top frontier hypotheses",
    "cdf_frontier_empty": "No frontier cycle yet. Click 'Run frontier cycle'.",
    "cdf_frontier_dataset_title": "Campaign G template status",
    "cdf_frontier_template_count": "Templates",
    "cdf_frontier_template_manifest": "Template manifest",
    "cdf_frontier_missing_inputs": "Missing real inputs",
    "cdf_frontier_input_dir": "Expected folder",
    "cdf_frontier_dataset_note": ("Templates or missing files are not biological evidence; they only guide "
                                  "which files to load for a later cycle."),
    "cdf_frontier_real_title": "Real ChEMBL CYP11B2/CYP11B1 join",
    "cdf_frontier_real_status": "Dataset status",
    "cdf_frontier_real_universe": "Measured real universe",
    "cdf_frontier_real_negative_control": "Campaign F negative control",
    "cdf_frontier_real_top": "Top real rows by selectivity",
    "cdf_frontier_real_note": ("Real potency/selectivity != safety. This view separates DATASET_SUPPORTED_REAL_CHEMBL "
                               "from LEVEL_0 Campaign F scaffolds and does not authorize human use."),
    "cdf_frontier_real_missing": "Real join not found: {path}",
    "cdf_frontier_path_missing": "Path not found: {path}",
    # CONN-CURE Path panel (full path from the GUI, no commands)
    "ccp_title": "🧬 CONN-CURE Path — full path",
    "ccp_subtitle": ("Run the real path from buttons: data → signature → form → mutation → HLA → "
                     "sequence → peptides → NetMHCpan → BLAST → gates → report. No commands."),
    "ccp_disclaimer": ("Generates research HYPOTHESES. NOT for clinical or human use; no drug, vector, "
                       "dose, or medical recommendation. Predicted ≠ presented; presented ≠ safe."),
    "ccp_section_steps": "Executable steps",
    "ccp_status_title": "Full path status (NEEDS_*)",
    "ccp_status_empty": "No status yet. Click 'Run full dry-run' or 'View NEEDS_* status'.",
    "ccp_console_title": "Console",
    "ccp_tier": "Tier:",
    "ccp_btn_run": "Run",
    "ccp_btn_help_step": "Help",
    "ccp_btn_wizard": "🪄 Wizard",
    "ccp_btn_init": "Initialize templates",
    "ccp_btn_loadcohort": "Load cohort",
    "ccp_btn_dryrun": "Run full dry-run",
    "ccp_btn_status": "View NEEDS_* status",
    "ccp_btn_lang": "Language ES/EN",
    "ccp_btn_help": "Help",
    "ccp_btn_open_exec": "Open executive report",
    "ccp_btn_open_reports": "Open reports folder",
    "ccp_btn_export": "Export collaborator summary",
    "ccp_no_cohort": "Cohort: none (synthetic cohort used)",
    "ccp_cohort_loaded": "Cohort: {name}",
    "ccp_running": "=== Running: {m} ===",
    "ccp_export_header": "CONN-CURE collaborator summary (path status, NEEDS_*).",
    "ccp_wizard_title": "🪄 CONN-CURE Wizard",
    "ccp_wizard_intro": ("Guides you step by step: language → mode → cohort → run → reports. "
                         "No commands needed."),
    "ccp_wizard_mode": "Choose mode:",
    "ccp_wizard_synth": "(if you do not load a cohort, a synthetic one is used for demonstration)",
    "ccp_lang_label": "Language:",
    "ccp_help_es": ("RUTA CONN-CURE: ejecuta el camino completo desde la GUI.\n\n"
                    "1) Inicializa plantillas. 2) Carga cohorte (o usa sintética). 3) Ejecuta dry-run.\n"
                    "Cada paso corre un módulo real y actualiza el estado NEEDS_*.\n\n"
                    "NEEDS_* = falta ese dato/herramienta. No es un error.\n\n"
                    "Ninguna salida es de uso clínico ni humano."),
    "ccp_help_en": ("CONN-CURE PATH: run the whole path from the GUI.\n\n"
                    "1) Initialize templates. 2) Load a cohort (or use synthetic). 3) Run dry-run.\n"
                    "Each step runs a real module and refreshes the NEEDS_* status.\n\n"
                    "NEEDS_* = that data/tool is missing. Not a program error.\n\n"
                    "No output is for clinical or human use."),
    # Trend (data values)
    "trend_rising": "rising", "trend_falling": "falling", "trend_stable": "stable",
    # Common dialogs
    "ui_info": "Information", "ui_error": "Error", "ui_warning": "Warning",
    "ui_copy": "Copy", "ui_close": "Close", "ui_copy_path": "Copy path",
    # Blueprint email dialog
    "mw_blueprint": "📧 Blueprint",
    "bp_title": "📧  Email the Blueprint",
    "bp_steps": ("Steps: 1) Open the blueprint in Chrome → Ctrl+P → Save as PDF\n"
                 "2) Click 'Open email' → attach the PDF → send"),
    "bp_file": "📄 Blueprint:", "bp_recipients": "Recipients:",
    "bp_open_mail": "📧 Open email", "bp_subject": "Subject:",
    "bp_body": "Email body:", "bp_copy_body": "📋 Copy full body",
    # Timestamps panel
    "ts_total": "Total", "ts_unstamped": "Unstamped", "ts_pending": "Pending",
    "ts_confirmed": "Confirmed", "ts_select_file": "Select a file to stamp",
    "ts_ots_missing": "ots_manager not found",
    # Outreach panel
    "or_blueprint_dash": "📄 Blueprint: —", "or_ndas_dash": "📁 NDAs: —",
    "or_col_email": "Email",
    "or_blueprint_missing": "📄 Blueprint: Not found — run a cycle",
    "or_add_recipient": "Add recipient", "or_edit_recipient": "Edit recipient",
    "or_sending": "Sending…", "or_err_open": "Error opening",
    "kg_runner_unavail": "❌  Runner unavailable",
    # Misc (small panels)
    "ui_results": "Results", "ui_select": "Select", "ui_exported": "Exported",
    "ui_err_copy": "Copy error",
    "dash_starting": "Starting...", "dash_loading_cycles": "Loading cycles…",
    "dash_score_placeholder": "Score: 0.000  |  P(lab): —%  |  Cycle: —",
    "ir_process_center": "Process Center", "ir_run_cf": "Run portfolio v29.3",
    "ir_candidates_v": "Candidates v29.3",
    "ew_submenu": "SUBMENU",
    "br_brief_visual": "📄 Visual brief",
    "br_generate": "📄 Generate non-confidential visual brief",
    # main_window — action dialog titles
    "mw_msg_safety_gate": "Safety gate", "mw_msg_green_audit": "GREEN+ audit",
    "mw_msg_master_crit": "Master Assistant — CRITICAL",
    "mw_msg_master_all": "Master Assistant — ALL pending",
    "mw_msg_blast": "BLAST human proteome", "mw_msg_kaggle_upload": "Upload MD to Kaggle",
    "mw_msg_adv_abc": "Advanced validation A+B+C", "mw_msg_resolve_amber": "Resolve AMBER",
}

_current: dict = ES
_listeners: list = []


def t(key: str) -> str:
    return _current.get(key, key)


def toggle():
    global _current
    _current = EN if _current is ES else ES
    for cb in list(_listeners):
        try:
            cb()
        except Exception:
            pass


def is_english() -> bool:
    return _current is EN


def on_change(callback):
    if callback not in _listeners:
        _listeners.append(callback)


def off(callback):
    """Quita un listener (p.ej. al cerrar una ventana) para evitar fugas."""
    try:
        _listeners.remove(callback)
    except ValueError:
        pass
