@echo off
REM deploy-render.bat - Deploy to Render on Windows

setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo.
echo Deploy to Render
echo ================
echo.

REM Check if RENDER_API_KEY is set
if "!RENDER_API_KEY!"=="" (
    echo [ERROR] RENDER_API_KEY environment variable not set
    echo.
    echo Set with:
    echo   set RENDER_API_KEY=your_api_key
    echo.
    echo Get API key from: https://dashboard.render.com/account
    echo.
    echo Manual steps:
    echo   1. Go to https://dashboard.render.com
    echo   2. Click 'New' ^> 'Web Service'
    echo   3. Connect GitHub repo
    echo   4. Render auto-detects render.yaml
    echo   5. Click 'Deploy'
    exit /b 1
)

REM Get service IDs
echo Enter your Render service IDs (find in https://dashboard.render.com):
set /p BACKEND_ID="Backend service ID (srv-...): "
set /p FRONTEND_ID="Frontend service ID (srv-...): "

if "!BACKEND_ID!"=="" (
    echo [ERROR] Backend service ID required
    exit /b 1
)

if "!FRONTEND_ID!"=="" (
    echo [ERROR] Frontend service ID required
    exit /b 1
)

echo.
echo [1/3] Deploying backend...
curl --request POST ^
  --url "https://api.render.com/deploy/srv-!BACKEND_ID!?key=!RENDER_API_KEY!" ^
  --header "Content-Type: application/json"

echo.
echo [2/3] Deploying frontend...
curl --request POST ^
  --url "https://api.render.com/deploy/srv-!FRONTEND_ID!?key=!RENDER_API_KEY!" ^
  --header "Content-Type: application/json"

echo.
echo [3/3] Waiting for deployment (30 seconds)...
timeout /t 30 /nobreak

echo.
echo [SUCCESS] Deployment triggered!
echo.
echo View deployment status:
echo   https://dashboard.render.com/services
echo.
echo Access your app:
echo   Frontend: https://collab-crdt.onrender.com
echo   Backend API: https://collab-crdt-api.onrender.com/docs
echo.
