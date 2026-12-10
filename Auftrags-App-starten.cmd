@echo off
cd /d "%~dp0"
py -3 auftragsserver.py --open
if errorlevel 1 pause
