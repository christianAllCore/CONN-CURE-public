@echo off
chcp 65001 > nul
echo ============================================================
echo CONN-CURE v29.2 - Refrescar evidencia opt-in + cartera
echo ============================================================
echo Este script puede usar red por los modulos existentes del proyecto.
echo Si no quieres descargar nada, cierra esta ventana.
pause

echo.
echo [1/7] GTEx...
python -m branches.theranostics.fetch_gtex

echo.
echo [2/7] UniProt...
python -m branches.theranostics.fetch_uniprot

echo.
echo [3/7] GEO APA/ZG/ZF...
python -m branches.theranostics.geo_apa

echo.
echo [4/7] Reporte teranostico...
python -m branches.theranostics.report

echo.
echo [5/7] Candidate Factory...
python -m candidate_factory.portfolio_builder

echo.
echo [6/7] Dynamic Map...
python -m dynamic_map.status_builder

echo.
echo [7/7] Inject v29.2...
python scripts\v29_2_update_dynamic_status_runtime.py

echo.
echo LISTO.
pause
