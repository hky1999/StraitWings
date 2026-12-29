@echo off
setlocal
cd /d "%~dp0..\.."
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m tools.browser_preview
) else if exist "..\StraitWings\.venv\Scripts\python.exe" (
  "..\StraitWings\.venv\Scripts\python.exe" -m tools.browser_preview
) else (
  where py.exe >nul 2>nul
  if errorlevel 1 (
    python -m tools.browser_preview
  ) else (
    py -3 -m tools.browser_preview
  )
)
if errorlevel 1 pause
