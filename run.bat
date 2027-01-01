@echo off
rem Efia launcher. On the first run it sets everything up: Python, dependencies, shortcuts.
set "VENV=%~dp0.venv"
if not exist "%VENV%\Scripts\pythonw.exe" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_shortcuts.ps1"
if not exist "%VENV%\Scripts\pythonw.exe" goto :err
start "" "%VENV%\Scripts\pythonw.exe" "%~dp0main.py" %*
exit /b 0
:err
echo Efia could not be set up. See the message above.
pause
