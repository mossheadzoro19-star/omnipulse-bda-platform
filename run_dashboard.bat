@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
call .venv\Scripts\activate.bat
streamlit run dashboard\app.py
