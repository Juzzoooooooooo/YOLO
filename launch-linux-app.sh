#!/usr/bin/env bash
set -u

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"
LINUX_VENV="$BACKEND_DIR/.venv-linux"
BACKEND_PYTHON="$LINUX_VENV/bin/python"
DASHBOARD_URL="http://127.0.0.1:5173"

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
    echo ""
    echo "Stopping Traffic Control System..."

    if [ -n "$FRONTEND_PID" ] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
        kill "$FRONTEND_PID" 2>/dev/null || true
    fi

    if [ -n "$BACKEND_PID" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi
}

trap cleanup EXIT INT TERM

echo "========================================"
echo "Traffic Control System"
echo "Linux one-click launcher"
echo "========================================"

for command_name in python3 node npm; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
        echo "Error: $command_name is not installed."
        echo "Run: sudo apt install python3 python3-venv python3-pip nodejs npm"
        exit 1
    fi
done

if [ ! -x "$BACKEND_PYTHON" ]; then
    echo "Creating a Linux Python environment..."
    python3 -m venv "$LINUX_VENV" || {
        echo "Unable to create the Python environment."
        echo "Run: sudo apt install python3-venv"
        exit 1
    }
fi

if ! "$BACKEND_PYTHON" -c "import fastapi, uvicorn, sqlalchemy, cv2, serial, smbus2" >/dev/null 2>&1; then
    echo "Installing backend dependencies (first launch may take several minutes)..."
    "$BACKEND_PYTHON" -m pip install -r "$BACKEND_DIR/requirements.txt" || exit 1
fi

if [ ! -x "$FRONTEND_DIR/node_modules/.bin/vite" ]; then
    echo "Installing frontend dependencies (first launch may take several minutes)..."
    (cd "$FRONTEND_DIR" && npm install) || exit 1
fi

echo "Initializing the database..."
(cd "$BACKEND_DIR" && "$BACKEND_PYTHON" -m app.core.init_db) || exit 1

echo "Starting the backend on 127.0.0.1:8000..."
(
    cd "$BACKEND_DIR" || exit 1
    exec "$BACKEND_PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!

echo "Starting the dashboard on 127.0.0.1:5173..."
(
    cd "$FRONTEND_DIR" || exit 1
    exec npm run dev -- --host 127.0.0.1
) &
FRONTEND_PID=$!

echo "Waiting for the dashboard..."
DASHBOARD_READY=false
for _ in $(seq 1 60); do
    if "$BACKEND_PYTHON" -c "import urllib.request; urllib.request.urlopen('$DASHBOARD_URL', timeout=1)" >/dev/null 2>&1; then
        DASHBOARD_READY=true
        break
    fi

    if ! kill -0 "$BACKEND_PID" 2>/dev/null || ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
        break
    fi

    sleep 0.5
done

if [ "$DASHBOARD_READY" = true ]; then
    echo "Dashboard ready: $DASHBOARD_URL"
    if command -v xdg-open >/dev/null 2>&1 && { [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; }; then
        xdg-open "$DASHBOARD_URL" >/dev/null 2>&1 &
    fi
else
    echo "The dashboard did not become ready. Review the messages above."
fi

echo "Keep this window open while using the system."
echo "Press Ctrl+C or close this window to stop both servers."

wait -n "$BACKEND_PID" "$FRONTEND_PID"
