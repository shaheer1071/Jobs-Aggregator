@echo off
echo ========================================
echo Starting All Services
echo ========================================
echo.
echo This will open 3 terminal windows:
echo 1. Playwright MCP Server (Port 8932)
echo 2. Backend API (Port 8000)
echo 3. Instructions for Frontend
echo.
echo Press any key to continue...
pause > nul

echo.
echo Starting Playwright MCP Server...
start "Playwright MCP Server" cmd /k "python playwright_mcp_server.py"
timeout /t 3 > nul

echo Starting Backend API...
start "Backend API" cmd /k "uvicorn app.main:app --reload"
timeout /t 3 > nul

echo.
echo ========================================
echo Services Started!
echo ========================================
echo.
echo Playwright MCP: Running on port 8932
echo Backend API: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo To start frontend:
echo 1. Open a new terminal
echo 2. cd ../frontend
echo 3. npm run dev
echo 4. Open http://localhost:3000
echo.
echo Press any key to exit...
pause > nul
