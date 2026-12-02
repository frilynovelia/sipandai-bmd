@echo off
cd /d "%~dp0"
start "" cmd /c "timeout /t 8 >nul & start http://localhost:8501"
python -m streamlit run app.py
pause
