@echo off
REM build-docker.bat - Build Docker images on Windows

setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo.
echo Building Docker images...
echo.

REM Check Docker installed
where docker >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker not installed or not in PATH
    echo Install from: https://www.docker.com/products/docker-desktop
    exit /b 1
)

REM Backend
echo [1/4] Building backend...
docker build -t collab-crdt-backend:latest ./backend
if %errorlevel% neq 0 (
    echo [FAIL] Backend build failed
    exit /b 1
) else (
    echo [OK] Backend built
)

REM Frontend
echo [2/4] Building frontend...
docker build -t collab-crdt-frontend:latest ./frontend
if %errorlevel% neq 0 (
    echo [FAIL] Frontend build failed
    exit /b 1
) else (
    echo [OK] Frontend built
)

REM Test compose file
echo [3/4] Validating docker-compose...
docker-compose config >nul 2>&1
if %errorlevel% neq 0 (
    echo [FAIL] docker-compose.yml invalid
    exit /b 1
) else (
    echo [OK] docker-compose.yml valid
)

docker-compose -f docker-compose.prod.yml config >nul 2>&1
if %errorlevel% neq 0 (
    echo [FAIL] docker-compose.prod.yml invalid
    exit /b 1
) else (
    echo [OK] docker-compose.prod.yml valid
)

REM Image info
echo [4/4] Image information:
echo.
docker images | findstr collab-crdt

echo.
echo [SUCCESS] All Docker builds successful!
echo.
echo Next steps:
echo   docker-compose up              (Run locally - dev)
echo   docker-compose -f docker-compose.prod.yml up  (Run locally - prod)
echo.
