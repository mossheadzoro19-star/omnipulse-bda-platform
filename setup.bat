@echo off
REM One-time setup for Windows: creates a virtual environment and installs dependencies.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python 3.10+ is required. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH". & exit /b 1)
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo Setup complete. Next: run_pipeline.bat, then run_dashboard.bat
