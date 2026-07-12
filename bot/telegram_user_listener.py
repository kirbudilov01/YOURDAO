#!/usr/bin/env python3
"""YOURDAO Telegram user listener.

Reads the AGENTS chat through a local MTProto user session and uses the bot
module to create backlog tasks and send human replies. Session and API secrets
must live outside the repository.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

from telethon import TelegramClient, events

import yourdao_bot


PRIVATE_ROOT = Path("/Users/kirill/Documents/Codex/.codex-private")
DEFAULT_SOURCE_SESSION = PRIVATE_ROOT / "telegram-sessions/budilov-papa-codex.session"
DEFAULT_SESSION = PRIVATE_ROOT / "telegram-sessions/yourdao-listener.session"
AGENTS_CHAT_ID = int(yourdao_bot.AGENTS_CHAT_ID)
AGENTS_CHAT_ID_ABS = abs(AGENTS_CHAT_ID)
STATE_JSON = Path(os.environ.get("YOURDAO_USER_LISTENER_STATE", "/Users/kirill/Documents/YOURDAO/state/user_listener_state.json"))
POLL_SECONDS = int(os.environ.get("YOURDAO_USER_LISTENER_POLL_SECONDS", "5"))
IN_MEMORY_PROCESSED: set[int] = set()


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def ensure_session() -> Path:
    session = Path(os.environ.get("YOURDAO_TELEGRAM_SESSION", str(DEFAULT_SESSION)))
    source = Path(os.environ.get("YOURDAO_TELEGRAM_SOURCE_SESSION", str(DEFAULT_SOURCE_SESSION)))
    if not session.exists() and source.exists():
        session.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, session)
    return session


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_state() -> dict:
    if not STATE_JSON.exists():
        return {}
    try:
        return json.loads(STATE_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def save_state(state: dict) -> None:
    STATE_JSON.parent.mkdir(parents=True, exist_ok=True)
    STATE_JSON.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def message_dict(message_id: int, sender: object, text: str) -> dict:
    first_name = getattr(sender, "first_name", None) or ""
    last_name = getattr(sender, "last_name", None) or ""
    username = getattr(sender, "username", None) or ""
    return {
        "message_id": message_id,
        "chat": {"id": AGENTS_CHAT_ID},
        "from": {
            "id": getattr(sender, "id", None),
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
            "is_bot": bool(getattr(sender, "bot", False)),
        },
        "text": text,
    }


async def transcribe_voice(event: events.NewMessage.Event) -> str:
    with tempfile.TemporaryDirectory(prefix="yourdao-user-listener-") as tmp:
        path = await event.message.download_media(file=tmp)
        if not path:
            return "Голосовое поймал, но Telegram не отдал файл для расшифровки."
        return yourdao_bot.transcribe_audio(Path(path))


async def process_text(message_id: int, sender: object, text: str, source: str) -> None:
    if message_id in IN_MEMORY_PROCESSED:
        return
    state = load_state()
    processed_ids = set(state.get("processed_message_ids", []))
    if message_id in processed_ids:
        return
    IN_MEMORY_PROCESSED.add(message_id)

    if bool(getattr(sender, "bot", False)):
        return
    if not normalize_text(text):
        return
    if text.strip().startswith("/"):
        return

    msg = message_dict(message_id, sender, text)
    tag = yourdao_bot.classify(text)
    task = yourdao_bot.append_task(msg, text, source, tag)
    report = yourdao_bot.task_report(task, source)
    yourdao_bot.send_message(str(AGENTS_CHAT_ID), report)
    processed_ids.add(message_id)
    state["processed_message_ids"] = sorted(processed_ids)[-500:]
    state["last_message_id"] = max(int(state.get("last_message_id", 0)), message_id)
    save_state(state)
    yourdao_bot.log(f"user-listener captured message={message_id} task={task['id']}")


async def handle_event(event: events.NewMessage.Event) -> None:
    if abs(int(event.chat_id or 0)) != AGENTS_CHAT_ID_ABS:
        return

    sender = await event.get_sender()
    if bool(getattr(sender, "bot", False)):
        return

    text = event.raw_text or ""
    source = "Telegram user-listener text"
    if not text and event.message.voice:
        source = "Telegram user-listener voice/audio"
        text = await transcribe_voice(event)
    if not normalize_text(text):
        return
    if text.strip().startswith("/"):
        return

    command = yourdao_bot.command_response(text)
    if command:
        yourdao_bot.send_message(str(AGENTS_CHAT_ID), command)
        return

    await process_text(event.message.id, sender, text, source)


async def poll_loop(client: TelegramClient, entity: object) -> None:
    state = load_state()
    if "last_message_id" not in state:
        latest = await client.get_messages(entity, limit=1)
        if latest:
            state["last_message_id"] = latest[0].id
            save_state(state)
            yourdao_bot.log(f"user-listener initialized last_message_id={latest[0].id}")

    while True:
        try:
            last_id = int(state.get("last_message_id", 0))
            messages = await client.get_messages(entity, limit=30)
            new_messages = [message for message in messages if message.id > last_id]
            for message in sorted(new_messages, key=lambda item: item.id):
                sender = await message.get_sender()
                text = message.raw_text or ""
                if not text and message.voice:
                    with tempfile.TemporaryDirectory(prefix="yourdao-user-listener-poll-") as tmp:
                        path = await message.download_media(file=tmp)
                        text = yourdao_bot.transcribe_audio(Path(path)) if path else ""
                await process_text(message.id, sender, text, "Telegram user-listener poll")
                state["last_message_id"] = max(int(state.get("last_message_id", 0)), message.id)
                save_state(state)
        except Exception as exc:
            yourdao_bot.log(f"user-listener poll error: {exc}")
        await asyncio.sleep(POLL_SECONDS)


async def main() -> None:
    api_id = int(env("TELEGRAM_API_ID"))
    api_hash = env("TELEGRAM_API_HASH")
    session = ensure_session()
    client = TelegramClient(str(session.with_suffix("")), api_id, api_hash)
    await client.start()
    me = await client.get_me()
    entity = await client.get_entity(AGENTS_CHAT_ID)
    yourdao_bot.log(
        f"user-listener starting as @{getattr(me, 'username', None)} chat={AGENTS_CHAT_ID} entity={getattr(entity, 'id', None)}"
    )
    yourdao_bot.send_message(
        str(AGENTS_CHAT_ID),
        f"{yourdao_bot.HASHTAG}\n\nUser-listener слой на связи. Теперь я читаю обычные сообщения чата через Telegram-сессию и превращаю их в задачи/идеи для YOURDAO.",
    )

    @client.on(events.NewMessage())
    async def on_message(event: events.NewMessage.Event) -> None:
        try:
            await handle_event(event)
        except Exception as exc:
            yourdao_bot.log(f"user-listener error: {exc}")

    poll_task = asyncio.create_task(poll_loop(client, entity))
    await client.run_until_disconnected()
    poll_task.cancel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
    except Exception as exc:
        yourdao_bot.log(f"user-listener fatal: {exc}")
        time.sleep(2)
        raise
