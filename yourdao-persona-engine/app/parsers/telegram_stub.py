from __future__ import annotations

from app.parsers.base import BaseParser, ParsedItem


class TelegramParser(BaseParser):
    source_type = "telegram"

    def parse(self, uri: str, text: str = "", meta: dict | None = None) -> list[ParsedItem]:
        # Full MTProto parsing is intentionally run outside the request path.
        # For MVP, accept an exported chat file/path or a manual channel URL as a source reference.
        return [
            ParsedItem(
                kind="telegram_ref",
                title=(meta or {}).get("title", uri or "Telegram source"),
                text=text,
                url=uri,
                meta=meta or {},
            )
        ]

