@echo off
cd /d "%~dp0"
set "ENV_DIR=%LOCALAPPDATA%\UniNest\venv"
if not exist "%ENV_DIR%\Scripts\python.exe" py -3 -m venv "%ENV_DIR%"
if errorlevel 1 (
  echo Python 3 is required to run UniNest.
  pause
  exit /b 1
)
"%ENV_DIR%\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)
"%ENV_DIR%\Scripts\python.exe" share.py
pause
