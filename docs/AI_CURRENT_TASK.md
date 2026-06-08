# AI_CURRENT_TASK

Estado: CONN-CURE v30 Research Agent Groups implementado.

Ultima tarea cerrada:
- Crear fase v30 para expansion y falsacion por grupos de agentes.
- Integrar V30 en GUI principal y standalone.
- Generar plan reproducible desde v29.3 Candidate Factory.

Como validar:
1. `python -m v30_research.cli`
2. `run_v30_research_groups_gui.bat`
3. Abrir GUI principal y entrar a `V30 Investigacion`.
4. Revisar `docs/V30_RESEARCH_AGENT_GROUPS_REPORT.md`.

Regla:
- V30 no declara candidatos lab-ready. Convierte AMBER en tareas de evidencia y revision experta.
