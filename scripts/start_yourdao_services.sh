#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/kirill/Documents/YOURDAO"
PRIVATE="/Users/kirill/Documents/Codex/.codex-private"
VENV="$PRIVATE/yourdao/venv/bin/python"

mkdir -p "$ROOT/logs" "$ROOT/state" "$ROOT/tasks"

set -a
source "$PRIVATE/yourdao/telegram-bot.env"
source "$PRIVATE/telegram.env"
set +a

stop_if_running() {
  local pid_file="$1"
  if [[ -f "$pid_file" ]]; then
    local pid
    pid="$(cat "$pid_file")"
    if [[ -n "$pid" ]] && ps -p "$pid" >/dev/null 2>&1; then
      kill "$pid" || true
      sleep 1
    fi
  fi
}

stop_if_running "$ROOT/logs/yourdao_bot.pid"
stop_if_running "$ROOT/logs/yourdao_user_listener.pid"

cd "$ROOT"

nohup python3 bot/yourdao_bot.py >> "$ROOT/logs/yourdao_bot.log" 2>&1 < /dev/null &
echo $! > "$ROOT/logs/yourdao_bot.pid"

nohup "$VENV" bot/telegram_user_listener.py >> "$ROOT/logs/yourdao_user_listener.log" 2>&1 < /dev/null &
echo $! > "$ROOT/logs/yourdao_user_listener.pid"

echo "Bot API pid: $(cat "$ROOT/logs/yourdao_bot.pid")"
echo "User listener pid: $(cat "$ROOT/logs/yourdao_user_listener.pid")"
