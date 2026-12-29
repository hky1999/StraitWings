@echo off
setlocal
cd /d "%~dp0..\.."
set "OPENBLAS_NUM_THREADS=1"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
  call python -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -c "import panda3d,openvino,PIL,numpy,jsbsim" >nul 2>&1
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" desktop.py %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. Check the messages above and the requirements in README.md.
pause
exit /b 1
