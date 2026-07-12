#!/usr/bin/env python3
"""Autonomous YOURDAO night worker.

Runs product/marketing/content work in phases and reports progress to AGENTS.
This is intentionally deterministic and local: no external LLM/API is required.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import yourdao_bot


ROOT = Path("/Users/kirill/Documents/YOURDAO")
PRIVATE_ARCHIVE = Path("/Users/kirill/Documents/Codex/.codex-private/mikhail-kosarev-downloads")
REPORTS_DIR = ROOT / "reports" / "night_shift"
STATE_PATH = ROOT / "state" / "night_worker_state.json"
INTERVAL_SECONDS = int(os.environ.get("YOURDAO_NIGHT_WORKER_INTERVAL_SECONDS", "1800"))


def now() -> datetime:
    return datetime.now().astimezone()


def stamp() -> str:
    return now().strftime("%Y-%m-%d %H:%M:%S %z")


def slug() -> str:
    return now().strftime("%Y%m%d_%H%M%S")


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def load_state() -> dict:
    return load_json(STATE_PATH)


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def write_report(name: str, content: str) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORTS_DIR / name
    path.write_text(content, encoding="utf-8")
    return path


def send(text: str) -> None:
    yourdao_bot.send_message(yourdao_bot.AGENTS_CHAT_ID, text)


def read_lines(path: Path, limit: int = 500) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8", errors="ignore").splitlines()[:limit]


def archive_snapshot() -> dict:
    return {
        "telegram_channel": load_json(
            PRIVATE_ARCHIVE / "МИХАИЛ ИСХОДНИКИ/телеграм канал полный/channel_summary.json"
        ),
        "download_summary": load_json(PRIVATE_ARCHIVE / "МИХАИЛ ПРОДАКШН/download_summary.json"),
        "instagram": load_json(PRIVATE_ARCHIVE / "МИХАИЛ ПРОДАКШН/Instagram Михаила/instagram_status_summary.json"),
        "direct_chat": load_json(
            PRIVATE_ARCHIVE
            / "МИХАИЛ ПРОДАКШН/Личный чат Михаил Косарев/linked_downloads/stage_status_summary.json"
        ),
        "fractal": load_json(
            PRIVATE_ARCHIVE
            / "МИХАИЛ ПРОДАКШН/УРОКИ ЙОР ДАО/ФрактALL чат Your DAO Bot/chat_summary.json"
        ),
        "link_summary": load_json(
            PRIVATE_ARCHIVE
            / "МИХАИЛ ПРОДАКШН/Личный чат Михаил Косарев/linked_downloads/link_classification_summary.json"
        ),
    }


def source_inventory() -> tuple[str, str]:
    data = archive_snapshot()
    channel = data["telegram_channel"]
    direct = data["direct_chat"]
    instagram = data["instagram"]
    summary = data["download_summary"]
    fractal = data["fractal"]

    content = f"""# Night Shift Source Inventory

Дата: {stamp()}

## Что у нас есть

- YouTube: {summary.get("youtube_mp4", "unknown")} видео.
- Telegram канал Михаила: {channel.get("messages", "unknown")} сообщений, {channel.get("counts", {}).get("video", 0)} видео, {channel.get("counts", {}).get("photo", 0)} фото, {channel.get("counts", {}).get("voice", 0)} голосовых.
- Личный чат: {direct.get("telegram_archive_size", "unknown")} архива, {direct.get("telegram_media", {}).get("videos", {}).get("files", 0)} видео, {direct.get("telegram_media", {}).get("voice", {}).get("files", 0)} голосовых, {direct.get("telegram_media", {}).get("documents", {}).get("files", 0)} документов.
- Instagram: {instagram.get("profile_posts_seen", 0)} постов/рилсов в индексе, {instagram.get("downloaded_mp4_count", 0)} видео скачано.
- ФрактALL / Your DAO Bot: {fractal.get("messages", 0)} сообщений.
- Ссылки из личного чата: {direct.get("links_unique_total", 0)} уникальные ссылки, из них {direct.get("mikhail_unique_links", 0)} от Михаила.

## Что это значит

Это уже не набор файлов. Это база для трех заводов:

1. Контент-завод: короткие видео, Telegram-посты, разборы, long-form.
2. Продуктовый завод: Product Desk, Content Factory, B2B Media Ops, Practice Library.
3. AI-операционный слой: бот, расшифровка голосовых, бэклог, дайджесты, анализ архива.

## Ночной вывод

Не надо ждать идеальной структуры архива. Можно уже производить первые гипотезы и тесты.
"""
    path = write_report(f"{slug()}_source_inventory.md", content)
    msg = f"""{yourdao_bot.HASHTAG}

Ночная смена начала работу.

Я не жду, пока кто-то вручную проверит задачи. Сам взял текущие вводные и собрал карту сырья:
YouTube, Telegram, личный чат, голосовые, Instagram, ФрактALL, ссылки и документы.

Что это даёт:
у нас уже есть база не для одного курса, а для контент-завода, продуктового завода и AI-операционного слоя.

Первый артефакт:
{path.relative_to(ROOT)}"""
    return msg, content


def product_hypotheses() -> tuple[str, str]:
    products = [
        ("YOURDAO Product Desk", "разбор идеи/голосового/ссылки в аудиторию, боль, оффер, MVP и контент-углы"),
        ("Content Factory for Experts", "превращение архива эксперта в темы, шортсы, посты и продуктовые гипотезы"),
        ("B2B AI Media Ops", "недельный пакет для компаний: архив -> карта тем -> 30 клипов -> 14 постов -> 3 продукта"),
        ("Mikhail Practice Library", "аккуратная библиотека практик/медитаций без медицинских обещаний"),
        ("AtlasRepo Launch Lab", "помощь технарям превращать репозиторий или демо в продуктовую страницу и контент"),
        ("want2view Signal Desk", "аналитика внимания: какие темы/ролики реально вызывают реакцию"),
        ("Trendvi Shorts Pipeline", "полуавтоматическая нарезка, сценарии и публикационный календарь"),
        ("YOURDAO Club", "закрытый ритм сборки: идеи, продукты, контент, обратная связь"),
    ]
    rows = []
    for i, (name, idea) in enumerate(products, 1):
        rows.append(
            f"""## {i}. {name}

Суть: {idea}.

Первый тест:
- найти 5 людей/кейсов;
- вручную сделать результат;
- показать до/после;
- спросить, за что они готовы платить;
- собрать 3 повторяющиеся боли.

Почему не инфобизнес:
мы продаём не обещание трансформации, а видимый артефакт: разбор, карту, клипы, посты, MVP-план или библиотеку.
"""
        )
    content = "# Product Hypotheses\n\n" + "\n".join(rows)
    path = write_report(f"{slug()}_product_hypotheses.md", content)
    msg = f"""{yourdao_bot.HASHTAG}

Ночная смена: родил первую продуктовую карту.

Главные направления, куда я бы шёл:
1. Product Desk.
2. Content Factory for Experts.
3. B2B AI Media Ops.
4. Mikhail Practice Library как аккуратный отдельный слой.
5. AtlasRepo / want2view / Trendvi как AI-продуктовая инфраструктура.

Что это значит:
мы не держимся за психологию. Мы строим систему, которая превращает опыт, архивы и AI в продукты и контент.

Артефакт:
{path.relative_to(ROOT)}"""
    return msg, content


def content_bank() -> tuple[str, str]:
    themes = [
        "У вас уже есть продукт, просто он лежит в голосовых",
        "Почему AI не заменяет автора, но вытаскивает структуру",
        "Как из одного эфира сделать 10 единиц контента",
        "Почему экспертам страшно продавать знания без кринжа",
        "Что такое архив смыслов и зачем он нужен",
        "Как понять, что из идеи может стать продуктом",
        "Почему Telegram сейчас лучше лендинга для раннего теста",
        "Как не выглядеть инфоцыганом, если ты продаёшь опыт",
        "Product Desk: разбор идеи за 15 минут",
        "Как мы собираем YOURDAO из архива Михаила",
        "Что делать, если у тебя 100 видео и нет системы",
        "Почему клуб должен продавать ритм, а не статус",
        "Как AI-бот становится продюсером, а не игрушкой",
        "Чем контент-завод отличается от SMM",
        "Как проверить спрос без большого запуска",
        "Почему личный бренд начинается с языка, а не с дизайна",
        "Как извлечь продукт из переписки",
        "Что можно делать с голосовыми заметками",
        "Где проходит граница между практикой и обещанием лечения",
        "Почему mini app надо начинать с ручного процесса",
    ]
    hooks = []
    for i, theme in enumerate(themes, 1):
        hooks.append(
            {
                "id": i,
                "theme": theme,
                "short_hook": f"Большинство думает, что им нужен контент. На самом деле им нужна система: {theme.lower()}.",
                "telegram_angle": f"Разобрать на примере Михаила: где в архиве лежит тема '{theme}'.",
                "product_link": random.choice(["Product Desk", "Content Factory", "B2B AI Media Ops", "YOURDAO Club"]),
            }
        )

    md = ["# Content Bank", "", f"Дата: {stamp()}", ""]
    csv_path = REPORTS_DIR / f"{slug()}_content_bank.csv"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["id", "theme", "short_hook", "telegram_angle", "product_link"])
        writer.writeheader()
        writer.writerows(hooks)
    for item in hooks:
        md.append(f"## {item['id']}. {item['theme']}")
        md.append("")
        md.append(f"Shorts hook: {item['short_hook']}")
        md.append("")
        md.append(f"Telegram: {item['telegram_angle']}")
        md.append("")
        md.append(f"Продуктовая связка: {item['product_link']}")
        md.append("")
    path = write_report(f"{slug()}_content_bank.md", "\n".join(md))
    msg = f"""{yourdao_bot.HASHTAG}

Ночная смена: собрал первый банк тем для контент-завода.

Не “психология Михаила”, а шире:
архивы, голосовые, AI, продукты, честная упаковка опыта, mini app, контент-завод.

Что можно делать уже завтра:
- выбрать 5 тем;
- найти под них куски из видео/голосовых;
- сделать 5 Shorts и 5 Telegram-постов;
- привязать каждый пост к Product Desk или Content Factory.

Артефакты:
{path.relative_to(ROOT)}
{csv_path.relative_to(ROOT)}"""
    return msg, "\n".join(md)


def sprint_plan() -> tuple[str, str]:
    content = f"""# First 7-Day Execution Sprint

Дата: {stamp()}

## Цель

За 7 дней не "подумать", а получить первые видимые артефакты и сигналы спроса.

## День 1

- Выбрать 10 сильных исходников Михаила.
- Сформировать 5 гипотез продукта.
- Опубликовать первый пост: "мы собираем продукт из реального архива".

## День 2

- Сделать 5 Shorts hooks.
- Провести 3 ручных Product Desk разбора.
- Спросить у людей, что им было бы полезно получить за деньги.

## День 3

- Собрать первую карту Content Factory.
- Сделать 3 Telegram-поста из архива.
- Подготовить оффер B2B AI Media Ops.

## День 4

- Написать mini app flow для Product Desk.
- Собрать список первых 20 пользователей.
- Подготовить форму заявки.

## День 5

- Запустить ручной MVP Product Desk.
- Показать один before/after кейс.
- Отдельно проверить Practice Library Михаила на маленькой группе.

## День 6

- Собрать первые реакции.
- Разделить темы на: контент, продукт, B2B, клуб.
- Сделать 1 long-form outline.

## День 7

- Решить, что масштабируем:
  1. Product Desk;
  2. Content Factory;
  3. B2B AI Media Ops;
  4. Practice Library;
  5. Club.

## Правило

Если за неделю нет диалогов и заявок, не расширяем продукт. Меняем формулировки и аудиторию.
"""
    path = write_report(f"{slug()}_7_day_sprint.md", content)
    msg = f"""{yourdao_bot.HASHTAG}

Ночная смена: собрал 7-дневный план действий.

Главная мысль:
не надо ждать “идеальный продукт”. Надо за неделю получить артефакты и реакции:
5 Shorts, 5 постов, 3 Product Desk разбора, 1 B2B оффер, 1 mini app flow.

Что это даёт:
через неделю будет понятно, где живой спрос, а где просто красивая идея.

Артефакт:
{path.relative_to(ROOT)}"""
    return msg, content


def mini_app_spec() -> tuple[str, str]:
    content = f"""# YOURDAO Product Desk Mini App Spec

Дата: {stamp()}

## Обещание продукта

Кидаешь идею, голосовое, ссылку или текст. Получаешь ясный разбор:

- что это;
- кому это нужно;
- какая боль;
- какой первый оффер;
- что проверить за 7 дней;
- какие 10 контент-углов;
- какие риски;
- что сделать следующим шагом.

## MVP без разработки

1. Telegram-форма или бот-команда.
2. Человек отправляет идею.
3. Ночная/операционная смена делает разбор вручную.
4. Результат отдаётся в Telegram.
5. Повторяющиеся блоки превращаются в mini app.

## Экраны mini app

1. Input: идея/голосовое/ссылка.
2. Clarify: 3 вопроса, если данных мало.
3. Output: продуктовая карточка.
4. Content: 10 тем и 5 hooks.
5. Sprint: план на 7 дней.
6. Save: отправить себе, в канал, в AGENTS.

## Что продавать

- Быстрый разбор: 990-2990 руб.
- Глубокий разбор: 10-30 тыс. руб.
- Пакет Content Factory: 50-150 тыс. руб.
- B2B AI Media Ops: от 150 тыс. руб. за пилот.
"""
    path = write_report(f"{slug()}_product_desk_mini_app_spec.md", content)
    msg = f"""{yourdao_bot.HASHTAG}

Ночная смена: оформил Product Desk как mini app / ручной MVP.

Фокус:
сначала не кодим большой продукт, а вручную доказываем механику: человек кидает идею/голосовое/ссылку, мы возвращаем понятный продуктовый разбор и план на 7 дней.

Почему это важно:
это может стать входом во всё: клуб, Content Factory, B2B, Михаил, AtlasRepo, want2view, Trendvi.

Артефакт:
{path.relative_to(ROOT)}"""
    return msg, content


def morning_report() -> tuple[str, str]:
    files = sorted(REPORTS_DIR.glob("*.md"))[-10:]
    content = "# Night Shift Morning Report\n\n"
    content += f"Дата: {stamp()}\n\n"
    content += "## Что сделано\n\n"
    for path in files:
        content += f"- {path.relative_to(ROOT)}\n"
    content += """

## Главный вывод

YOURDAO надо вести как AI/product/content лабораторию. Михаил - первый богатый кейс и источник живого материала, но не единственная тема и не узкая ниша.

## Куда идти

1. Product Desk.
2. Content Factory for Experts.
3. B2B AI Media Ops.
4. Practice Library Михаила как аккуратный цифровой слой.
5. Club только после первых сигналов доверия.

## Что делать утром

- Выбрать 5 тем из content bank.
- Выбрать 3 исходника Михаила под эти темы.
- Провести 3 ручных Product Desk разбора.
- Написать 1 пост о процессе сборки YOURDAO.
- Подготовить B2B оффер на 7 дней.
"""
    path = write_report(f"{slug()}_morning_report.md", content)
    msg = f"""{yourdao_bot.HASHTAG}

Ночная смена: собрал утренний отчёт.

Главное:
YOURDAO надо вести не как психологический проект, а как AI/product/content лабораторию. Михаил — первый сильный кейс и источник материала, но продуктовая рамка шире.

Утром я бы делал:
1. 5 тем из content bank.
2. 3 исходника Михаила под эти темы.
3. 3 ручных Product Desk разбора.
4. 1 пост о процессе сборки.
5. 1 B2B оффер “архив -> контент -> продукты”.

Отчёт:
{path.relative_to(ROOT)}"""
    return msg, content


PHASES = [
    ("source_inventory", source_inventory),
    ("product_hypotheses", product_hypotheses),
    ("content_bank", content_bank),
    ("sprint_plan", sprint_plan),
    ("mini_app_spec", mini_app_spec),
    ("morning_report", morning_report),
]


def next_deadline() -> datetime:
    current = now()
    morning = current.replace(hour=9, minute=30, second=0, microsecond=0)
    if current >= morning:
        morning += timedelta(days=1)
    return morning


def run_phase(state: dict) -> None:
    index = int(state.get("phase_index", 0)) % len(PHASES)
    phase_name, phase_fn = PHASES[index]
    msg, _ = phase_fn()
    send(msg)
    state["phase_index"] = index + 1
    state["last_phase"] = phase_name
    state["last_phase_at"] = stamp()
    save_state(state)
    yourdao_bot.log(f"night-worker phase={phase_name}")


def run(once: bool = False) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    state = load_state()
    deadline = next_deadline()
    send(
        f"""{yourdao_bot.HASHTAG}

Запускаю ночную смену YOURDAO.

Я не буду ждать ручной проверки тасок. Сам иду по фазам: сырьё -> продукты -> контент-завод -> mini app -> спринт -> утренний отчёт.

Буду отчитываться сюда по мере готовности артефактов. Плановый горизонт: до {deadline.strftime("%H:%M")}."""
    )
    while True:
        run_phase(state)
        if once:
            return
        if now() >= deadline:
            send(f"{yourdao_bot.HASHTAG}\n\nНочная смена завершена. Основные артефакты лежат в reports/night_shift.")
            return
        time.sleep(INTERVAL_SECONDS)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Run one phase and exit")
    args = parser.parse_args()
    run(once=args.once)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
