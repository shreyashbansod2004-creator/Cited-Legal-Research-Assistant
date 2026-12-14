
@echo off
setlocal
cd /d "%~dp0"

title Cited Legal Research Assistant - Installer

echo.
echo ==========================================
echo   CITED LEGAL RESEARCH ASSISTANT
echo   First-time installation
echo ==========================================
echo.

echo [1/5] Checking Python...
python --version
if errorlevel 1 goto error

echo.
echo [2/5] Creating virtual environment...
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto error
) else (
    echo Existing virtual environment found. Reusing it.
)

set "PYTHON=.venv\Scripts\python.exe"

echo.
echo [3/5] Installing dependencies...
"%PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto error

"%PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo [4/5] Preparing environment configuration...
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo Created .env from .env.example.
    ) else (
        echo WARNING: .env.example not found.
    )
) else (
    echo Existing .env preserved.
)

echo.
echo [5/5] Preparing legal database...

if exist "data\database\legal_research.db" (
    echo Existing database found.
    echo Skipping import and embedding generation to protect saved data.
) else (
    echo Initializing database...
    "%PYTHON%" scripts\create_database.py
    if errorlevel 1 goto error

    echo Importing legal documents...
    "%PYTHON%" scripts\import_documents.py
    if errorlevel 1 goto error

    echo Generating legal search embeddings...
    "%PYTHON%" scripts\create_embeddings.py
    if errorlevel 1 goto error
)

echo.
echo ==========================================
echo   INSTALLATION COMPLETED SUCCESSFULLY
echo ==========================================
echo.
echo Next: double-click run.bat to launch the app.
echo Add your Groq API key to .env for AI answers.
echo.
pause
exit /b 0

:error
echo.
echo ==========================================
echo   INSTALLATION FAILED
echo ==========================================
echo Check the error messages above.
echo Fix the issue and run install.bat again.
echo.
pause
exit /b 1
