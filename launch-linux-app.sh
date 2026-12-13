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

# ------------------------------------------------------------------
# Check required system commands
# ------------------------------------------------------------------
for command_name in python3 node npm; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
        echo "Error: $command_name is not installed."
        echo "Run: sudo apt install python3 python3-venv python3-pip nodejs npm"
        exit 1
    fi
done

# ------------------------------------------------------------------
# Raspberry Pi / ARM64 opencv system dependencies
# These are required by opencv-python-headless on ARM64.
# They are usually already installed on Pi OS but are harmless to check.
# ------------------------------------------------------------------
_MISSING_APT=""
for pkg in libgl1 libglib2.0-0 libgstreamer1.0-0 libgstreamer-plugins-base1.0-0; do
    if ! dpkg -s "$pkg" >/dev/null 2>&1; then
        _MISSING_APT="$_MISSING_APT $pkg"
    fi
done
if [ -n "$_MISSING_APT" ]; then
    echo "Installing missing system libraries for OpenCV:$_MISSING_APT"
    sudo apt-get install -y $_MISSING_APT || {
        echo "Warning: could not install system libraries. OpenCV may fail to import."
    }
fi

# ------------------------------------------------------------------
# Create the Python virtual environment if it does not exist
# ------------------------------------------------------------------
if [ ! -x "$BACKEND_PYTHON" ]; then
    echo "Creating a Linux Python environment..."
    python3 -m venv "$LINUX_VENV" || {
        echo "Unable to create the Python environment."
        echo "Run: sudo apt install python3-venv"
        exit 1
    }
fi

# ------------------------------------------------------------------
# Install / verify backend dependencies
# piwheels.org provides pre-built ARM64 wheels for the Pi, including
# opencv-python-headless, numpy, and pyserial — avoiding multi-hour
# source builds that often fail on the Pi 4B.
# ------------------------------------------------------------------
if ! "$BACKEND_PYTHON" -c "import fastapi, uvicorn, sqlalchemy, cv2, serial, smbus2" >/dev/null 2>&1; then
    echo "Installing backend dependencies..."
    echo "(Using piwheels.org for pre-built ARM64 wheels — first launch may take a few minutes)"

    "$BACKEND_PYTHON" -m pip install --upgrade pip

    "$BACKEND_PYTHON" -m pip install \
        --extra-index-url https://www.piwheels.org/simple \
        -r "$BACKEND_DIR/requirements.txt" || {

        echo ""
        echo "pip install failed. Trying fallback: system opencv + remaining packages..."

        # Fallback: use the system-installed opencv (apt install python3-opencv)
        # and create the venv with --system-site-packages so it can see it.
        if python3 -c "import cv2" >/dev/null 2>&1; then
            echo "System OpenCV found. Recreating venv with --system-site-packages..."
            rm -rf "$LINUX_VENV"
            python3 -m venv --system-site-packages "$LINUX_VENV"
            "$BACKEND_PYTHON" -m pip install \
                --extra-index-url https://www.piwheels.org/simple \
                fastapi uvicorn[standard] python-multipart sqlalchemy \
                pydantic pydantic-settings python-dotenv websockets \
                aiofiles numpy Pillow pyserial smbus2 || exit 1
        else
            echo ""
            echo "OpenCV is not available. Install it with:"
            echo "  sudo apt install python3-opencv"
            echo "Then re-run this launcher."
            exit 1
        fi
    }
fi

# ------------------------------------------------------------------
# Install frontend dependencies
# ------------------------------------------------------------------
if [ ! -x "$FRONTEND_DIR/node_modules/.bin/vite" ]; then
    echo "Installing frontend dependencies (first launch may take a few minutes)..."
    (cd "$FRONTEND_DIR" && npm install) || exit 1
fi

# ------------------------------------------------------------------
# Create runtime directories
# ------------------------------------------------------------------
mkdir -p "$BACKEND_DIR/logs"

# ------------------------------------------------------------------
# Initialize the database
# ------------------------------------------------------------------
echo "Initializing the database..."
(cd "$BACKEND_DIR" && "$BACKEND_PYTHON" -m app.core.init_db) || exit 1

# ------------------------------------------------------------------
# Start the backend
# ------------------------------------------------------------------
echo "Starting the backend on 127.0.0.1:8000..."
(
    cd "$BACKEND_DIR" || exit 1
    exec "$BACKEND_PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!

# ------------------------------------------------------------------
# Start the frontend
# ------------------------------------------------------------------
echo "Starting the dashboard on 127.0.0.1:5173..."
(
    cd "$FRONTEND_DIR" || exit 1
    exec npm run dev -- --host 127.0.0.1
) &
FRONTEND_PID=$!

# ------------------------------------------------------------------
# Wait for dashboard to become ready
# (use a manual loop instead of `wait -n` for bash 4 compatibility)
# ------------------------------------------------------------------
echo "Waiting for the dashboard..."
DASHBOARD_READY=false
for _ in $(seq 1 60); do
    if "$BACKEND_PYTHON" -c \
        "import urllib.request; urllib.request.urlopen('$DASHBOARD_URL', timeout=1)" \
        >/dev/null 2>&1; then
        DASHBOARD_READY=true
        break
    fi

    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        echo ""
        echo "Backend process stopped unexpectedly. Check the output above for errors."
        exit 1
    fi

    if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
        echo ""
        echo "Frontend process stopped unexpectedly. Check the output above for errors."
        exit 1
    fi

    sleep 0.5
done

if [ "$DASHBOARD_READY" = true ]; then
    echo ""
    echo "Dashboard ready: $DASHBOARD_URL"
    if command -v xdg-open >/dev/null 2>&1 && \
       { [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; }; then
        xdg-open "$DASHBOARD_URL" >/dev/null 2>&1 &
    fi
else
    echo ""
    echo "Dashboard did not become ready within 30 s."
    echo "The backend and frontend may still be starting — try opening $DASHBOARD_URL manually."
fi

echo ""
echo "Keep this window open while using the system."
echo "Press Ctrl+C or close this window to stop both servers."

# Wait for either process to exit — compatible with bash 4 (Pi OS default)
while kill -0 "$BACKEND_PID" 2>/dev/null && kill -0 "$FRONTEND_PID" 2>/dev/null; do
    sleep 1
done
