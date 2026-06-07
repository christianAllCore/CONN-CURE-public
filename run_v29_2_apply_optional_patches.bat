@echo off
chcp 65001 > nul
echo ============================================================
echo CONN-CURE v29.2 - Parches opcionales
echo ============================================================
echo Esto modifica main.py y gui/main_window.py, dejando backups.
echo Cierra la GUI antes de continuar.
pause

echo.
echo [1/3] Textos conservadores...
python scripts\v29_2_patch_main_texts.py

echo.
echo [2/3] Memoria/contexto ampliado...
python scripts\v29_2_patch_memory_limits.py

echo.
echo [3/3] Panel GUI v29.2...
python scripts\v29_2_patch_gui.py

echo.
echo LISTO. Abre:
echo   python CONN_CURE_GUI.py
echo o:
echo   python CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py
pause
