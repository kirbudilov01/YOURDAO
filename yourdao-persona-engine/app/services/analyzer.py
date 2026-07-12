from __future__ import annotations

import json
import re
import threading
import time
from collections import Counter
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.entities import AnalysisJob, DigitalProfile, Profile, Source, SourceItem


DAO_DIRECTIONS = [
    {
        "key": "wood",
        "title": "Рост",
        "meaning": "живые темы, энергия развития, новые ветки продукта",
        "visual": "зелёная ветвь / карта роста",
    },
    {
        "key": "fire",
        "title": "Проявление",
        "meaning": "контент, сцена, голос, видео, публичные форматы",
        "visual": "огонь / экран эфира",
    },
    {
        "key": "water",
        "title": "Глубина",
        "meaning": "практики, личная философия, медитации, внутренние смыслы",
        "visual": "вода / архив памяти",
    },
    {
        "key": "metal",
        "title": "Форма",
        "meaning": "офферы, продукты, сервисы, структура, деньги без кринжа",
        "visual": "металл / собранный инструмент",
    },
]


STOPWORDS = {
    "это", "как", "что", "или", "для", "при", "если", "надо", "нужно", "можно", "будет", "есть",
    "the", "and", "with", "you", "your", "this", "that", "from",
    "media", "photos", "documents", "downloads", "json", "http", "https", "full", "video",
    "канал", "полный", "ссылка", "telegram", "instagram",
}


def normalize_words(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9]{4,}", text.lower())
    return [word for word in words if word not in STOPWORDS]


def item_texts(db: Session, profile_id: int) -> list[SourceItem]:
    return (
        db.query(SourceItem)
        .join(Source, Source.id == SourceItem.source_id)
        .filter(Source.profile_id == profile_id)
        .order_by(SourceItem.id.desc())
        .limit(500)
        .all()
    )


def build_identity(profile: Profile, items: list[SourceItem]) -> dict[str, Any]:
    all_text = "\n".join(item.text or item.title for item in items)
    counts = Counter(normalize_words(all_text))
    top_terms = [term for term, _ in counts.most_common(30)]
    source_kinds = Counter(item.kind for item in items)
    themes = infer_themes(top_terms, all_text)
    return {
        "name": profile.name,
        "description": profile.description,
        "summary": (
            f"{profile.name} оцифрован как набор тем, языка, источников и потенциальных продуктов. "
            "Профиль пока строится из загруженных источников и уточняется через onboarding."
        ),
        "top_terms": top_terms,
        "themes": themes,
        "voice": infer_voice(all_text),
        "source_kinds": dict(source_kinds),
        "dao_map": DAO_DIRECTIONS,
    }


def infer_themes(top_terms: list[str], text: str) -> list[dict[str, str]]:
    raw = [
        ("AI и сборка", ["ai", "ии", "нейро", "бот", "agent", "агент"]),
        ("Контент и медиа", ["контент", "short", "reels", "youtube", "видео", "эфир"]),
        ("Продукты и упаковка", ["продукт", "оффер", "сервис", "mini", "app", "курс"]),
        ("Практики и глубина", ["медита", "практи", "псих", "состоя", "вниман"]),
        ("Бизнес и рынок", ["рынок", "клиент", "продаж", "аудитор", "деньги"]),
    ]
    lower = text.lower()
    themes = []
    for title, markers in raw:
        score = sum(lower.count(marker) for marker in markers)
        if score:
            themes.append({"title": title, "signal": f"{score} совпадений в источниках"})
    for term in top_terms[:6]:
        if not any(term in theme["title"].lower() for theme in themes):
            themes.append({"title": term.capitalize(), "signal": "частотная тема"})
    return themes[:10]


def infer_voice(text: str) -> dict[str, str]:
    lower = text.lower()
    if any(word in lower for word in ["медита", "практи", "вниман"]):
        tone = "спокойный, наблюдательный, практический"
    elif any(word in lower for word in ["продукт", "рынок", "клиент"]):
        tone = "предпринимательский, прикладной, аналитичный"
    else:
        tone = "живой, размышляющий, разговорный"
    return {
        "tone": tone,
        "risk": "не превращать человека в гуру; сохранять живой язык и проверяемые артефакты",
    }


def build_opportunities(identity: dict[str, Any]) -> list[dict[str, Any]]:
    name = identity["name"]
    return [
        {
            "title": "Цифровой профиль",
            "description": f"Собрать карту тем, языка и источников {name}; использовать как основу продукта.",
            "format": "web-report / mini app section",
            "dao_direction": "water",
        },
        {
            "title": "Контент-завод",
            "description": "Превращать эфиры, голосовые и посты в Shorts, Telegram-посты и long-form разборы.",
            "format": "service + production dashboard",
            "dao_direction": "fire",
        },
        {
            "title": "Product Desk",
            "description": "Из мыслей и материалов человека собирать продуктовые гипотезы, аудитории и первые тесты.",
            "format": "Telegram mini app",
            "dao_direction": "metal",
        },
        {
            "title": "Practice / Course Layer",
            "description": "Аккуратно упаковать практики, уроки или курс как модуль внутри цифрового профиля.",
            "format": "library / guided track",
            "dao_direction": "wood",
        },
    ]


def build_offers(identity: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "title": "Оцифровка человека за 7 дней",
            "price_hypothesis": "30-150 тыс. руб. за пилот",
            "promise": "карта личности, темы, контент-завод, продуктовая линейка и первые офферы",
            "first_step": "взять 3 пилотных эксперта и сделать вручную",
        },
        {
            "title": "Product Desk разбор",
            "price_hypothesis": "990-2990 руб. fast / 10-30 тыс. руб. deep",
            "promise": "разбор идеи, аудитория, боль, MVP, 10 контент-углов, план на 7 дней",
            "first_step": "запустить Telegram форму и обработать первые 20 заявок",
        },
        {
            "title": "Content Factory for Experts",
            "price_hypothesis": "50-150 тыс. руб.",
            "promise": "из архива эксперта: 30 клипов, 14 постов, 3 продуктовые гипотезы",
            "first_step": "показать кейс на Михаиле",
        },
    ]


def build_source_map(items: list[SourceItem]) -> dict[str, Any]:
    examples = []
    for item in items[:20]:
        examples.append({"kind": item.kind, "title": item.title, "url": item.url})
    return {"items_count": len(items), "examples": examples}


def upsert_digital_profile(db: Session, profile_id: int, payload: dict[str, Any]) -> DigitalProfile:
    existing = db.query(DigitalProfile).filter(DigitalProfile.profile_id == profile_id).first()
    if not existing:
        existing = DigitalProfile(profile_id=profile_id)
        db.add(existing)
    existing.identity_json = json.dumps(payload["identity"], ensure_ascii=False)
    existing.opportunities_json = json.dumps(payload["opportunities"], ensure_ascii=False)
    existing.offers_json = json.dumps(payload["offers"], ensure_ascii=False)
    existing.source_map_json = json.dumps(payload["source_map"], ensure_ascii=False)
    existing.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(existing)
    return existing


def run_analysis_job(job_id: int, session_factory) -> None:
    db: Session = session_factory()
    try:
        job = db.get(AnalysisJob, job_id)
        if not job:
            return
        profile = db.get(Profile, job.profile_id)
        stages = [
            (0.15, "Собираю источники"),
            (0.30, "Выделяю повторяющиеся темы"),
            (0.50, "Собираю цифровой профиль"),
            (0.70, "Ищу идеи и возможности"),
            (0.90, "Формирую конкретные предложения"),
            (1.00, "Готово"),
        ]
        items = item_texts(db, job.profile_id)
        for progress, stage in stages[:-1]:
            job.status = "running"
            job.progress = progress
            job.stage = stage
            job.updated_at = datetime.utcnow()
            db.commit()
            time.sleep(1.2)
        identity = build_identity(profile, items)
        payload = {
            "identity": identity,
            "opportunities": build_opportunities(identity),
            "offers": build_offers(identity),
            "source_map": build_source_map(items),
        }
        upsert_digital_profile(db, job.profile_id, payload)
        job.status = "completed"
        job.progress = 1.0
        job.stage = "Готово"
        job.result_json = json.dumps(payload, ensure_ascii=False)
        job.updated_at = datetime.utcnow()
        if profile:
            profile.status = "analyzed"
            profile.updated_at = datetime.utcnow()
        db.commit()
    except Exception as exc:
        job = db.get(AnalysisJob, job_id)
        if job:
            job.status = "failed"
            job.error = str(exc)
            job.updated_at = datetime.utcnow()
            db.commit()
    finally:
        db.close()


def start_background_analysis(job_id: int, session_factory) -> None:
    thread = threading.Thread(target=run_analysis_job, args=(job_id, session_factory), daemon=True)
    thread.start()
