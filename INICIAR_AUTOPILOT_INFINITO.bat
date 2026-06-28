@echo off
title CONN-CURE AUTOPILOT (Claude + Codex) - INFINITO
cd /d "%~dp0"

echo =====================================================
echo  CONN-CURE AUTOPILOT DOBLE IA - PILOTO INFINITO
echo  Carpeta: %CD%
echo.
echo  - Alterna Claude y Codex en cada ciclo.
echo  - Si una se queda sin tokens, usa la otra.
echo  - Si las dos se quedan sin tokens, espera y reintenta
echo    (no se rinde: -MaxConsecutiveFailures 1000).
echo  - No hace commit / push / reset / delete.
echo.
echo  Para DETENER: presiona CTRL + C o cierra esta ventana.
echo =====================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File ".\run_conn_cure_dual_ai_forever.ps1" -Forever -AllowDirty -MaxConsecutiveFailures 1000

echo.
echo =====================================================
echo  EL AUTOPILOT SE DETUVO. Lee el mensaje de arriba para
echo  saber por que (CTRL+C, error, o ambos motores caidos).
echo  Para reanudar: vuelve a abrir este .bat.
echo =====================================================
pause
