@echo off
setlocal EnableExtensions EnableDelayedExpansion
title CONN-CURE - Borrar de GitHub sin borrar local

REM ============================================================
REM  BORRAR DE GITHUB SIN BORRAR TU DISCO LOCAL
REM
REM  Ejecutar desde:
REM      C:\DATA_LEAD_EC\PA_GUI
REM
REM  Este BAT NO borra la carpeta local:
REM      multiagente_conn\apps
REM
REM  Lo que hace:
REM    1) Agrega exclusiones a .gitignore.
REM    2) Quita del INDICE de Git la carpeta pesada con git rm --cached.
REM    3) Quita del INDICE basura de parches/ZIP/backups si estaba trackeada.
REM    4) Hace commit.
REM    5) Hace push NORMAL, sin force.
REM
REM  Resultado:
REM    - En GitHub desaparece multiagente_conn/apps si estaba subida.
REM    - En tu disco local queda intacta.
REM ============================================================

cd /d "%~dp0"

if not exist "CONN_CURE_GUI.py" (
    echo.
    echo [ERROR] Ejecuta este BAT desde la raiz de PA_GUI.
    echo Debe existir CONN_CURE_GUI.py.
    echo.
    pause
    exit /b 1
)

if not exist ".git" (
    echo.
    echo [ERROR] Esta carpeta no tiene .git.
    echo.
    pause
    exit /b 1
)

git --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Git no esta instalado o no esta en PATH.
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  BORRAR DE GITHUB SIN BORRAR LOCAL
echo ============================================================
echo.
echo Carpeta pesada local que se conservara en disco:
echo   %CD%\multiagente_conn\apps
echo.
echo Esta carpeta se quitara SOLO del indice de Git/GitHub:
echo   multiagente_conn/apps
echo.
echo Tambien se quitaran del indice, si existen:
echo   ZIP/RAR/7Z de parches V34/V35
echo   APLICAR_V34 / APLICAR_V35 temporales
echo   README_V34 / README_V35 temporales
echo   backups CONN_CURE_GUI.py.bak*
echo.
echo NO se usara force.
echo.
choice /C SN /M "Confirmas quitar estos archivos de GitHub pero conservarlos localmente?"
if errorlevel 2 (
    echo Cancelado.
    pause
    exit /b 0
)

echo.
echo ============================================================
echo  [1/6] Agregando exclusiones a .gitignore
echo ============================================================

if not exist ".gitignore" type nul > ".gitignore"

call :add_ignore "multiagente_conn/apps/"
call :add_ignore "__pycache__/"
call :add_ignore "*.pyc"
call :add_ignore ".pytest_cache/"
call :add_ignore ".mypy_cache/"
call :add_ignore ".ruff_cache/"
call :add_ignore ".venv/"
call :add_ignore "venv/"
call :add_ignore "env/"
call :add_ignore "node_modules/"
call :add_ignore "_ARCHIVO_*"
call :add_ignore "PA_GUI_BACKUP_*"
call :add_ignore "CONN_CURE_GUI.py.bak*"
call :add_ignore "CONN_CURE_V34*.zip"
call :add_ignore "CONN_CURE_V35*.zip"
call :add_ignore "CONN_CURE_V34*.rar"
call :add_ignore "CONN_CURE_V35*.rar"
call :add_ignore "CONN_CURE_V34*.7z"
call :add_ignore "CONN_CURE_V35*.7z"
call :add_ignore "APLICAR_V34*"
call :add_ignore "APLICAR_V35_PROJECT_STABILIZATION*"
call :add_ignore "APLICAR_V35_1_HOTFIX*"
call :add_ignore "README_V34*"
call :add_ignore "README_V35*"
call :add_ignore ".env"
call :add_ignore "*.key"
call :add_ignore "*.pem"
call :add_ignore "*.p12"

git add .gitignore

echo OK .gitignore actualizado.

echo.
echo ============================================================
echo  [2/6] Quitando del indice Git, NO del disco
echo ============================================================

REM La opcion --cached conserva archivos en tu disco local.
git rm -r --cached --ignore-unmatch "multiagente_conn/apps"

REM Basura tipica de parches si fue subida/trackeada.
git rm -r --cached --ignore-unmatch "CONN_CURE_V34*.zip"
git rm -r --cached --ignore-unmatch "CONN_CURE_V35*.zip"
git rm -r --cached --ignore-unmatch "CONN_CURE_V34*.rar"
git rm -r --cached --ignore-unmatch "CONN_CURE_V35*.rar"
git rm -r --cached --ignore-unmatch "CONN_CURE_V34*.7z"
git rm -r --cached --ignore-unmatch "CONN_CURE_V35*.7z"
git rm -r --cached --ignore-unmatch "APLICAR_V34*"
git rm -r --cached --ignore-unmatch "APLICAR_V35_PROJECT_STABILIZATION*"
git rm -r --cached --ignore-unmatch "APLICAR_V35_1_HOTFIX*"
git rm -r --cached --ignore-unmatch "README_V34*"
git rm -r --cached --ignore-unmatch "README_V35*"
git rm -r --cached --ignore-unmatch "CONN_CURE_GUI.py.bak*"
git rm -r --cached --ignore-unmatch "v34_*.py"
git rm -r --cached --ignore-unmatch "v35_candidate_factory_panel_patch.py"

echo.
echo Verificando que multiagente_conn/apps ya no este trackeado...
git ls-files "multiagente_conn/apps" > "%TEMP%\conn_cure_apps_tracked.txt"
for %%A in ("%TEMP%\conn_cure_apps_tracked.txt") do set SZ=%%~zA

if not "%SZ%"=="0" (
    echo.
    echo [ERROR] Todavia hay archivos trackeados en multiagente_conn/apps:
    type "%TEMP%\conn_cure_apps_tracked.txt"
    echo.
    echo No hare commit.
    pause
    exit /b 1
)

echo OK: multiagente_conn/apps ya no esta trackeado.

echo.
echo ============================================================
echo  [3/6] Estado que se subira
echo ============================================================

git status --short

echo.
echo Revisa arriba:
echo   D = se borrara de GitHub, pero queda local.
echo   M .gitignore = se actualizaran exclusiones.
echo.
choice /C SN /M "Confirmas commit de limpieza remota?"
if errorlevel 2 (
    echo Cancelado antes de commit.
    pause
    exit /b 0
)

echo.
echo ============================================================
echo  [4/6] Commit
echo ============================================================

git commit -m "Remove heavy local-only files from GitHub tracking"
if errorlevel 1 (
    echo.
    echo [INFO] No hubo cambios para commit o el commit fallo.
    echo Si no hubo cambios, puede que GitHub ya no tuviera esa carpeta trackeada.
    echo.
    choice /C SN /M "Quieres intentar push de todas formas?"
    if errorlevel 2 (
        pause
        exit /b 0
    )
)

echo.
echo ============================================================
echo  [5/6] Push normal a GitHub
echo ============================================================

for /f "delims=" %%b in ('git branch --show-current') do set BRANCH=%%b
if "%BRANCH%"=="" set BRANCH=main

echo Rama local:
echo   %BRANCH%
echo.
echo Ejecutando:
echo   git push origin %BRANCH%:main
echo.

git push origin %BRANCH%:main
if errorlevel 1 (
    echo.
    echo [ERROR] Fallo el push normal.
    echo No se uso force.
    echo Posibles causas:
    echo   - Tu rama esta atrasada respecto a GitHub.
    echo   - La rama main esta protegida.
    echo   - No tienes permisos.
    echo.
    echo NO borres nada manualmente todavia. Pega este error para revisar.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  [6/6] LISTO
echo ============================================================
echo GitHub/main fue actualizado.
echo Si multiagente_conn/apps estaba en GitHub, ahora desaparece de main.
echo Tu carpeta local:
echo   %CD%\multiagente_conn\apps
echo queda intacta.
echo.
pause
exit /b 0

:add_ignore
set "LINE=%~1"
findstr /X /C:"%LINE%" ".gitignore" >nul 2>&1
if errorlevel 1 (
    >> ".gitignore" echo %LINE%
)
exit /b 0
