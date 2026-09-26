@echo off
REM Startup script for Traffic Control System (Windows)

echo ========================================
echo Traffic Control System - Municipality of Boac
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed
    pause
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo Error: Node.js is not installed
    pause
    exit /b 1
)

echo Starting backend server...
cd backend

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creating Python virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install Python dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

REM Initialize database
echo Initializing database...
python -m app.core.init_db

REM Copy .env.example to .env if not exists
if not exist ".env" (
    copy .env.example .env
)

REM Start backend server
echo Starting FastAPI backend on port 8000...
start "Backend Server" cmd /k "uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

cd ..

REM Start frontend
echo Starting frontend...
cd frontend

REM Install Node dependencies if needed
if not exist "node_modules" (
    echo Installing Node.js dependencies...
    call npm install
)

REM Copy .env.example to .env if not exists
if not exist ".env" (
    copy .env.example .env
)

REM Start frontend development server
echo Starting Vite frontend on port 5173...
start "Frontend Server" cmd /k "npm run dev"

cd ..

echo.
echo ========================================
echo System started successfully!
echo ========================================
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173
echo API Docs: http://localhost:8000/docs
echo.
echo Close the terminal windows to stop the servers
echo.
pause
