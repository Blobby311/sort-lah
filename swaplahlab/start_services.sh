#!/bin/bash
echo "Starting SwapLah! with Under Armour Detection..."
echo

echo "Starting Python Under Armour Service..."
python3 local_ua_service.py --port 8000 &
PYTHON_PID=$!

echo "Waiting for Python service to start..."
sleep 3

echo "Starting React Development Server..."
npm run dev &
NPM_PID=$!

echo
echo "Services started!"
echo "- Under Armour Service: http://localhost:8000"
echo "- SwapLah Frontend: http://localhost:5173"
echo
echo "Press Ctrl+C to stop all services..."

# Function to cleanup on exit
cleanup() {
    echo "Stopping services..."
    kill $PYTHON_PID 2>/dev/null
    kill $NPM_PID 2>/dev/null
    echo "Services stopped."
    exit 0
}

# Trap Ctrl+C
trap cleanup SIGINT

# Wait for user to stop
wait
