@echo off
setlocal
cd /d "%~dp0multiagente_conn"
echo ============================================================
echo CONN-CURE - AUDITORIA GREEN+
echo No ejecuta continuo, Kaggle, bioRxiv, patente ni wet-lab.
echo ============================================================
python -u tools\run_green_plus_audit.py
echo.
pause
