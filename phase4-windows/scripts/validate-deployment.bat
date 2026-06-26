@echo off
REM validate-deployment.bat - Pre-deployment checklist for Windows

setlocal enabledelayedexpansion
cd /d "%~dp0.."

set PASS=0
set FAIL=0

echo.
echo CollabCRDT Deployment Validation
echo ==================================
echo.

REM 1. Required files
echo 1. Required Files
if exist "README.md" (
    echo [OK] README.md
    set /a PASS+=1
) else (
    echo [FAIL] README.md (missing)
    set /a FAIL+=1
)

if exist "DEPLOYMENT.md" (
    echo [OK] DEPLOYMENT.md
    set /a PASS+=1
) else (
    echo [FAIL] DEPLOYMENT.md (missing)
    set /a FAIL+=1
)

if exist "docker-compose.yml" (
    echo [OK] docker-compose.yml
    set /a PASS+=1
) else (
    echo [FAIL] docker-compose.yml (missing)
    set /a FAIL+=1
)

if exist "docker-compose.prod.yml" (
    echo [OK] docker-compose.prod.yml
    set /a PASS+=1
) else (
    echo [FAIL] docker-compose.prod.yml (missing)
    set /a FAIL+=1
)

if exist ".env.production" (
    echo [OK] .env.production
    set /a PASS+=1
) else (
    echo [FAIL] .env.production (missing)
    set /a FAIL+=1
)

REM 2. Backend
echo.
echo 2. Backend
if exist "backend\requirements.txt" (
    echo [OK] backend\requirements.txt
    set /a PASS+=1
) else (
    echo [FAIL] backend\requirements.txt (missing)
    set /a FAIL+=1
)

if exist "backend\Dockerfile" (
    echo [OK] backend\Dockerfile
    set /a PASS+=1
) else (
    echo [FAIL] backend\Dockerfile (missing)
    set /a FAIL+=1
)

if exist "backend\app" (
    echo [OK] backend\app\
    set /a PASS+=1
) else (
    echo [FAIL] backend\app\ (missing)
    set /a FAIL+=1
)

REM 3. Frontend
echo.
echo 3. Frontend
if exist "frontend\package.json" (
    echo [OK] frontend\package.json
    set /a PASS+=1
) else (
    echo [FAIL] frontend\package.json (missing)
    set /a FAIL+=1
)

if exist "frontend\Dockerfile" (
    echo [OK] frontend\Dockerfile
    set /a PASS+=1
) else (
    echo [FAIL] frontend\Dockerfile (missing)
    set /a FAIL+=1
)

REM 4. Cloud configs
echo.
echo 4. Cloud Deployment Configs
if exist ".aws\cloudformation.yaml" (
    echo [OK] .aws\cloudformation.yaml
    set /a PASS+=1
) else (
    echo [FAIL] .aws\cloudformation.yaml (missing)
    set /a FAIL+=1
)

if exist "render.yaml" (
    echo [OK] render.yaml
    set /a PASS+=1
) else (
    echo [FAIL] render.yaml (missing)
    set /a FAIL+=1
)

REM 5. Check tools
echo.
echo 5. Required Tools
where docker >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Docker installed
    set /a PASS+=1
) else (
    echo [FAIL] Docker not found (install from docker.com)
    set /a FAIL+=1
)

where docker-compose >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] docker-compose installed
    set /a PASS+=1
) else (
    echo [FAIL] docker-compose not found
    set /a FAIL+=1
)

where python >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Python installed
    set /a PASS+=1
) else (
    echo [FAIL] Python not found
    set /a FAIL+=1
)

where node >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Node.js installed
    set /a PASS+=1
) else (
    echo [FAIL] Node.js not found
    set /a FAIL+=1
)

REM 6. Summary
echo.
echo ==================================
echo Summary: %PASS% passed, %FAIL% failed
echo.

if %FAIL% equ 0 (
    echo [SUCCESS] All checks passed! Ready to deploy.
    exit /b 0
) else (
    echo [ERROR] Fix the %FAIL% issue(s) before deploying.
    exit /b 1
)
