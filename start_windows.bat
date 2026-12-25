@echo off
title OMAR IT Cyber Academy Server
echo ============================================
echo   OMAR IT Cyber Academy - Windows 11 Pro
echo ============================================
if not exist ".venv" (
    echo Creating Python virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate.bat
echo Installing dependencies...
pip install -r requirements.txt
if not exist ".env" (
    copy .env.example .env
    echo Created .env file from .env.example - edit .env to add your GEMINI_API_KEY and Admin password!
)
echo Starting OMAR IT Cyber Academy on http://127.0.0.1:8000 ...
waitress-serve --listen=0.0.0.0:8000 wsgi:application
pause
