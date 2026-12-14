@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto fail
set "P=.venv\Scripts\python.exe"
if not exist .venv\ready (
  "%P%" -m pip install -r requirements.txt || goto fail
  echo ok>.venv\ready
)
if exist models.py "%P%" models.py
if errorlevel 1 goto fail
"%P%" app.py %*
if not errorlevel 1 exit /b 0
:fail
pause
exit /b 1
