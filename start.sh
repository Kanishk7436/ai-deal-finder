#!/bin/bash
# AI Deal Finder — local development launcher

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "✦  Starting AI Deal Finder..."

# Backend
echo "→ Starting backend on http://localhost:8000"
cd "$ROOT/backend"
if [ ! -d "venv" ]; then
  echo "  Creating virtual environment..."
  python3 -m venv venv
fi
source venv/bin/activate
pip install -r requirements.txt -q
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

# Frontend
echo "→ Starting frontend on http://localhost:5173"
cd "$ROOT/frontend"
npm install --silent
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✓ Backend:  http://localhost:8000"
echo "✓ Frontend: http://localhost:5173"
echo "✓ API docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM
wait
