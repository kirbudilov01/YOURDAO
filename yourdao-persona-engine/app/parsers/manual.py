from __future__ import annotations

from app.parsers.base import BaseParser, ParsedItem


class ManualParser(BaseParser):
    source_type = "manual"

    def parse(self, uri: str, text: str = "", meta: dict | None = None) -> list[ParsedItem]:
        return [
            ParsedItem(
                kind="manual_note",
                title=(meta or {}).get("title", "Manual input"),
                text=text or uri,
                url=uri if uri.startswith("http") else "",
                meta=meta or {},
            )
        ]

