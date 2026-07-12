#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/kirill/Documents/YOURDAO"
PRIVATE="/Users/kirill/Documents/Codex/.codex-private"
VENV="$PRIVATE/yourdao/venv/bin/python"

echo "$(date '+%Y-%m-%d %H:%M:%S') run_user_listener.sh starting"

set -a
source "$PRIVATE/telegram.env"
source "$PRIVATE/yourdao/telegram-bot.env"
set +a

cd "$ROOT"
echo "$(date '+%Y-%m-%d %H:%M:%S') run_user_listener.sh exec python"
exec "$VENV" bot/telegram_user_listener.py
