@echo off
chcp 65001 > nul
echo ============================================================
echo CONN-CURE v29.3 - MC2R Functional Risk Gate
echo ============================================================
echo.

echo [1/5] Compilando modulos...
python -m compileall -q candidate_factory scripts
if errorlevel 1 (
  echo ERROR: Fallo compileall.
  pause
  exit /b 1
)

echo.
echo [2/5] Ejecutando pruebas v29.3...
python -m pytest tests\test_candidate_factory_v29_3.py -q
if errorlevel 1 (
  echo AVISO: pytest fallo o no esta instalado. Continuo con ejecucion principal.
)

echo.
echo [3/5] Reconstruyendo cartera...
python -m candidate_factory.portfolio_builder
if errorlevel 1 (
  echo ERROR: Fallo candidate_factory.portfolio_builder.
  pause
  exit /b 1
)

echo.
echo [4/5] Actualizando mapa dinamico...
python -m dynamic_map.status_builder
if errorlevel 1 (
  echo AVISO: dynamic_map.status_builder fallo. Continuo.
)

echo.
echo [5/5] Inyectando estado v29.3...
python scripts\v29_3_update_dynamic_status_runtime.py

echo.
echo ============================================================
echo LISTO v29.3.
echo Revisa:
echo   docs\V29_CANDIDATE_FACTORY_REPORT.md
echo   docs\V29_3_MC2R_FUNCTIONAL_RISK_GATE.md
echo   candidate_factory\results\candidate_registry.csv
echo ============================================================
pause
