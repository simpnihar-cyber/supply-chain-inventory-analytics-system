@echo off
setlocal
cd /d "%~dp0"

echo ============================================================================
echo   Supply Chain ^& Inventory Analytics System - First-Time Setup
echo ============================================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not added to PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo and check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/6] Creating virtual environment ^(.venv^)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [1/6] Virtual environment already exists.
)

echo [2/6] Installing required Python libraries...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Package installation failed. Check your internet connection.
    pause
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [INFO] Created .env from .env.example.
    )
)

echo [3/6] Initializing SQLite relational database...
".venv\Scripts\python.exe" database\init_db.py
if errorlevel 1 (
    echo [ERROR] Database initialization failed.
    pause
    exit /b 1
)

echo [4/6] Generating simulated supply chain dataset...
".venv\Scripts\python.exe" data\generate_dataset.py
if errorlevel 1 (
    echo [ERROR] Dataset generation failed.
    pause
    exit /b 1
)

echo [5/6] Running ETL data cleaning pipeline...
".venv\Scripts\python.exe" pipeline\etl_pipeline.py
if errorlevel 1 (
    echo [ERROR] ETL pipeline failed.
    pause
    exit /b 1
)

echo [6/6] Training Machine Learning models ^(Logistic Regression ^& Random Forest^)...
".venv\Scripts\python.exe" ml\train_model.py
if errorlevel 1 (
    echo [ERROR] Model training failed.
    pause
    exit /b 1
)

echo.
echo ============================================================================
echo   Setup Complete!
echo   Double-click START_PROJECT.bat anytime to launch the web application.
echo   Default Admin Login: admin / admin123 ^(change in .env before init_db if desired^)
echo ============================================================================
pause
