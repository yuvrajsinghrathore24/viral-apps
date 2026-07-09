@echo off
title PlayPredict AI Orchestrator

echo ============================================================
echo               Starting PlayPredict AI System
echo ============================================================
echo.

:: 1. Start Redis via Docker
echo [1/4] Starting Redis container...
docker compose up -d redis
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Failed to start Redis via docker compose.
    echo Make sure Docker Desktop is running. Attempting to proceed anyway...
) else (
    echo Redis is running successfully.
)
echo.

:: 2. Start FastAPI Backend API
echo [2/5] Launching FastAPI Backend API in a new window...
start "PlayPredict API" cmd /k "cd backend && .venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

:: 3. Start Celery Worker
echo [3/5] Launching Celery Worker (Solo Pool) in a new window...
start "PlayPredict Celery Worker" cmd /k "cd backend && .venv\Scripts\celery -A app.tasks.celery_tasks.celery_app worker --loglevel=info -P solo"

:: 4. Start Celery Flower Dashboard (with auto-install check)
echo [4/5] Launching Celery Task Monitor (Flower) in a new window...
start "PlayPredict Celery Monitor (Flower)" cmd /k "cd backend && uv pip install flower && .venv\Scripts\celery -A app.tasks.celery_tasks.celery_app flower --port=5555"

:: 5. Start Next.js Frontend
echo [5/5] Launching Next.js Frontend Development Server in a new window...
start "PlayPredict NextJS Frontend" cmd /k "cd frontend && npm run dev"

:: 6. Run Baseline Data Drift Check
echo.
echo Running baseline data drift report check...
backend\.venv\Scripts\python scripts\check_drift.py
echo.

echo ============================================================
echo All services have been launched!
echo - API is running at: http://localhost:8000
echo - API Docs are at:   http://localhost:8000/docs
echo - Frontend is at:   http://localhost:3000
echo - Flower is at:     http://localhost:5555
echo ============================================================
echo.

echo Launching browser dashboards...
timeout /t 5 >nul
start http://localhost:3000
start http://localhost:5555
start http://localhost:8000/docs

echo.
pause
