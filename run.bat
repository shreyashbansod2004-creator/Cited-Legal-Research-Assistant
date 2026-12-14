
@echo off
setlocal
cd /d "%~dp0"

title Cited Legal Research Assistant

echo.
echo ==========================================
echo   CITED LEGAL RESEARCH ASSISTANT
echo ==========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Installation not found.
    echo Please run install.bat first.
    pause
    exit /b 1
)

echo Starting application...
echo.
echo Your browser will open at:
echo http://127.0.0.1:8000/app
echo.
echo Keep this window open while using the application.
echo Press CTRL+C to stop the server.
echo.

start "" http://127.0.0.1:8000/app

".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

echo.
echo Application stopped.
pause
