@echo off
cd /d "%~dp0"
echo CONN-CURE v30.1 - Ejecutores todos los paquetes
python -m v30_research.executors_cli --task all
pause
