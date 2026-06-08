@echo off
cd /d "%~dp0"
echo CONN-CURE v30.1.2 - Building non-confidential expert outreach package
python -m v30_research.outreach_package_cli
pause
