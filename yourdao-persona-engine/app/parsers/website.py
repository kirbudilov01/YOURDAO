from __future__ import annotations

import re

import requests
from bs4 import BeautifulSoup

from app.parsers.base import BaseParser, ParsedItem


class WebsiteParser(BaseParser):
    source_type = "website"

    def parse(self, uri: str, text: str = "", meta: dict | None = None) -> list[ParsedItem]:
        response = requests.get(uri, timeout=20, headers={"User-Agent": "YOURDAO Persona Engine/0.1"})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.extract()
        title = soup.title.get_text(" ", strip=True) if soup.title else uri
        body = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))[:12000]
        return [ParsedItem(kind="website", title=title, text=body, url=uri, meta=meta or {})]

