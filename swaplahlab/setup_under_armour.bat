@echo off
echo Setting up Under Armour Detection for SwapLah!
echo.

echo Step 1: Testing current model...
python test_and_retrain.py

echo.
echo Step 2: Starting Python service...
start "Under Armour Service" cmd /k "python local_ua_service.py --port 8000"

echo.
echo Step 3: Starting React app...
start "SwapLah Frontend" cmd /k "npm run dev"

echo.
echo Services started!
echo - Under Armour Service: http://localhost:8000
echo - SwapLah Frontend: http://localhost:5173
echo.
echo Test the integration by taking a photo in Step 2!
echo.
pause
