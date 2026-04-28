@echo off
echo.
echo  ==========================================
echo   LeakSeal -- Expense Leak Detector
echo  ==========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python not found.
    echo  Download from: https://www.python.org/downloads/
    pause
    exit /b
)

echo  [1/2] Installing dependencies...
python -m pip install -r requirements.txt -q

echo  [2/2] Starting server...
echo.
echo  Open your browser at:  http://localhost:5000
echo  Press Ctrl+C to stop.
echo.

python app.py
pause
