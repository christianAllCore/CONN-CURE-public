@echo off
title CONN-CURE Sistema Multi-Agente - Generando hipotesis in silico Sindrome de Conn
color 0A
echo.
echo =====================================================================
echo   CONN-CURE - Sistema Multi-Agente de Investigacion Cientifica
echo   Objetivo: Generar hipotesis in silico para el Adenoma del Sindrome de Conn
echo =====================================================================
echo.
echo Verificando Python...
python --version
echo.
echo Instalando dependencias...
pip install anthropic requests --quiet
echo.
echo IMPORTANTE: Asegurate de haber editado config.py con:
echo   - Tu ANTHROPIC_API_KEY (https://console.anthropic.com)
echo   - Tu EMAIL_PASSWORD (App Password de Gmail)
echo.
echo Presiona cualquier tecla para iniciar el sistema 24/7...
pause
echo.
echo Iniciando modo continuo...
python main.py --continuo
pause
