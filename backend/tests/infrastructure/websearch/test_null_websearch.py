from __future__ import annotations

import pytest

from app.container import build_container
from app.infrastructure.websearch.null_websearch import NullWebSearch
from app.infrastructure.websearch.tavily import TavilyWebSearch
from app.settings import Settings


def _settings(**overrides) -> Settings:
    base = dict(
        gh_token="gh-test",
        gh_repo_owner="owner",
        gh_repo_name="repo",
        zalo_bot_token="zb-test",
        llm_base_url="https://example.com/v1",
        llm_api_key="sk-test",
        llm_model="m",
    )
    base.update(overrides)
    return Settings(**base)


def test_null_websearch_returns_empty_results() -> None:
    assert NullWebSearch().search("anything") == []


def test_container_picks_null_websearch_when_tavily_key_missing() -> None:
    container = build_container(_settings(tavily_api_key=""))
    assert isinstance(container.web_search, NullWebSearch)


def test_container_picks_tavily_when_tavily_key_present() -> None:
    container = build_container(_settings(tavily_api_key="tvly-real"))
    assert isinstance(container.web_search, TavilyWebSearch)


def test_settings_defaults_tavily_api_key_to_empty() -> None:
    s = _settings()
    assert s.tavily_api_key == ""
    # Sanity: the field exists on the dataclass so from_env picks it up.
    assert "tavily_api_key" in Settings.__dataclass_fields__


@pytest.mark.parametrize("bad", [None, ""])
def test_settings_rejects_blank_tavily_via_from_env(monkeypatch, bad) -> None:
    monkeypatch.setenv("GH_TOKEN", "gh-test")
    monkeypatch.setenv("GH_REPO_OWNER", "o")
    monkeypatch.setenv("GH_REPO_NAME", "r")
    monkeypatch.setenv("ZALO_BOT_TOKEN", "zb")
    monkeypatch.setenv("LLM_BASE_URL", "u")
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.setenv("LLM_MODEL", "m")
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    s = Settings.from_env()
    assert s.tavily_api_key == ""