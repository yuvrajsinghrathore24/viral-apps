@echo off
title PlayPredict MLOps Production Stack

:: Force the working directory to be where this batch file lives
cd /d "%~dp0"

echo ============================================================
echo      Starting PlayPredict MLOps Production Environment
echo               Celery Worker: 4x Concurrent Prefork
echo ============================================================
echo.

:: 1. Stop any services already using our ports
echo [Step 1] Releasing ports 3000, 8000, 5555 if in use...
powershell -Command "Stop-Process -Id (Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue).OwningProcess -Force" >nul 2>&1
powershell -Command "Stop-Process -Id (Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue).OwningProcess -Force" >nul 2>&1
powershell -Command "Stop-Process -Id (Get-NetTCPConnection -LocalPort 5555 -ErrorAction SilentlyContinue).OwningProcess -Force" >nul 2>&1
echo Ports cleared.
echo.

:: 2. Bring up Docker services (Redis + FastAPI API + Celery Worker with 4 concurrent processes + Prometheus)
echo [Step 2] Building Docker images and starting containers (this may take a minute)...
docker compose up --build -d
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Docker Compose failed to start! Make sure Docker Desktop is running.
    echo Press any key to exit...
    pause
    exit /b 1
)
echo.
echo Docker services started successfully!
echo.

:: 3. Start Next.js Frontend locally
echo [Step 3] Starting Next.js Frontend on port 3000...
start "PlayPredict NextJS Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"
echo.

:: 4. Start Celery Flower monitor locally (connects to Dockerized Redis)
echo [Step 4] Starting Celery Flower Task Monitor on port 5555...
start "PlayPredict Flower Monitor" cmd /k "cd /d "%~dp0backend" && uv pip install flower && .venv\Scripts\celery -A app.tasks.celery_tasks.celery_app --broker=redis://localhost:6379/0 flower --port=5555"
echo.

echo ============================================================
echo All services are up!
echo.
echo   App Frontend:   http://localhost:3000
echo   API Swagger:    http://localhost:8000/docs
echo   Flower Monitor: http://localhost:5555
echo   Prometheus:     http://localhost:9090
echo   Health Check:   http://localhost:8000/health
echo   Raw Metrics:    http://localhost:8000/metrics
echo ============================================================
echo.

echo Opening browser tabs in 12 seconds (giving services time to start)...
timeout /t 12 >nul

start http://localhost:3000
start http://localhost:5555
start http://localhost:8000/docs
start http://localhost:9090

echo.
echo All tabs opened! Happy testing.
echo.
pause
