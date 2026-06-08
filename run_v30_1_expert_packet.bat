@echo off
cd /d "%~dp0"
echo CONN-CURE v30.1 - Ejecutando T06 Expert Review Packet
python -m v30_research.executors_cli --task T06
pause
