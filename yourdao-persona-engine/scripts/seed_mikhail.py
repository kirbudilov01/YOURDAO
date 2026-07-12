from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.entities import AnalysisJob, DigitalProfile, OnboardingAnswer, Profile, Source, SourceItem


ROOT = Path("/Users/kirill/Documents/YOURDAO")
ARCHIVE = Path("/Users/kirill/Documents/Codex/.codex-private/mikhail-kosarev-downloads")
DRIVE = Path("/Users/kirill/Library/CloudStorage/GoogleDrive-budilov02ke@gmail.com/My Drive")
MIKHAIL_SOURCES = DRIVE / "МИХАИЛ ИСХОДНИКИ"
MIKHAIL_PRODUCTION = DRIVE / "МИХАИЛ ПРОДАКШН"


def add_source(db, profile_id: int, type_: str, label: str, uri: str, text: str, meta: dict | None = None) -> None:
    source = Source(profile_id=profile_id, type=type_, label=label, uri=uri, status="parsed", meta_json=json.dumps(meta or {}, ensure_ascii=False))
    db.add(source)
    db.commit()
    db.refresh(source)
    db.add(SourceItem(source_id=source.id, kind=f"{type_}_summary", title=label, text=text, url=uri, meta_json=json.dumps(meta or {}, ensure_ascii=False)))
    db.commit()


def read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def read_text_slice(path: Path, max_chars: int = 40_000) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]


def compact_file_index(root: Path, max_files: int = 220) -> str:
    if not root.exists():
        return ""
    lines: list[str] = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rel = path.relative_to(root)
            suffix = path.suffix.lower()
            if suffix in {".mp4", ".mov", ".mkv", ".webm", ".ogg", ".mp3", ".m4a", ".vtt", ".json", ".pdf", ".jpg", ".jpeg", ".png", ".md", ".csv"}:
                lines.append(str(rel))
        if len(lines) >= max_files:
            break
    return "\n".join(lines)


def youtube_metadata_text(root: Path, max_files: int = 40) -> str:
    if not root.exists():
        return ""
    chunks: list[str] = []
    for path in sorted(root.glob("*.info.json"))[:max_files]:
        data = read_json(path)
        if not data:
            continue
        title = data.get("title") or path.stem
        description = (data.get("description") or "")[:1200]
        upload_date = data.get("upload_date") or ""
        chunks.append(f"{upload_date} | {title}\n{description}")
    return "\n\n".join(chunks)


def latest_reports_text() -> str:
    paths = [
        ROOT / "docs/YOURDAO_BIG_RESEARCH_AND_PRODUCT_MAP.md",
        ROOT / "docs/YOURDAO_CONTENT_LAB_PLAN.md",
        ROOT / "reports/night_shift/20260709_094106_morning_report.md",
        ROOT / "reports/night_shift/20260709_091606_product_desk_mini_app_spec.md",
        ROOT / "reports/night_shift/20260709_080103_product_hypotheses.md",
        ROOT / "reports/night_shift/20260709_082604_content_bank.md",
    ]
    return "\n\n---\n\n".join(read_text_slice(path, 25_000) for path in paths if path.exists())


def clear_previous_seed(db, profile_id: int) -> None:
    source_ids = [row[0] for row in db.query(Source.id).filter(Source.profile_id == profile_id).all()]
    if source_ids:
        db.query(SourceItem).filter(SourceItem.source_id.in_(source_ids)).delete(synchronize_session=False)
        db.query(Source).filter(Source.profile_id == profile_id).delete(synchronize_session=False)
    db.query(DigitalProfile).filter(DigitalProfile.profile_id == profile_id).delete(synchronize_session=False)
    db.query(AnalysisJob).filter(AnalysisJob.profile_id == profile_id).delete(synchronize_session=False)
    db.query(OnboardingAnswer).filter(OnboardingAnswer.profile_id == profile_id).delete(synchronize_session=False)
    db.commit()


def main() -> None:
    init_db()
    db = SessionLocal()
    profile = db.query(Profile).filter(Profile.name == "Михаил Косарев").first()
    if not profile:
        profile = Profile(
            name="Михаил Косарев",
            description="Первый кейс оцифровки человека: Telegram, YouTube, Instagram, голосовые, практики, ссылки и продуктовые идеи.",
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    clear_previous_seed(db, profile.id)

    summaries = [
        ("telegram", "Telegram канал @aimikeko summary", MIKHAIL_SOURCES / "телеграм канал полный/channel_summary.json"),
        ("telegram", "Telegram канал @aimikeko full slice", MIKHAIL_SOURCES / "телеграм канал полный/channel_full.md"),
        ("instagram", "Instagram @mikekosarev", MIKHAIL_PRODUCTION / "Instagram Михаила/instagram_status_summary.json"),
        ("manual", "Личный чат и ссылки", MIKHAIL_PRODUCTION / "Личный чат Михаил Косарев/linked_downloads/stage_status_summary.json"),
        ("manual", "ФрактALL / Your DAO Bot", MIKHAIL_PRODUCTION / "УРОКИ ЙОР ДАО/ФрактALL чат Your DAO Bot/chat_summary.json"),
    ]
    for type_, label, path in summaries:
        if path.suffix == ".json":
            data = read_json(path)
            if data:
                add_source(db, profile.id, type_, label, str(path), json.dumps(data, ensure_ascii=False, indent=2), {"seed": True})
        else:
            text = read_text_slice(path)
            if text:
                add_source(db, profile.id, type_, label, str(path), text, {"seed": True})

    youtube_text = youtube_metadata_text(MIKHAIL_SOURCES / "ютюб канал")
    if youtube_text:
        add_source(db, profile.id, "youtube", "YouTube metadata and descriptions", str(MIKHAIL_SOURCES / "ютюб канал"), youtube_text, {"seed": True})

    file_index = compact_file_index(MIKHAIL_SOURCES) + "\n\n" + compact_file_index(MIKHAIL_PRODUCTION)
    if file_index.strip():
        add_source(db, profile.id, "file", "Drive media file index", str(DRIVE), file_index, {"seed": True})

    reports_text = latest_reports_text()
    if reports_text:
        add_source(db, profile.id, "manual", "YOURDAO research reports", str(ROOT / "docs"), reports_text, {"seed": True})

    manual_text = """
    Михаил как первый proof-of-concept: из видео, голосовых, Telegram, Instagram, практик и ссылок собирается цифровой профиль.
    Главные направления: Product Desk, Content Factory for Experts, B2B AI Media Ops, Practice Library, YOURDAO Club.
    Риск: не превращать в инфоцыганство и не сужать до психологии.
    """
    add_source(db, profile.id, "manual", "Продюсерская рамка", "seed://mikhail/producer-frame", manual_text, {"seed": True})
    print({"profile_id": profile.id, "name": profile.name})
    db.close()


if __name__ == "__main__":
    main()
