@echo off
cd /d "%~dp0"
python build.py --watch
if errorlevel 1 pause
