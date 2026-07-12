#!/usr/bin/env python3
"""Minimal YOURDAO Telegram bot.

Loads secrets from environment, never from the repository.
Supports text, links, voice, and audio. Voice transcription runs locally through
the installed Whisper CLI when available.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


API_BASE = "https://api.telegram.org/bot{token}/{method}"
FILE_BASE = "https://api.telegram.org/file/bot{token}/{path}"


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


TOKEN = env("YOURDAO_BOT_TOKEN")
AGENTS_CHAT_ID = env("YOURDAO_AGENTS_CHAT_ID")
HASHTAG = os.environ.get("YOURDAO_BOT_HASHTAG", "#YOURDAO")
WHISPER_MODEL = os.environ.get("YOURDAO_WHISPER_MODEL", "base")
TASKS_DIR = Path(os.environ.get("YOURDAO_TASKS_DIR", "/Users/kirill/Documents/YOURDAO/tasks"))
TASKS_JSONL = TASKS_DIR / "yourdao_tasks.jsonl"
BACKLOG_MD = TASKS_DIR / "YOURDAO_BACKLOG.md"
STATE_DIR = Path(os.environ.get("YOURDAO_STATE_DIR", "/Users/kirill/Documents/YOURDAO/state"))
BOT_STATE_JSON = STATE_DIR / "bot_state.json"


def telegram(method: str, data: dict | None = None) -> dict:
    url = API_BASE.format(token=TOKEN, method=method)
    payload = urllib.parse.urlencode(data or {}).encode()
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, data=payload, timeout=60) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = exc
            log(f"telegram {method} failed attempt={attempt + 1}: {exc}")
            time.sleep(2 + attempt * 3)
    raise RuntimeError(f"Telegram API failed for {method}: {last_error}")


def log(message: str) -> None:
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}", flush=True)


def load_bot_state() -> dict:
    if not BOT_STATE_JSON.exists():
        return {}
    try:
        return json.loads(BOT_STATE_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def save_bot_state(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    BOT_STATE_JSON.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def send_message(chat_id: str, text: str) -> None:
    try:
        telegram("sendMessage", {"chat_id": chat_id, "text": text[:4000]})
    except Exception as exc:
        log(f"send_message failed chat={chat_id}: {exc}")


def bot_info() -> dict:
    return telegram("getMe").get("result", {})


def get_file_path(file_id: str) -> str:
    result = telegram("getFile", {"file_id": file_id})
    return result["result"]["file_path"]


def download_file(file_path: str, dest: Path) -> None:
    url = FILE_BASE.format(token=TOKEN, path=file_path)
    with urllib.request.urlopen(url, timeout=120) as response:
        dest.write_bytes(response.read())


def transcribe_audio(file_path: Path) -> str:
    whisper = shutil.which("whisper")
    if not whisper:
        return "Голосовое поймал, но на машине пока нет локального Whisper для расшифровки."

    with tempfile.TemporaryDirectory(prefix="yourdao-whisper-") as out:
        output_dir = Path(out)
        command = [
            whisper,
            str(file_path),
            "--model",
            WHISPER_MODEL,
            "--language",
            "Russian",
            "--output_format",
            "txt",
            "--output_dir",
            str(output_dir),
            "--fp16",
            "False",
        ]
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=900,
        )

        txt_files = sorted(output_dir.glob("*.txt"))
        if txt_files:
            text = txt_files[0].read_text(encoding="utf-8", errors="ignore").strip()
            if text:
                return text

        if result.returncode != 0:
            error = (result.stderr or result.stdout or "").strip()
            print(f"local whisper error: {error[:1000]}", file=sys.stderr)

    return "Голосовое поймал, но локальная расшифровка не смогла достать текст."


def classify(text: str) -> str:
    lower = text.lower()
    if "?" in text or any(word in lower for word in ["как", "почему", "зачем", "что делать"]):
        return "question"
    if any(word in lower for word in ["продукт", "клуб", "подпис", "мини апп", "mini app", "mvp"]):
        return "product"
    if any(word in lower for word in ["short", "reels", "youtube", "контент", "пост", "ролик"]):
        return "content"
    if any(word in lower for word in ["рынок", "конкур", "аудитор", "сегмент"]):
        return "market"
    if any(word in lower for word in ["лид", "клиент", "заявк", "продаж"]):
        return "lead"
    if any(word in lower for word in ["фидбек", "отзыв", "реакц"]):
        return "feedback"
    return "idea"


def clean_text(text: str, limit: int = 1200) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) > limit:
        clean = clean[:limit] + "..."
    return clean


def infer_priority(text: str, tag: str) -> str:
    lower = text.lower()
    if any(word in lower for word in ["срочно", "важно", "сегодня", "завтра", "клиент", "лид"]):
        return "high"
    if tag in {"product", "lead", "market"}:
        return "medium"
    return "normal"


def task_title(text: str, tag: str) -> str:
    clean = clean_text(text, 90)
    if not clean:
        return human_topic(tag).capitalize()
    return clean[0].upper() + clean[1:]


def sender_name(message: dict) -> str:
    sender = message.get("from") or {}
    parts = [sender.get("first_name"), sender.get("last_name")]
    name = " ".join(part for part in parts if part).strip()
    return name or sender.get("username") or "unknown"


def load_tasks() -> list[dict]:
    if not TASKS_JSONL.exists():
        return []
    tasks = []
    for line in TASKS_JSONL.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            tasks.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return tasks


def save_backlog(tasks: list[dict]) -> None:
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    open_tasks = [task for task in tasks if task.get("status") == "open"]
    lines = [
        "# YOURDAO Backlog",
        "",
        "Живой список того, что бот поймал из Telegram и превратил в задачи/идеи.",
        "",
        f"Открыто: {len(open_tasks)}",
        "",
    ]
    for task in open_tasks[-80:]:
        lines.extend(
            [
                f"## {task['id']} · {task['title']}",
                "",
                f"- Статус: {task['status']}",
                f"- Тип: {task['tag']}",
                f"- Приоритет: {task['priority']}",
                f"- Источник: {task['source']} · {task['sender']}",
                f"- Создано: {task['created_at']}",
                "",
                task["text"],
                "",
                f"Что это даёт: {human_meaning(task['tag'])}",
                "",
                f"Следующий шаг: {human_action(task['tag'])}",
                "",
            ]
        )
    BACKLOG_MD.write_text("\n".join(lines), encoding="utf-8")


def append_task(message: dict, text: str, source: str, tag: str) -> dict:
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    tasks = load_tasks()
    task = {
        "id": f"YD-{int(time.time())}-{message.get('message_id', 0)}",
        "status": "open",
        "tag": tag,
        "priority": infer_priority(text, tag),
        "title": task_title(text, tag),
        "text": clean_text(text, 2000),
        "source": source,
        "sender": sender_name(message),
        "chat_id": str((message.get("chat") or {}).get("id", "")),
        "message_id": message.get("message_id"),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S %z"),
    }
    with TASKS_JSONL.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(task, ensure_ascii=False) + "\n")
    tasks.append(task)
    save_backlog(tasks)
    return task


def format_task_list(limit: int = 7) -> str:
    tasks = [task for task in load_tasks() if task.get("status") == "open"]
    if not tasks:
        return f"{HASHTAG}\n\nПока в бэклоге пусто. Кидайте идеи, ссылки, голосовые или задачи, я буду складывать."
    recent = tasks[-limit:]
    lines = [f"{HASHTAG}", "", f"Свежие открытые задачи: {len(tasks)} всего.", ""]
    for task in recent:
        lines.append(f"{task['id']} · {human_topic(task['tag'])} · {task['priority']}")
        lines.append(task["title"])
        lines.append("")
    lines.append("Файл бэклога обновлён: tasks/YOURDAO_BACKLOG.md")
    return "\n".join(lines)


def format_digest() -> str:
    tasks = [task for task in load_tasks() if task.get("status") == "open"]
    counts: dict[str, int] = {}
    for task in tasks:
        counts[task["tag"]] = counts.get(task["tag"], 0) + 1
    top = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    lines = [f"{HASHTAG}", "", "Коротко по бэклогу YOURDAO:"]
    if not tasks:
        lines.append("Пока нет открытых задач.")
        return "\n".join(lines)
    lines.append(f"Открыто: {len(tasks)}.")
    if top:
        lines.append("Больше всего сейчас: " + ", ".join(f"{human_topic(tag)} — {count}" for tag, count in top[:5]) + ".")
    lines.append("")
    lines.append("Что это значит для нас:")
    lines.append("Уже можно не терять идеи из чата: они превращаются в рабочий список для контента, продуктов, ресерча и продаж.")
    lines.append("")
    lines.append("Ближайший шаг:")
    lines.append("Раз в день выбирать 3-5 задач из бэклога и отдавать их в работу: контент, продукт, ресерч или упаковка.")
    return "\n".join(lines)


def command_response(text: str) -> str | None:
    command = text.strip().split(maxsplit=1)[0].lower()
    if command in {"/tasks", "/backlog"}:
        return format_task_list()
    if command in {"/digest", "/status"}:
        return format_digest()
    if command in {"/help", "/start"}:
        return (
            f"{HASHTAG}\n\n"
            "Я ловлю идеи, ссылки, задачи и голосовые, превращаю их в понятные пункты бэклога и пишу, что это даёт YOURDAO.\n\n"
            "Команды:\n"
            "/tasks — свежие задачи\n"
            "/digest — короткая картина по бэклогу\n"
            "/help — что я умею"
        )
    return None


def human_topic(tag: str) -> str:
    topics = {
        "question": "вопрос для команды",
        "product": "продуктовая идея",
        "content": "контентный повод",
        "market": "наблюдение по рынку",
        "lead": "возможный лид или продажа",
        "feedback": "обратная связь",
        "idea": "идея или заметка",
    }
    return topics.get(tag, "идея или заметка")


def human_meaning(tag: str) -> str:
    meanings = {
        "question": "Это можно превратить в список вопросов для Михаила или в тему для короткого разбора.",
        "product": "Это может лечь в продуктовую карту YOURDAO: мини-апп, клуб, цифровой продукт или B2B-упаковку.",
        "content": "Из этого можно сделать пост, короткий ролик, тему для эфира или кусок будущего сценария.",
        "market": "Это помогает понять аудиторию, конкурентов и то, как говорить без ощущения инфобизнеса.",
        "lead": "Это стоит проверить отдельно: возможно, здесь есть клиент, партнёрство или спрос на услугу.",
        "feedback": "Это сигнал качества: что людям понятно, что цепляет, а что надо объяснять проще.",
        "idea": "Это можно сохранить в общий банк идей и позже связать с контентом или продуктом.",
    }
    return meanings.get(tag, meanings["idea"])


def human_action(tag: str) -> str:
    actions = {
        "question": "Собрать похожие вопросы и вынести их в следующий созвон или разбор.",
        "product": "Добавить в список гипотез и решить, проверяем ли это на живых людях в ближайшую неделю.",
        "content": "Отметить как кандидат для Shorts/Reels/Telegram и потом выбрать лучший формат.",
        "market": "Положить в ресерч и сравнить с тем, что уже видим по России и Telegram-рынку.",
        "lead": "Не терять: отдельно проверить контакт, контекст и возможное следующее касание.",
        "feedback": "Учесть в редактуре, упаковке и будущих сообщениях.",
        "idea": "Сохранить в бэклог идей и вернуться при сборке ближайшего контент-плана.",
    }
    return actions.get(tag, actions["idea"])


def summarize(text: str, source: str) -> str:
    tag = classify(text)
    clean = clean_text(text)
    source_label = "голосовое/аудио" if "voice" in source.lower() or "audio" in source.lower() else "сообщение"
    return (
        f"{HASHTAG}\n\n"
        f"Поймал {source_label}: {human_topic(tag)}.\n\n"
        f"Что там по сути:\n{clean}\n\n"
        f"Что это значит для нас:\n{human_meaning(tag)}\n\n"
        f"Что можно сделать дальше:\n{human_action(tag)}"
    )


def task_report(task: dict, source: str) -> str:
    source_label = "голосовое/аудио" if "voice" in source.lower() or "audio" in source.lower() else "сообщение"
    return (
        f"{HASHTAG}\n\n"
        f"Поймал {source_label} и занёс в бэклог: {human_topic(task['tag'])}.\n\n"
        f"Задача: {task['id']}\n"
        f"{task['title']}\n\n"
        f"Что это значит для нас:\n{human_meaning(task['tag'])}\n\n"
        f"Что можно сделать дальше:\n{human_action(task['tag'])}"
    )


def handle_message(message: dict) -> None:
    chat = message.get("chat", {})
    chat_id = str(chat.get("id"))
    source = "Telegram text"
    text = message.get("text") or message.get("caption") or ""
    if (message.get("from") or {}).get("is_bot") and chat_id == AGENTS_CHAT_ID:
        return

    voice = message.get("voice") or message.get("audio")
    if voice:
        source = "Telegram voice/audio"
        file_id = voice["file_id"]
        file_path = get_file_path(file_id)
        suffix = Path(file_path).suffix or ".ogg"
        with tempfile.TemporaryDirectory(prefix="yourdao-bot-") as tmp:
            local = Path(tmp) / f"voice{suffix}"
            download_file(file_path, local)
            text = transcribe_audio(local)

    if not text:
        text = "[non-text message received]"

    command = command_response(text)
    if command:
        send_message(chat_id, command)
        return

    tag = classify(text)
    task = append_task(message, text, source, tag)
    report = task_report(task, source)
    send_message(AGENTS_CHAT_ID, report)

    if chat_id != AGENTS_CHAT_ID:
        send_message(chat_id, f"{HASHTAG} принято. Занёс в бэклог как {task['id']} и отправил в AGENTS.")


def main() -> int:
    state = load_bot_state()
    offset = int(state.get("offset", 0))
    info = bot_info()
    privacy_warning = ""
    if info.get("can_read_all_group_messages") is False:
        privacy_warning = (
            "\n\nВажное ограничение: у Bot API включён privacy mode, поэтому обычные сообщения в группе бот видит не всегда. "
            "Для полного прослушивания нужен user-listener или выключить privacy через BotFather."
        )
    log(f"bot starting username=@{info.get('username')} offset={offset}")
    send_message(
        AGENTS_CHAT_ID,
        f"{HASHTAG}\n\nBot API слой на связи. Команды: /tasks, /digest, /help.{privacy_warning}",
    )
    while True:
        try:
            result = telegram(
                "getUpdates",
                {
                    "timeout": "30",
                    "offset": str(offset),
                    "allowed_updates": json.dumps(
                        ["message", "edited_message", "channel_post", "edited_channel_post"]
                    ),
                },
            )
            for update in result.get("result", []):
                offset = max(offset, update["update_id"] + 1)
                state["offset"] = offset
                save_bot_state(state)
                message = (
                    update.get("message")
                    or update.get("edited_message")
                    or update.get("channel_post")
                    or update.get("edited_channel_post")
                )
                if message:
                    chat = message.get("chat") or {}
                    log(f"update {update['update_id']} chat={chat.get('id')} message={message.get('message_id')}")
                    handle_message(message)
        except KeyboardInterrupt:
            return 0
        except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
            log(f"bot error: {exc}")
            time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main())
