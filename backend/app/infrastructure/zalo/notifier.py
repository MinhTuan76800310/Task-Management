from __future__ import annotations

import httpx

from app.settings import Settings

ZALO_BOT_URL = "https://api.zalo.me/v2.0/oa/message/cs"


class ZaloNotifier:
    def __init__(self, settings: Settings) -> None:
        self._token = settings.zalo_bot_token
        self._client = httpx.Client(timeout=15.0)

    def send(self, message: str, channel: str = "default") -> None:
        payload = {
            "recipient": {"user_id": channel} if channel != "default" else {"user_id": "default"},
            "message": {"text": message},
        }
        response = self._client.post(
            ZALO_BOT_URL,
            params={"access_token": self._token},
            json=payload,
        )
        response.raise_for_status()
