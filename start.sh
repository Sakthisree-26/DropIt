#!/bin/bash

# E-WASTE PLATFORM - QUICK START SCRIPT

echo "🚀 Starting E-Waste Platform..."
echo ""

# Check if we're in the right directory
if [ ! -d "client" ] || [ ! -d "server" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    exit 1
fi

# Start Backend
echo "📡 Starting Backend Server..."
cd server
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt > /dev/null 2>&1
echo "✅ Backend dependencies installed"

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "   Create server/.env with your API keys"
    echo "   See SETUP_GUIDE.md for details"
fi

# Start backend in background
uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "✅ Backend running on http://localhost:8000 (PID: $BACKEND_PID)"

cd ..

# Start Frontend
echo ""
echo "📱 Starting Client App..."
cd client

if [ ! -d "node_modules" ]; then
    echo "Installing npm dependencies..."
    npm install
fi

echo "✅ Client dependencies ready"
echo ""
echo "🎉 PLATFORM IS READY!"
echo ""
echo "To stop the backend, run: kill $BACKEND_PID"
echo ""

# Start Expo
npm start
