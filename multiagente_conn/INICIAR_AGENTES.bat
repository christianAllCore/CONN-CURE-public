@echo off
chcp 65001 >nul
title CONN-CURE - Sistema Multi-Agente IA
color 0A
cd /d "%~dp0"

echo.
echo ================================================================
echo   CONN-CURE v3 - 15 AGENTES IA + AUTO-MEJORA EXPONENCIAL
echo   Objetivo: Vacuna mRNA para Sindrome de Conn (APA)
echo ================================================================
echo.
echo   Agente  1 - Literatura (PubMed, bioRxiv, Europe PMC)
echo   Agente  2 - Genomica (UniProt, OpenTargets, gnomAD)
echo   Agente  3 - Diseno ARNm in silico
echo   Agente  4 - Inmunologia y epitopos
echo   Agente  5 - Bioinformatica (AlphaFold, GEO, IEDB)
echo   Agente  6 - Ensayos clinicos (ClinicalTrials.gov)
echo   Agente  7 - Farmacologia y drug repurposing
echo   Agente  8 - Director de investigacion
echo   Agente  9 - Datasets genomicos reales (GEO, ClinVar, TCGA)
echo   Agente 10 - EVOLUCION: analiza ciclo y mejora el sistema
echo   Agente 11 - Seguridad (Red Teamer, veto cortisol)
echo   Agente 12 - Farmacocinetica PBPK (LNP distribucion tisular)
echo   Agente 13 - Selectividad molecular QM/MM
echo   Agente 14 - Repertorio TCR (cobertura poblacional)
echo   Agente 15 - Laboratorio Virtual (Docking + MD + ESMFold + Kaggle GPU)
echo.
echo   Dashboard : dashboard\index.html (abrir en el navegador)
echo   Estado    : results\estado_global.json
echo   Vacuna    : results\vaccine_candidates\mejor_candidato_actual.json
echo.
echo   Presiona CTRL+C para detener. El sistema guarda el estado.
echo ================================================================
echo.

set PYTHONUNBUFFERED=1
set PYTHONPATH=%~dp0;%PYTHONPATH%

python -u -X utf8 supervisor_autonomo.py

echo.
echo === CONN-CURE DETENIDO ===
echo El checkpoint fue guardado. Al reiniciar retoma donde quedo.
echo.
pause
