@echo off
cd /d "%~dp0"
echo CONN-CURE v30.1.1 - Non-confidential external expert brief
python -m v30_research.external_brief_cli
pause
