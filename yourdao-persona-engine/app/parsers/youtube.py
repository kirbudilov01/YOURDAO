from __future__ import annotations

import json
import shutil
import subprocess

from app.parsers.base import BaseParser, ParsedItem, ParserError


class YouTubeParser(BaseParser):
    source_type = "youtube"

    def parse(self, uri: str, text: str = "", meta: dict | None = None) -> list[ParsedItem]:
        yt_dlp = shutil.which("yt-dlp")
        if not yt_dlp:
            return [ParsedItem(kind="youtube_url", title=uri, text=text, url=uri, meta={"parser": "yt-dlp_missing"})]
        result = subprocess.run([yt_dlp, "--dump-json", "--no-playlist", uri], capture_output=True, text=True, timeout=45)
        if result.returncode != 0:
            raise ParserError(result.stderr[:1000])
        data = json.loads(result.stdout)
        title = data.get("title") or uri
        description = data.get("description") or ""
        return [
            ParsedItem(
                kind="youtube_video",
                title=title,
                text=description[:12000],
                url=data.get("webpage_url") or uri,
                meta={
                    "duration": data.get("duration"),
                    "uploader": data.get("uploader"),
                    "view_count": data.get("view_count"),
                    "upload_date": data.get("upload_date"),
                },
            )
        ]

