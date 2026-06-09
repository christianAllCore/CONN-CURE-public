@echo off
setlocal EnableExtensions EnableDelayedExpansion
title CONN-CURE - Verificar GitHub y Local

REM ============================================================
REM  VERIFICACION CONN-CURE / PA_GUI
REM
REM  Este BAT NO modifica nada.
REM  Solo verifica:
REM    1) GitHub/main actualizado.
REM    2) Local HEAD vs origin/main.
REM    3) multiagente_conn/apps NO trackeado ni en GitHub.
REM    4) .gitignore contiene exclusion.
REM    5) No hay basura V34/V35 en GitHub/main.
REM    6) Estado local.
REM ============================================================

cd /d "%~dp0"

if not exist "CONN_CURE_GUI.py" (
    echo.
    echo [ERROR] Ejecuta este BAT desde la raiz de PA_GUI.
    pause
    exit /b 1
)

if not exist ".git" (
    echo.
    echo [ERROR] Esta carpeta no tiene .git.
    pause
    exit /b 1
)

git --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Git no esta instalado o no esta en PATH.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  VERIFICACION LOCAL VS GITHUB
echo ============================================================

echo.
echo [1/7] Fetch origin...
git fetch origin
if errorlevel 1 (
    echo [ERROR] Fallo git fetch origin.
    pause
    exit /b 1
)

echo.
echo [2/7] Rama y commits...
for /f "delims=" %%b in ('git branch --show-current') do set BRANCH=%%b
if "%BRANCH%"=="" set BRANCH=(sin rama)

for /f "delims=" %%h in ('git rev-parse HEAD') do set LOCAL_HEAD=%%h
for /f "delims=" %%h in ('git rev-parse origin/main') do set REMOTE_MAIN=%%h

echo Rama local: %BRANCH%
echo Local HEAD:  %LOCAL_HEAD%
echo GitHub main: %REMOTE_MAIN%

if /I "%LOCAL_HEAD%"=="%REMOTE_MAIN%" (
    echo [OK] Local HEAD y GitHub/main son el mismo commit.
) else (
    echo [WARN] Local HEAD y GitHub/main NO son el mismo commit.
    echo Diferencias de commits:
    git log --oneline --left-right --decorate HEAD...origin/main
    echo.
    echo Diferencias de archivos:
    git diff --name-status HEAD..origin/main
)

echo.
echo [3/7] Estado local de trabajo...
git status --short
if errorlevel 1 (
    echo [WARN] No se pudo leer git status.
)

echo.
echo [4/7] Verificando que multiagente_conn/apps NO este trackeado localmente...
git ls-files "multiagente_conn/apps" > "%TEMP%\conn_cure_apps_tracked_local.txt"
for %%A in ("%TEMP%\conn_cure_apps_tracked_local.txt") do set SZ_LOCAL=%%~zA

if "%SZ_LOCAL%"=="0" (
    echo [OK] multiagente_conn/apps NO esta trackeado localmente.
) else (
    echo [ERROR] multiagente_conn/apps aun esta trackeado localmente:
    type "%TEMP%\conn_cure_apps_tracked_local.txt"
)

echo.
echo [5/7] Verificando que multiagente_conn/apps NO exista en GitHub/main...
git ls-tree -r --name-only origin/main | findstr /I "multiagente_conn/apps multiagente_conn\\apps" > "%TEMP%\conn_cure_apps_remote.txt"
for %%A in ("%TEMP%\conn_cure_apps_remote.txt") do set SZ_REMOTE=%%~zA

if "%SZ_REMOTE%"=="0" (
    echo [OK] multiagente_conn/apps NO aparece en GitHub/main.
) else (
    echo [ERROR] multiagente_conn/apps AUN aparece en GitHub/main:
    type "%TEMP%\conn_cure_apps_remote.txt"
)

echo.
echo [6/7] Verificando .gitignore...
findstr /X /C:"multiagente_conn/apps/" ".gitignore" >nul 2>&1
if errorlevel 1 (
    echo [WARN] .gitignore NO contiene exactamente: multiagente_conn/apps/
    echo Recomendado agregarlo.
) else (
    echo [OK] .gitignore contiene multiagente_conn/apps/
)

echo.
echo [7/7] Buscando basura de parches en GitHub/main...
git ls-tree -r --name-only origin/main > "%TEMP%\conn_cure_remote_files.txt"

findstr /I ^
 "CONN_CURE_V34 CONN_CURE_V35 APLICAR_V34 APLICAR_V35_PROJECT_STABILIZATION APLICAR_V35_1_HOTFIX README_V34 README_V35 CONN_CURE_GUI.py.bak" ^
 "%TEMP%\conn_cure_remote_files.txt" > "%TEMP%\conn_cure_remote_garbage.txt"

for %%A in ("%TEMP%\conn_cure_remote_garbage.txt") do set SZ_GARBAGE=%%~zA

if "%SZ_GARBAGE%"=="0" (
    echo [OK] No se detecto basura V34/V35/backups en GitHub/main.
) else (
    echo [WARN] Se detectaron posibles archivos basura en GitHub/main:
    type "%TEMP%\conn_cure_remote_garbage.txt"
)

echo.
echo ============================================================
echo  RESUMEN VISUAL
echo ============================================================

if /I "%LOCAL_HEAD%"=="%REMOTE_MAIN%" (
    echo [OK] COMMIT LOCAL = GITHUB MAIN
) else (
    echo [WARN] COMMIT LOCAL != GITHUB MAIN
)

if "%SZ_LOCAL%"=="0" (
    echo [OK] APPS NO TRACKEADO LOCALMENTE
) else (
    echo [ERROR] APPS SIGUE TRACKEADO LOCALMENTE
)

if "%SZ_REMOTE%"=="0" (
    echo [OK] APPS NO ESTA EN GITHUB MAIN
) else (
    echo [ERROR] APPS SIGUE EN GITHUB MAIN
)

if "%SZ_GARBAGE%"=="0" (
    echo [OK] SIN BASURA V34/V35 EN GITHUB MAIN
) else (
    echo [WARN] HAY POSIBLE BASURA EN GITHUB MAIN
)

echo.
echo Si todos los puntos importantes salen OK, ya esta parejo.
echo.
pause
exit /b 0
