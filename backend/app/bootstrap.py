from __future__ import annotations

from fastapi import FastAPI

from app.api.main import create_app
from app.container import build_container
from app.settings import Settings


def create_container_app() -> FastAPI:
    settings = Settings.from_env()
    container = build_container(settings)
    return create_app(container)


app: FastAPI = create_container_app()