@echo off
cd /d "%~dp0"
echo CONN-CURE v30.2 - Evidencia + expansion completa
python -m v30_research.evidence_ingestion_cli --mode all
pause
