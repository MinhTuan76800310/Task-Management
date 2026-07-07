from __future__ import annotations

import logging

from fastapi import FastAPI

from app.api.main import create_app
from app.container import build_container
from app.infrastructure.github.tracker import bootstrap_project
from app.settings import Settings

logger = logging.getLogger(__name__)


def create_container_app() -> FastAPI:
    settings = Settings.from_env()
    project_node_id = settings.gh_project_node_id
    if not project_node_id:
        try:
            project_node_id = bootstrap_project(settings)
        except Exception as exc:
            logger.warning("Could not bootstrap GitHub project node id: %s", exc)
    container = build_container(settings, project_node_id=project_node_id)
    return create_app(container, start_scheduled_jobs=True)


app: FastAPI = create_container_app()