@echo off
setlocal
cd /d "%~dp0..\.."
set "BASE=%CD%"
if not exist "%BASE%\.local\pilot-lab\pilot.cmd" set "BASE=%CD%\..\StraitWings"
if not exist "%BASE%\.local\pilot-lab\pilot.cmd" (
  echo Local Game2Player not installed. Opening rule-based flight mode.
  call "%~dp0browser.cmd"
  exit /b
)
call "%BASE%\.local\pilot-lab\pilot.cmd" start
if errorlevel 1 (
  echo Local pilot unavailable. Opening rule-based flight mode.
  call "%~dp0browser.cmd"
  exit /b
)
"%BASE%\.venv\Scripts\python.exe" -m tools.browser_preview --pilot
if errorlevel 1 pause
