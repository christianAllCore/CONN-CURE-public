@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0\.."

echo ============================================================
echo  CONN-CURE PA GUI - Fase 2 Cientifica
echo  Rescue matrix + Surfaceome expansion + QA
echo ============================================================
echo.

echo [1/5] Generando matriz de rescate...
python -m branches.theranostics.rescue_matrix
if errorlevel 1 (
    echo [ERROR] Fallo rescue_matrix.
    exit /b 1
)

echo [2/5] Generando expansion surfaceome...
python -m branches.theranostics.surfaceome_expansion
if errorlevel 1 (
    echo [ERROR] Fallo surfaceome_expansion.
    exit /b 1
)

echo [3/5] Ejecutando tests...
python -m pytest tests -q
if errorlevel 1 (
    echo [ERROR] Fallaron tests.
    exit /b 1
)

echo [4/5] Verificando compilacion...
python -m compileall -q branches dynamic_map gui tests
if errorlevel 1 (
    echo [ERROR] Fallo compileall.
    exit /b 1
)

echo [5/5] Regenerando dynamic_status...
python -m dynamic_map.status_builder
if errorlevel 1 (
    echo [ERROR] Fallo dynamic_status.
    exit /b 1
)

echo.
echo [OK] Fase 2 cientifica completada.
echo Revise:
echo   docs\RESCUE_MATRIX.md
echo   docs\SURFACEOME_EXPANSION_PLAN.md
echo   docs\DIMENSION5_REQUIREMENTS.md
echo   docs\SECOND_DATASET_SEARCH.md
pause
exit /b 0
