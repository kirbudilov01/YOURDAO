#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/kirill/Documents/YOURDAO"
PRIVATE="/Users/kirill/Documents/Codex/.codex-private"

echo "$(date '+%Y-%m-%d %H:%M:%S') run_bot_api.sh starting"

set -a
source "$PRIVATE/yourdao/telegram-bot.env"
set +a

cd "$ROOT"
echo "$(date '+%Y-%m-%d %H:%M:%S') run_bot_api.sh exec python"
exec python3 bot/yourdao_bot.py
