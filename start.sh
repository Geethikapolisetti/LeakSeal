#!/bin/bash
echo ""
echo " =========================================="
echo "  LeakSeal -- Expense Leak Detector"
echo " =========================================="
echo ""
echo " [1/2] Installing dependencies..."
python3 -m pip install -r requirements.txt -q
echo " [2/2] Starting server..."
echo ""
echo " Open your browser at:  http://localhost:5000"
echo " Press Ctrl+C to stop."
echo ""
python3 app.py
