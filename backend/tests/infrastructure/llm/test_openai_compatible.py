from __future__ import annotations

from unittest.mock import patch

import httpx

from app.infrastructure.llm.openai_compatible import OpenAICompatibleLanguageModel
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="sk-test", llm_model="gpt-x",
    )


def test_complete_returns_assistant_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "hello back"}}]
        })

    transport = httpx.MockTransport(handler)
    llm = OpenAICompatibleLanguageModel(_settings())

    with patch.object(llm, "_client", httpx.Client(transport=transport, base_url="https://api.example.com/v1")):
        result = llm.complete("system", "user")

    assert result == "hello back"
