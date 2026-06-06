@echo off
title CONN-CURE - Siguiente Seguro
cd /d "%~dp0multiagente_conn"
set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1
set CONN_CURE_AUTO_REPROGRAM=0
echo Ruta unica: si hay gate AMBER/RED, primero cierra AMBER.
echo No avanza a continuo, Kaggle, bioRxiv, patente ni wet-lab.
echo.
python tools\run_next_gate.py
echo.
echo Terminado. Presiona una tecla para cerrar.
pause >nul
