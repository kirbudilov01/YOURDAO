from __future__ import annotations

from pathlib import Path

from app.parsers.base import BaseParser, ParsedItem, ParserError


class FileParser(BaseParser):
    source_type = "file"

    def parse(self, uri: str, text: str = "", meta: dict | None = None) -> list[ParsedItem]:
        path = Path(uri).expanduser()
        if not path.exists():
            raise ParserError(f"File does not exist: {uri}")
        if path.is_dir():
            items: list[ParsedItem] = []
            for child in sorted(path.rglob("*"))[:200]:
                if child.is_file() and child.suffix.lower() in {".txt", ".md", ".csv", ".json"}:
                    items.extend(self.parse(str(child), meta={"parent_dir": str(path)}))
            return items
        if path.suffix.lower() not in {".txt", ".md", ".csv", ".json"}:
            return [ParsedItem(kind="file_ref", title=path.name, text="", url=str(path), meta={"size": path.stat().st_size})]
        body = path.read_text(encoding="utf-8", errors="ignore")[:20000]
        return [ParsedItem(kind="file_text", title=path.name, text=body, url=str(path), meta=meta or {})]

