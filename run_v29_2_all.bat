@echo off
chcp 65001 > nul
echo ============================================================
echo CONN-CURE v29.2 FULL - Candidate Factory / Evidence Portfolio
echo ============================================================
echo.

echo [0/7] Validando instalacion...
python scripts\v29_2_validate_installation.py
if errorlevel 1 (
  echo ERROR: Instalacion incompleta.
  pause
  exit /b 1
)

echo.
echo [1/7] Inicializando memoria/evidencia...
python -m candidate_factory.evidence_memory

echo.
echo [2/7] Compilando modulos...
python -m compileall -q candidate_factory gui scripts
if errorlevel 1 (
  echo ERROR: Fallo compileall.
  pause
  exit /b 1
)

echo.
echo [3/7] Estado de datasets...
python -m candidate_factory.dataset_validator

echo.
echo [4/7] Construyendo cartera v29.2...
python -m candidate_factory.portfolio_builder
if errorlevel 1 (
  echo ERROR: Fallo candidate_factory.portfolio_builder.
  pause
  exit /b 1
)

echo.
echo [5/7] Actualizando mapa dinamico base...
python -m dynamic_map.status_builder
if errorlevel 1 (
  echo AVISO: No se pudo actualizar dynamic_map.status_builder. Continuo con salidas v29.2.
)

echo.
echo [6/7] Inyectando resumen v29.2 en dynamic_status.json...
python scripts\v29_2_update_dynamic_status_runtime.py

echo.
echo [7/7] Pruebas minimas...
python -m pytest tests\test_candidate_factory_v29.py -q
if errorlevel 1 (
  echo AVISO: pytest fallo o no esta instalado. La cartera ya fue generada.
)

echo.
echo ============================================================
echo LISTO.
echo Revisa:
echo   candidate_factory\results\candidate_registry.csv
echo   candidate_factory\results\candidate_portfolio.json
echo   candidate_factory\results\candidate_portfolio.md
echo   docs\V29_CANDIDATE_FACTORY_REPORT.md
echo   data_registry\dataset_status.json
echo   evidence_memory\manifest.json
echo ============================================================
pause
