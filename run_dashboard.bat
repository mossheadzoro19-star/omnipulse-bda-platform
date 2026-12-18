@echo off
REM Opens the Streamlit dashboard at http://localhost:8501
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\Scripts\activate.bat (echo Run setup.bat first. & exit /b 1)
call .venv\Scripts\activate.bat
streamlit run dashboard\app.py
