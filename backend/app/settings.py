from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    gh_token: str
    gh_repo_owner: str
    gh_repo_name: str
    zalo_bot_token: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    db_path: str = "task.db"
    wip_limit: int = 5
    stale_days: int = 7
    monitor_interval_minutes: int = 5
    daily_digest_hour: int = 9
    enable_scheduler: bool = True
    zalo_default_user_id: str = ""
    gh_project_node_id: str = ""
    tavily_api_key: str = ""

    @staticmethod
    def _require(name: str) -> str:
        value = os.environ.get(name)
        if not value:
            raise ValueError(f"Missing required environment variable: {name}")
        return value

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            gh_token=cls._require("GH_TOKEN"),
            gh_repo_owner=cls._require("GH_REPO_OWNER"),
            gh_repo_name=cls._require("GH_REPO_NAME"),
            zalo_bot_token=cls._require("ZALO_BOT_TOKEN"),
            llm_base_url=cls._require("LLM_BASE_URL"),
            llm_api_key=cls._require("LLM_API_KEY"),
            llm_model=cls._require("LLM_MODEL"),
            db_path=os.environ.get("DB_PATH", "task.db"),
            wip_limit=int(os.environ.get("WIP_LIMIT", "5")),
            stale_days=int(os.environ.get("STALE_DAYS", "7")),
            monitor_interval_minutes=int(os.environ.get("MONITOR_INTERVAL_MINUTES", "5")),
            daily_digest_hour=int(os.environ.get("DAILY_DIGEST_HOUR", "9")),
            enable_scheduler=os.environ.get("ENABLE_SCHEDULER", "true").lower() in ("1", "true", "yes"),
            gh_project_node_id=os.environ.get("GH_PROJECT_NODE_ID", ""),
            zalo_default_user_id=os.environ.get("ZALO_DEFAULT_USER_ID", ""),
            tavily_api_key=os.environ.get("TAVILY_API_KEY", ""),
        )