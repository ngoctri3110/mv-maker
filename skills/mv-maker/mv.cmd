@echo off
rem Python: MV_PYTHON, runtime.txt, local .venv, registered runtime, shared venv, setup.
setlocal
set "D=%~dp0"
set "PY="
if defined MV_PYTHON set "PY=%MV_PYTHON%"
if not defined PY if exist "%D%runtime.txt" set /p PY=<"%D%runtime.txt"
if defined PY if not exist "%PY%" (
  echo [mv] runtime "%PY%" not found - falling back
  set "PY="
)
if not defined PY if exist "%D%.venv\Scripts\python.exe" (
  if exist "%D%.venv\Lib\site-packages\yaml\__init__.py" set "PY=%D%.venv\Scripts\python.exe"
  if exist "%D%.venv\.mv-installing" set "PY="
)
set "SHARED=%USERPROFILE%\.mv-maker"
if defined MV_MAKER_HOME set "SHARED=%MV_MAKER_HOME%"
if not defined PY if exist "%SHARED%\runtime.txt" set /p PY=<"%SHARED%\runtime.txt"
if defined PY if not exist "%PY%" set "PY="
if not defined PY if exist "%SHARED%\venv\Scripts\python.exe" set "PY=%SHARED%\venv\Scripts\python.exe"
if not defined PY (
  echo [mv] first run - installing dependencies into this skill folder ^(see: mv doctor --use-shared to share one runtime^)... 1>&2
  powershell -NoProfile -ExecutionPolicy Bypass -File "%D%setup.ps1" 1>&2 || exit /b 1
  set "PY=%D%.venv\Scripts\python.exe"
)
"%PY%" "%D%scripts\mv.py" %*
