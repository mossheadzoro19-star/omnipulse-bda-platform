@echo off
REM Runs all 10 pipeline stages. Optional: run_pipeline.bat 5  (resume from stage 5)
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
if not exist .venv\Scripts\activate.bat (echo Run setup.bat first. & exit /b 1)
call .venv\Scripts\activate.bat
python run_all.py %*
