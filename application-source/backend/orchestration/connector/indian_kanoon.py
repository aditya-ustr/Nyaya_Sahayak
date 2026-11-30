"""Optional connector to the Indian Kanoon API for live judgment search.

Indian Kanoon (api.indiankanoon.org) is a paid, token-authenticated API.
Set ``INDIAN_KANOON_API_TOKEN`` to enable it; otherwise the research engine
uses only the bundled landmark-judgment set.
"""

from __future__ import annotations

import html
import os
import re
from functools import lru_cache
from typing import Any

import httpx

from orchestration.logger.logger import logger

API_BASE = os.getenv("INDIAN_KANOON_API_BASE", "https://api.indiankanoon.org")


def _strip_tags(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


class IndianKanoon:
    def __init__(self, token: str | None = None) -> None:
        self.token = token or os.getenv("INDIAN_KANOON_API_TOKEN")

    @property
    def configured(self) -> bool:
        return bool(self.token)

    def search(self, query: str, page: int = 0) -> dict[str, Any]:
        if not self.configured:
            return {"configured": False, "results": []}
        try:
            return {"configured": True, "results": list(_cached_search(self.token, query, page))}
        except Exception as error:
            logger.warning("Indian Kanoon search failed: %s", error)
            return {"configured": True, "results": [], "error": "Indian Kanoon search is unavailable right now."}


@lru_cache(maxsize=128)
def _cached_search(token: str, query: str, page: int) -> tuple[dict[str, Any], ...]:
    response = httpx.post(
        f"{API_BASE}/search/",
        params={"formInput": query, "pagenum": page},
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
        timeout=20.0,
    )
    response.raise_for_status()
    docs = response.json().get("docs", [])
    return tuple(
        {
            "title": _strip_tags(doc.get("title", "")),
            "court": doc.get("docsource"),
            "date": doc.get("publishdate"),
            "snippet": _strip_tags(doc.get("headline", ""))[:400],
            "url": f"https://indiankanoon.org/doc/{doc.get('tid')}/",
        }
        for doc in docs[:10]
    )
