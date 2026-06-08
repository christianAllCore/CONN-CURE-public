# AI_CURRENT_TASK

Estado: CONN-CURE v30.1 Agent Executors implementado.

Ultima tarea cerrada:
- Crear ejecutores reales locales para V30-T01 a V30-T06.
- Priorizar T06 Expert Review Packet.

Como validar:
1. `python -m v30_research.executors_cli --task T06`
2. `python -m v30_research.executors_cli --task all`
3. Abrir `docs/V30_EXPERT_REVIEW_PACKET.md`.
4. Abrir GUI V30 y usar `Ejecutar T06` o `Ejecutar todo v30.1`.

Regla:
- V30.1 no declara candidatos lab-ready. Produce paquetes de evidencia y revision experta.
