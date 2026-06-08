@echo off
cd /d "%~dp0"
echo CONN-CURE v30.2 - Ingerir evidencia biologica local
python -m v30_research.evidence_ingestion_cli --mode ingest
pause
