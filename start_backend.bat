@echo off
echo ========================================
echo Starting Backend API Server
echo ========================================
echo.
echo Starting on: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop
echo ========================================
echo.

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
