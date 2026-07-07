from __future__ import annotations

import os

import pytest

from app.settings import Settings


def test_from_env_reads_required_and_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GH_TOKEN", "ghp_test123")
    monkeypatch.setenv("GH_REPO_OWNER", "pmt563")
    monkeypatch.setenv("GH_REPO_NAME", "task-board")
    monkeypatch.setenv("ZALO_BOT_TOKEN", "zalo_test123")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("LLM_API_KEY", "sk-test123")
    monkeypatch.setenv("LLM_MODEL", "gpt-4o-mini")

    settings = Settings.from_env()

    assert settings.gh_token == "ghp_test123"
    assert settings.gh_repo_owner == "pmt563"
    assert settings.gh_repo_name == "task-board"
    assert settings.zalo_bot_token == "zalo_test123"
    assert settings.llm_base_url == "https://api.openai.com/v1"
    assert settings.llm_api_key == "sk-test123"
    assert settings.llm_model == "gpt-4o-mini"
    assert settings.db_path == "task.db"
    assert settings.wip_limit == 5
    assert settings.stale_days == 7
    assert settings.monitor_interval_minutes == 5
    assert settings.daily_digest_hour == 9


def test_from_env_missing_required_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("GH_TOKEN", "GH_REPO_OWNER", "GH_REPO_NAME", "ZALO_BOT_TOKEN", "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValueError, match="GH_TOKEN"):
        Settings.from_env()
