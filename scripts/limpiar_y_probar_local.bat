@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0\.."

echo ============================================================
echo  CONN-CURE PA GUI - limpieza y pruebas locales
echo ============================================================
echo.

echo [1/5] Eliminando caches locales...
for /d /r %%d in (__pycache__) do (
    if exist "%%d" rmdir /s /q "%%d"
)
if exist ".pytest_cache" rmdir /s /q ".pytest_cache"

echo [2/5] Verificando compilacion Python...
python -m compileall -q branches dynamic_map gui tests
if errorlevel 1 (
    echo [ERROR] Fallo compileall.
    exit /b 1
)

echo [3/5] Ejecutando pytest...
python -m pytest tests -q
if errorlevel 1 (
    echo [ERROR] Fallaron pruebas.
    exit /b 1
)

echo [4/5] Regenerando dynamic_status...
python -m dynamic_map.status_builder
if errorlevel 1 (
    echo [ERROR] Fallo dynamic_map.status_builder.
    exit /b 1
)

echo [5/5] Smoke test GUI...
python scripts\local_smoke_test.py
if errorlevel 1 (
    echo [ERROR] Fallo smoke test GUI.
    exit /b 1
)

echo.
echo [OK] Todo paso correctamente.
pause
exit /b 0
