from __future__ import annotations

import time

import requests

from app.core.config import APIFY_INSTAGRAM_ACTOR_ID, APIFY_TOKEN
from app.parsers.base import BaseParser, ParsedItem, ParserError


class InstagramApifyParser(BaseParser):
    source_type = "instagram"

    def parse(self, uri: str, text: str = "", meta: dict | None = None) -> list[ParsedItem]:
        if not APIFY_TOKEN:
            return [ParsedItem(kind="instagram_url", title=uri, text=text, url=uri, meta={"parser": "apify_token_missing"})]

        actor = (meta or {}).get("actor_id") or APIFY_INSTAGRAM_ACTOR_ID
        payload = {
            "directUrls": [uri],
            "resultsType": (meta or {}).get("results_type", "posts"),
            "resultsLimit": int((meta or {}).get("limit", 24)),
        }
        run_url = f"https://api.apify.com/v2/acts/{actor.replace('/', '~')}/runs?token={APIFY_TOKEN}"
        run = requests.post(run_url, json=payload, timeout=30)
        if run.status_code >= 400:
            raise ParserError(run.text[:1000])
        run_data = run.json()["data"]
        run_id = run_data["id"]

        for _ in range(30):
            status = requests.get(f"https://api.apify.com/v2/actor-runs/{run_id}?token={APIFY_TOKEN}", timeout=20).json()["data"]
            if status["status"] in {"SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"}:
                break
            time.sleep(2)

        if status["status"] != "SUCCEEDED":
            raise ParserError(f"Apify run ended with {status['status']}")

        dataset_id = status["defaultDatasetId"]
        items = requests.get(
            f"https://api.apify.com/v2/datasets/{dataset_id}/items?clean=true&token={APIFY_TOKEN}",
            timeout=30,
        ).json()
        parsed: list[ParsedItem] = []
        for item in items[:50]:
            caption = item.get("caption") or item.get("alt") or ""
            parsed.append(
                ParsedItem(
                    kind="instagram_post",
                    title=item.get("shortCode") or item.get("id") or uri,
                    text=caption[:8000],
                    url=item.get("url") or uri,
                    meta={
                        "timestamp": item.get("timestamp"),
                        "likes": item.get("likesCount"),
                        "comments": item.get("commentsCount"),
                        "type": item.get("type"),
                    },
                )
            )
        return parsed

