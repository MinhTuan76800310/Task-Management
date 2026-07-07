from __future__ import annotations

import importlib
import sys

from fastapi import FastAPI


def test_bootstrap_exposes_app_after_env_setup(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("GH_TOKEN", "g")
    monkeypatch.setenv("GH_REPO_OWNER", "o")
    monkeypatch.setenv("GH_REPO_NAME", "r")
    monkeypatch.setenv("ZALO_BOT_TOKEN", "z")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.example.com/v1")
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.setenv("LLM_MODEL", "m")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))

    if "app.bootstrap" in sys.modules:
        del sys.modules["app.bootstrap"]
    module = importlib.import_module("app.bootstrap")

    assert isinstance(module.app, FastAPI)
