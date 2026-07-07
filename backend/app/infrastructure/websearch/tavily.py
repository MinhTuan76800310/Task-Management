from __future__ import annotations

from typing import Any

import httpx


class TavilyWebSearch:
    def __init__(self, api_key: str) -> None:
        self._api_key = api_key
        self._client = httpx.Client(
            base_url="https://api.tavily.com",
            headers={"Content-Type": "application/json"},
            timeout=15.0,
        )

    def search(self, query: str) -> list[dict]:
        payload: dict[str, Any] = {"api_key": self._api_key, "query": query, "max_results": 5}
        response = self._client.post("/search", json=payload)
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return data.get("results", [])
