@echo off
echo Starting Under Armour Detection for SwapLah!
echo.

echo Step 1: Testing Python service...
python test_detection.py

echo.
echo Step 2: Starting Python service...
start "Under Armour Service" cmd /k "cd /d %~dp0 && python local_ua_service.py --port 8000"

echo Waiting for service to start...
timeout /t 3 /nobreak > nul

echo.
echo Step 3: Testing service connection...
python test_detection.py

echo.
echo Step 4: Starting React app...
start "SwapLah Frontend" cmd /k "cd /d %~dp0 && npm run dev"

echo.
echo ========================================
echo Services started!
echo ========================================
echo - Under Armour Service: http://localhost:8000
echo - SwapLah Frontend: http://localhost:5173 (or 5174/5175)
echo.
echo Test the integration:
echo 1. Open the SwapLah app in your browser
echo 2. Go to any category (clothing, pants, etc.)
echo 3. Take a photo in Step 2 (Logo shot)
echo 4. You should see "Under Armour" detection!
echo.
echo Press any key to stop all services...
pause > nul

echo Stopping services...
taskkill /f /im python.exe > nul 2>&1
taskkill /f /im node.exe > nul 2>&1
echo Services stopped.
