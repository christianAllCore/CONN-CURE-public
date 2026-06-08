@echo off
cd /d "%~dp0"
echo CONN-CURE v30.2 - Expansion controlada de candidatos
python -m v30_research.evidence_ingestion_cli --mode expand
pause
