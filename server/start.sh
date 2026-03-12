#!/bin/bash
# Start the FastAPI backend server using the local venv

cd "$(dirname "$0")"

echo "Starting E-Waste API server..."
echo "API will be available at http://localhost:8000"
echo "Press Ctrl+C to stop."
echo ""

./venv/bin/uvicorn main:app --reload --host 0.0.0.0 --port 8000
