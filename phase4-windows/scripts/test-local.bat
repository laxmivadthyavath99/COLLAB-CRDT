@echo off
REM test-local.bat - Integration test with docker-compose on Windows

setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo.
echo Testing local deployment...
echo.

REM Start services
echo [1/5] Starting services...
docker-compose up -d
if %errorlevel% neq 0 (
    echo [FAIL] Failed to start services
    exit /b 1
)

REM Wait for services
echo [2/5] Waiting for services (10 seconds)...
timeout /t 10 /nobreak

set FAIL=0

REM Test health check
echo [3/5] Testing endpoints...
curl -s -o nul -w "[OK] Health check (HTTP %%{http_code})\n" http://localhost:8000/api/health
if %errorlevel% neq 0 (
    echo [FAIL] Health check failed
    set /a FAIL+=1
)

REM Test room creation
echo Testing room creation...
for /f %%A in ('powershell -Command "Get-Random"') do set ROOM_ID=test-room-%%A

curl -s -X POST http://localhost:8000/api/rooms ^
  -H "Content-Type: application/json" ^
  -d "{\"room_id\": \"%ROOM_ID%\", \"document_name\": \"test.py\"}" > nul

if %errorlevel% neq 0 (
    echo [FAIL] Room creation failed
    set /a FAIL+=1
) else (
    echo [OK] Room creation
)

REM Test conflict detection
echo Testing conflict detection...
curl -s -X POST http://localhost:8000/api/analysis/ ^
  -H "Content-Type: application/json" ^
  -d "{\"source\": \"def foo():\n    pass\ndef foo():\n    return 1\n\"}" > analysis_output.txt

findstr /M "DUPLICATE_DEF" analysis_output.txt >nul
if %errorlevel% equ 0 (
    echo [OK] Conflict detection
) else (
    echo [FAIL] Conflict detection
    set /a FAIL+=1
)

REM Test frontend
echo Testing frontend...
curl -s -o nul -w "[OK] Frontend (HTTP %%{http_code})\n" http://localhost
if %errorlevel% neq 0 (
    echo [FAIL] Frontend test failed
    set /a FAIL+=1
)

REM Stop services
echo [4/5] Stopping services...
docker-compose down

REM Clean up
if exist "analysis_output.txt" del analysis_output.txt

echo.
echo [5/5] Test complete
echo.
if %FAIL% equ 0 (
    echo [SUCCESS] All tests passed! Ready to deploy.
    exit /b 0
) else (
    echo [ERROR] %FAIL% test(s) failed
    exit /b 1
)
