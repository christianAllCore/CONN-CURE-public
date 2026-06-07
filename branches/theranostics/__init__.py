"""Rama Teranóstica de CONN-CURE v2 (hypothesis-generating, in silico).

Flujo: descubrir blanco de superficie APA-enriquecido -> filtrar surfaceome
-> safety vs adrenal normal / cortisol / órganos vitales -> buscar ligando
-> clasificar modalidad (imagen / entrega dirigida / silenciamiento) ->
score diagnóstico-primero -> cartera para revisión experta.

Módulos:
  data_sources      - manifiesto metadata-only de atlas/herramientas/APIs
  target_discovery  - carga blancos + filtro surfaceome + enriquecimiento APA
  ligand_finder     - ligandos por blanco + modalidad + radio-marcaje (LATAM)
  safety            - safety gates teranósticos (reusa _common)
  scorer            - sub-scores + composite 0-100 + clasificación modalidad
  report            - orquesta, escribe JSON/CSV/HTML, build_branch_status()

Ejecutar: `python -m branches.theranostics.report`
NO produce dosis, síntesis ni protocolos accionables.
"""
