@echo off
setlocal
cd /d "%~dp0"

echo ============================================================================
echo   Retraining Supply Chain ML Delivery Delay Models
echo ============================================================================
echo.

if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=.venv\Scripts\python.exe"
) else (
    set "PY_EXE=python"
)

echo [1/3] Regenerating simulated dataset...
"%PY_EXE%" data\generate_dataset.py
if errorlevel 1 (
    echo [ERROR] Dataset generation failed.
    pause
    exit /b 1
)

echo [2/3] Running ETL pipeline...
"%PY_EXE%" pipeline\etl_pipeline.py
if errorlevel 1 (
    echo [ERROR] ETL pipeline failed.
    pause
    exit /b 1
)

echo [3/3] Training Logistic Regression and Random Forest models...
"%PY_EXE%" ml\train_model.py
if errorlevel 1 (
    echo [ERROR] Model training failed.
    pause
    exit /b 1
)

echo.
echo [DONE] Models retrained and saved to ml\delivery_delay_model.joblib
pause
