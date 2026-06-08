@echo off
cd /d "%~dp0"
echo CONN-CURE v30.2 - Crear plantillas de evidencia real
python -m v30_research.evidence_ingestion_cli --mode templates
pause
