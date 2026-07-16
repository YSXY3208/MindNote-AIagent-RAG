@echo off
chcp 65001 >nul
title MindNote Launcher

echo ============================================
echo    MindNote - Start All Services
echo ============================================
echo.

echo [1/3] Starting Django User Service (port 8001)...
start "Django-8001" cmd /k "cd /d "%~dp0DjangoUserService" && uv run python manage.py runserver 8001"
timeout /t 3 /nobreak >nul

echo [2/3] Starting FastAPI Backend (port 8000)...
start "FastAPI-8000" cmd /k "cd /d "%~dp0backend" && uv run python -m uvicorn main:app --reload"
timeout /t 3 /nobreak >nul

echo [3/3] Starting Vue Frontend (port 3000)...
start "Vue-3000" cmd /k "cd /d "%~dp0front" && npm run dev"
timeout /t 5 /nobreak >nul

echo.
echo All services started!
echo.
echo   Frontend:  http://localhost:3000
echo   FastAPI:   http://localhost:8000
echo   API Docs:  http://localhost:8000/docs
echo   Django:    http://localhost:8001
echo.
echo Close each CMD window to stop services.
echo.

start http://localhost:3000

pause
