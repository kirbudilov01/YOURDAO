from __future__ import annotations

from app.parsers.base import BaseParser
from app.parsers.file import FileParser
from app.parsers.instagram_apify import InstagramApifyParser
from app.parsers.manual import ManualParser
from app.parsers.telegram_stub import TelegramParser
from app.parsers.website import WebsiteParser
from app.parsers.youtube import YouTubeParser


PARSERS: dict[str, BaseParser] = {
    "manual": ManualParser(),
    "website": WebsiteParser(),
    "file": FileParser(),
    "youtube": YouTubeParser(),
    "instagram": InstagramApifyParser(),
    "telegram": TelegramParser(),
}

