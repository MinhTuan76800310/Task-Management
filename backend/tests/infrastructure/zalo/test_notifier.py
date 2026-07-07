from __future__ import annotations

import httpx

from app.infrastructure.zalo.notifier import ZaloNotifier
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        gh_token="gh", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="zalo_test", llm_base_url="x", llm_api_key="k", llm_model="m",
    )


def test_send_posts_message_to_zalo_api() -> None:
    captured = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append((str(request.url), request.read().decode("utf-8")))
        return httpx.Response(200, json={"error": 0, "message": "Success"})

    transport = httpx.MockTransport(handler)
    notifier = ZaloNotifier(_settings(), default_user_id="user_123")
    notifier._client = httpx.Client(
        transport=transport,
        base_url="https://api.zalo.me/v2.0/oa/message/cs",
    )

    notifier.send("Hello from agent")

    assert len(captured) == 1
    url, body = captured[0]
    assert "api.zalo.me" in url
    assert "Hello from agent" in body
    assert "user_123" in body


def test_send_without_default_user_id_raises() -> None:
    notifier = ZaloNotifier(_settings())

    try:
        notifier.send("Hello")
        raise AssertionError("expected ValueError when default_user_id is unset")
    except ValueError:
        pass