@echo off
echo Starting SwapLah! with Under Armour Detection...
echo.

echo Starting Python Under Armour Service...
start "Under Armour Service" cmd /k "cd /d %~dp0 && python local_ua_service.py --port 8000"

echo Waiting for Python service to start...
timeout /t 3 /nobreak > nul

echo Starting React Development Server...
start "SwapLah Frontend" cmd /k "cd /d %~dp0 && npm run dev"

echo.
echo Services started!
echo - Under Armour Service: http://localhost:8000
echo - SwapLah Frontend: http://localhost:5173
echo.
echo Press any key to stop all services...
pause > nul

echo Stopping services...
taskkill /f /im python.exe > nul 2>&1
taskkill /f /im node.exe > nul 2>&1
echo Services stopped.
