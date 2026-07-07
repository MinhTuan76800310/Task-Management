from __future__ import annotations

from unittest.mock import patch

import httpx

from app.infrastructure.websearch.tavily import TavilyWebSearch


def test_search_returns_results_from_tavily() -> None:
    captured = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request.read().decode("utf-8"))
        return httpx.Response(200, json={"results": [{"url": "u", "content": "c"}]})

    transport = httpx.MockTransport(handler)
    search = TavilyWebSearch(api_key="tvly-test")

    with patch.object(search, "_client", httpx.Client(transport=transport, base_url="https://api.tavily.com")):
        result = search.search("test query")

    assert result == [{"url": "u", "content": "c"}]
    assert "test query" in captured[0]
