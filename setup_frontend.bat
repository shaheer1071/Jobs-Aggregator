@echo off
echo ========================================
echo Frontend Setup Script
echo ========================================
echo.

cd ..\frontend

echo Creating directories...
if not exist "src\lib" mkdir src\lib
if not exist "src\components" mkdir src\components

echo.
echo ========================================
echo MANUAL STEPS REQUIRED:
echo ========================================
echo.
echo 1. Copy files from FRONTEND_CODE_FILES.md to:
echo    - src/lib/api.js
echo    - src/components/ChatMessage.js
echo    - src/components/JobCard.js
echo    - src/components/ChatInput.js
echo    - src/components/Chatbot.js
echo    - src/app/page.js
echo.
echo 2. Create .env.local with:
echo    NEXT_PUBLIC_API_URL=http://localhost:8000
echo.
echo 3. Install dependencies:
echo    npm install axios
echo.
echo 4. Update src/app/globals.css (see FRONTEND_CODE_FILES.md)
echo.
echo ========================================
echo After completing above steps, run:
echo ========================================
echo.
echo Terminal 1: cd backend ^& python playwright_mcp_server.py
echo Terminal 2: cd backend ^& uvicorn app.main:app --reload
echo Terminal 3: cd frontend ^& npm run dev
echo.
echo Then visit: http://localhost:3000
echo.
pause
