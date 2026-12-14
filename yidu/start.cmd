@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto fail
set "P=.venv\Scripts\python.exe"
if not exist .venv\ready-v4 (
  "%P%" -m pip install -r requirements.txt || goto fail
  "%P%" models.py || goto fail
  "%P%" install_offline.py || goto fail
  echo ok>.venv\ready-v4
)
"%P%" app.py %*
if not errorlevel 1 exit /b 0
:fail
pause
exit /b 1
