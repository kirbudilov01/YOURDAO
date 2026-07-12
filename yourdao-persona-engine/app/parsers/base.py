from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedItem:
    kind: str
    title: str = ""
    text: str = ""
    url: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


class ParserError(RuntimeError):
    pass


class BaseParser:
    source_type = "base"

    def parse(self, uri: str, text: str = "", meta: dict[str, Any] | None = None) -> list[ParsedItem]:
        raise NotImplementedError

