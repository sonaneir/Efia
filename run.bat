@echo off
rem Orin launcher: creates a venv in %LOCALAPPDATA%\LocalMind\venv on first run.
set VENV=%LOCALAPPDATA%\LocalMind\venv
if not exist "%VENV%\Scripts\python.exe" (
  echo Installing dependencies...
  python -m venv "%VENV%" || goto :err
  "%VENV%\Scripts\python.exe" -m pip install -q -r "%~dp0requirements.txt" || goto :err
)
start "" "%VENV%\Scripts\pythonw.exe" "%~dp0main.py" %*
exit /b 0
:err
echo Failed. Is Python 3.11+ installed and on PATH?
pause
