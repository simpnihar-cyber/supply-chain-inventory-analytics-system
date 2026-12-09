@echo off
setlocal
cd /d "%~dp0"

echo ============================================================================
echo   Launching Supply Chain ^& Inventory Analytics System
echo ============================================================================
echo.

if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=.venv\Scripts\python.exe"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python not found. Run SETUP.bat first.
        pause
        exit /b 1
    )
    set "PY_EXE=python"
)

if not exist "database\supply_chain.db" (
    echo [INFO] Database not found. Initializing...
    "%PY_EXE%" database\init_db.py
)

if not exist "data\processed\cleaned_supply_chain.csv" (
    echo [INFO] Processed dataset not found. Generating and cleaning...
    "%PY_EXE%" data\generate_dataset.py
    "%PY_EXE%" pipeline\etl_pipeline.py
)

if not exist "ml\delivery_delay_model.joblib" (
    echo [INFO] Trained ML model not found. Training now...
    "%PY_EXE%" ml\train_model.py
)

echo Opening browser at http://127.0.0.1:5000 ...
echo Keep this window open while using the app. Press CTRL+C to stop the server.
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:5000"
"%PY_EXE%" app.py

if errorlevel 1 (
    echo.
    echo [ERROR] Flask server exited unexpectedly.
    pause
)
