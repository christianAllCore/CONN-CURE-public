@echo off
TITLE CONN-CURE: Supervisor de Investigacion Perpetua
cls
echo ============================================================
echo   CONN-CURE: ACTIVANDO MODO AUTONOMO (GOD MODE)
echo ============================================================
echo   Este terminal mantendra vivo el sistema de investigacion.
echo   Si el codigo evoluciona, el supervisor reiniciara la app.
echo   Presiona Ctrl+C para detener la investigacion.
echo ============================================================
echo.

python supervisor_autonomo.py

pause