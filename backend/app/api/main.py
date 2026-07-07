from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import agent as agent_routes
from app.api.routes import dashboard as dashboard_routes
from app.api.routes import notifications as notifications_routes
from app.api.routes import tasks as tasks_routes
from app.container import Container


def create_app(container: Container) -> FastAPI:
    app = FastAPI(title="Personal Task Management")
    app.state.container = container
    app.include_router(agent_routes.router)
    app.include_router(tasks_routes.router)
    app.include_router(dashboard_routes.router)
    app.include_router(notifications_routes.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
