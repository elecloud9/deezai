@echo off
rem Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
rem Start DeezAI on Windows: double-click this file. It opens the dashboard in your browser.
rem   1. If DeezAI.exe (from the Releases page) is in this folder or in Downloads, it uses that: no Python needed.
rem   2. Otherwise it finds Python 3.11+ (or installs Python 3.13 with winget), sets DeezAI up once, then starts it.
setlocal EnableExtensions
cd /d "%~dp0"
title DeezAI

set "EXE="
for /f "delims=" %%F in ('dir /b /o-d "%~dp0deezai*.exe" 2^>nul') do if not defined EXE set "EXE=%~dp0%%F"
for /f "delims=" %%F in ('dir /b /o-d "%USERPROFILE%\Downloads\deezai*.exe" 2^>nul') do if not defined EXE set "EXE=%USERPROFILE%\Downloads\%%F"
if defined EXE (
  echo Starting the DeezAI dashboard from "%EXE%"
  echo Your browser opens at http://127.0.0.1:8765/  - keep this window open; close it to stop DeezAI.
  "%EXE%" --ui
  pause
  exit /b 0
)

set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1 && set "PY=python"
if not defined PY if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set "PY="%LocalAppData%\Programs\Python\Python313\python.exe""
if not defined PY (
  echo Python 3.11 or newer was not found. Installing Python 3.13 with winget...
  winget install -e --id Python.Python.3.13 --scope user --accept-source-agreements --accept-package-agreements
  if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set "PY="%LocalAppData%\Programs\Python\Python313\python.exe""
)
if not defined PY (
  echo.
  echo Could not install Python automatically. Install Python 3.13 from https://www.python.org/downloads/
  echo ^(tick "Add python.exe to PATH"^), then double-click this file again.
  echo Or download DeezAI.exe from the Releases page, put it in this folder, and double-click this file again.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo First run: setting up DeezAI. This takes a minute or two...
  %PY% -m venv .venv || goto fail
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q --upgrade pip
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
)
echo.
echo Starting DeezAI. Your browser opens at http://127.0.0.1:8765/
echo Keep this window open while you use DeezAI. Close it (or press Ctrl+C) to stop.
echo.
".venv\Scripts\python.exe" deezai.py --ui
echo.
echo DeezAI has stopped.
pause
exit /b 0

:fail
echo.
echo Setup did not finish. Check your internet connection, then double-click this file again.
echo If it keeps failing, delete the .venv folder here and try once more.
pause
exit /b 1
