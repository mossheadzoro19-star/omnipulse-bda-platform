@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python run_all.py %*
pause
