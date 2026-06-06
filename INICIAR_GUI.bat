@echo off
title CONN-CURE Control Center
color 1F
cls

echo.
echo  ===============================================================
echo    CONN-CURE Control Center v1.0
echo    Interfaz visual para investigacion multi-agente
echo    Sindrome de Conn - APA mRNA Vaccine Project
echo  ===============================================================
echo.
echo  Iniciando interfaz grafica...
echo.

cd /d "%~dp0"

:: Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python no encontrado. Instala Python 3.10+ desde python.org
    pause
    exit /b 1
)

:: Instalar dependencias opcionales silenciosamente si no están
python -c "import pystray" >nul 2>&1
if errorlevel 1 (
    echo  Instalando pystray para bandeja del sistema...
    pip install pystray pillow --quiet
)

:: Lanzar GUI
set PYTHONUNBUFFERED=1
python CONN_CURE_GUI.py

if errorlevel 1 (
    echo.
    echo  [ERROR] El GUI encontro un error. Ver mensaje arriba.
    pause
)
