#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# QlikHunter Daily Runner
# Runs at 8:00 AM IST (02:30 UTC) every day via cron.
# Loads .env, activates the venv, and executes main.py.
# Log output → /home/upc/every_thing_claude/QlikHunter/hunter.log
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG="$SCRIPT_DIR/hunter.log"
VENV="$SCRIPT_DIR/venv/bin/python3"
ENV_FILE="$SCRIPT_DIR/.env"

echo "" >> "$LOG"
echo "════════════════════════════════════════" >> "$LOG"
echo "🚀 QlikHunter started at $(date '+%Y-%m-%d %H:%M:%S %Z')" >> "$LOG"
echo "════════════════════════════════════════" >> "$LOG"

# Load .env variables
if [ -f "$ENV_FILE" ]; then
    set -a
    # shellcheck disable=SC1090
    source <(grep -v '^#' "$ENV_FILE" | sed 's/^export //')
    set +a
fi

export PYTHONUNBUFFERED=1

cd "$SCRIPT_DIR"

"$VENV" main.py >> "$LOG" 2>&1

EXIT_CODE=$?
echo "────────────────────────────────────────" >> "$LOG"
echo "✅ Finished at $(date '+%Y-%m-%d %H:%M:%S %Z') (exit $EXIT_CODE)" >> "$LOG"

exit $EXIT_CODE
