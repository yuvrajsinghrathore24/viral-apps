@echo off
title PlayPredict AI Stopper

echo ============================================================
echo               Stopping PlayPredict AI System
echo ============================================================
echo.

:: 1. Stop Redis Container
echo [1/3] Stopping Redis Docker container...
docker compose down
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Failed to bring down Redis container. Ensure Docker is running.
) else (
    echo Redis container stopped successfully.
)
echo.

:: 2. Target Specific Processes via Active Ports (FastAPI, NextJS, Flower)
echo [2/3] Terminating service processes bound to ports...

:: Port 3000 (Next.js Frontend)
powershell -Command "Stop-Process -Id (Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue).OwningProcess -Force" >nul 2>&1
:: Port 8000 (FastAPI Backend)
powershell -Command "Stop-Process -Id (Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue).OwningProcess -Force" >nul 2>&1
:: Port 5555 (Flower Celery Monitor)
powershell -Command "Stop-Process -Id (Get-NetTCPConnection -LocalPort 5555 -ErrorAction SilentlyContinue).OwningProcess -Force" >nul 2>&1

echo Service processes terminated.
echo.

:: 3. Close PlayPredict Console Windows
echo [3/3] Closing active console windows...
taskkill /F /FI "WINDOWTITLE eq PlayPredict*" >nul 2>&1
echo Console windows closed.
echo.

echo ============================================================
echo All services have been stopped successfully!
echo ============================================================
echo.
timeout /t 3
exit /b
