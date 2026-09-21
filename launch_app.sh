#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# QlikHunter Launcher Script
# Ensures Flask backend is running and opens the Web Dashboard in browser
# ─────────────────────────────────────────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="$SCRIPT_DIR/venv/bin/python3"
PORT=5050
URL="http://127.0.0.1:$PORT"

# Check if app.py is already running on port 5050
if ! lsof -i :$PORT > /dev/null 2>&1; then
    echo "🚀 Starting QlikHunter App Server..."
    cd "$SCRIPT_DIR"
    nohup "$VENV_PYTHON" app.py > /dev/null 2>&1 &
    disown
    sleep 2
fi

echo "🌐 Opening QlikHunter Dashboard at $URL"

# Open in Chrome / Brave / default browser
if command -v google-chrome &> /dev/null; then
    google-chrome --app="$URL" || google-chrome "$URL" &
elif command -v brave &> /dev/null; then
    brave --app="$URL" || brave "$URL" &
elif command -v xdg-open &> /dev/null; then
    xdg-open "$URL" &
else
    python3 -m webbrowser "$URL" &
fi

exit 0
