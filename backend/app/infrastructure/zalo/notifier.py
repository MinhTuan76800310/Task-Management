from __future__ import annotations

from typing import Any

import httpx

from app.settings import Settings

ZALO_MESSAGE_URL = "https://api.zalo.me/v2.0/oa/message/cs"


class ZaloNotifier:
    def __init__(self, settings: Settings, default_user_id: str = "") -> None:
        self._settings = settings
        self._default_user_id = default_user_id
        self._client = httpx.Client(
            base_url=ZALO_MESSAGE_URL,
            headers={
                "access_token": settings.zalo_bot_token,
                "Content-Type": "application/json",
            },
            timeout=15.0,
        )

    def send(self, message: str) -> None:
        if not self._default_user_id:
            raise ValueError(
                "ZaloNotifier requires default_user_id (set ZALO_DEFAULT_USER_ID); "
                "Zalo OA rejects messages with no recipient."
            )
        payload: dict[str, Any] = {
            "recipient": {"user_id": self._default_user_id},
            "message": {"text": message},
        }
        response = self._client.post("", json=payload)
        response.raise_for_status()