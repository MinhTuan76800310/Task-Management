from __future__ import annotations

from fastapi import FastAPI

from app.container import Container


def create_app(container: Container) -> FastAPI:
    app = FastAPI(title="Personal Task Management")
    app.state.container = container

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
